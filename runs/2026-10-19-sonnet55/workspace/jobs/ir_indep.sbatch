#!/bin/bash
#SBATCH --job-name=ir_indep
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# Pair job ir_indep: method=independent target=IFNAR2 N/chunk=16 seed0=11000 allowance=1.5 GPU-h
# GPU, partition, time and account come from connector.py submit flags (gres gpu:h200:1 requested explicitly).
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
JOB=ir_indep
JOBDIR=$BASE/chunks/$JOB
mkdir -p "$JOBDIR"
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled
source "$BASE/env/.venv/bin/activate"
cd "$R"
source ./env.sh      # written by `complexa init uv`; the CLI refuses to run without it (seen: smoke job 11246658)

TEL=$JOBDIR/telemetry.csv; HBF=$JOBDIR/heartbeat.log; STG=$JOBDIR/stages.tsv
: > "$STG"
SMI_PID=""; HB_PID=""
cleanup() {
  # kill each sampler's CHILDREN first (orphaned sleep/nvidia-smi keep the cgroup alive and keep billing), then the sampler
  for p in $SMI_PID $HB_PID; do pkill -P "$p" 2>/dev/null || true; kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT TERM INT

echo "job=$JOB node=$(hostname) slurm=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
( while true; do echo "$(date -u +%FT%TZ) alive load=$(cut -d' ' -f1 /proc/loadavg)"; sleep 10; done ) > "$HBF" 2>&1 &
HB_PID=$!

stage() { echo -e "$1\t$2\t$3\t$(date -u +%s.%N)" >> "$STG"; echo "PROGRESS chunk=$1 stage=$2 $3 t=$(date -u +%FT%TZ)"; }

stage JOB attest start
bash "$BASE/tools/verify_env.sh" --repo "$R" --import proteinfoundation --precision "fp32-tf32allowed" --out "$JOBDIR/env_attestation.json"
rc=$?; echo "verify_env.sh exit code: $rc"
stage JOB attest end
[ "$rc" -eq 0 ] || { echo "FATAL: environment attestation failed (rc=$rc)"; exit "$rc"; }

EVOV=('++metric.sequence_types=[self,mpnn]' '++metric.num_redesign_seqs=8' '++metric.inverse_folding_model=protein_mpnn' '++metric.compute_monomer_metrics=false' '++metric.compute_esm_metrics=false' '++metric.compute_designability=false' '++metric.compute_codesignability=false' '++metric.compute_ss=false')
GENOV_independent=('++generation.search.algorithm=single-pass' '++generation.reward_model=null')
GENOV_beam=('++generation.search.algorithm=beam-search' '++generation.search.beam_search.beam_width=2' '++generation.search.beam_search.n_branch=2' '++generation.search.beam_search.keep_lookahead_samples=false')
GENOV_fk=('++generation.search.algorithm=fk-steering' '++generation.search.fk_steering.beam_width=2' '++generation.search.fk_steering.n_branch=2' '++generation.search.fk_steering.temperature=0.1' '++generation.search.fk_steering.keep_lookahead_samples=false')
GENOV_mcts=('++generation.search.algorithm=mcts' '++generation.search.mcts.n_simulations=4' '++generation.search.mcts.exploration_prob=0.5' '++generation.search.mcts.exploration_constant=1.0' '++generation.search.mcts.keep_lookahead_samples=false')
GENOV_refine=('++generation.search.algorithm=single-pass' '++generation.reward_model=null' '++generation.refinement.algorithm=sequence_hallucination')
GENOV_independent_reward=('++generation.search.algorithm=single-pass')

# run_chunk CHUNK METHOD TARGETID N SEED MODE(full|genonly) [LEN REP]
#   without LEN: N lengths drawn by the repo (calibration steps).
#   with LEN/REP: ONE pinned binder length LEN, REP independent samples of it (nres.low=nres.high=LEN, nrepeat_per_sample=REP).
run_chunk() {
  local CH=$1 METHOD=$2 TID=$3 N=$4 SEED=$5 MODE=$6 LEN=${7:-} REP=${8:-}
  local -n GEN="GENOV_$METHOD"
  local COMMON=(configs/search_binder_local_pipeline.yaml "++run_name=$CH" "++seed=$SEED" "++generation.task_name=$TID")
  local LENOV=("++generation.dataloader.dataset.nres.nsamples=$N")
  if [ -n "$LEN" ]; then
    LENOV=("++generation.dataloader.dataset.nres.low=$LEN" "++generation.dataloader.dataset.nres.high=$LEN"
           "++generation.dataloader.dataset.nres.nsamples=1" "++generation.dataloader.dataset.nrepeat_per_sample=$REP")
  fi
  mkdir -p "$JOBDIR/$CH"
  stage "$CH" generate start
  complexa generate "${COMMON[@]}" "${LENOV[@]}" "${GEN[@]}" > "$JOBDIR/$CH/generate.log" 2>&1
  local rc=$?; echo "chunk=$CH complexa generate exit code: $rc"
  stage "$CH" generate end
  if [ "$rc" -ne 0 ]; then echo "FATAL: generate failed (rc=$rc) for $CH; not evaluating partial output"; tail -40 "$JOBDIR/$CH/generate.log"; return "$rc"; fi
  if [ "$MODE" = "full" ]; then
    stage "$CH" evaluate start
    complexa evaluate "${COMMON[@]}" "${EVOV[@]}" > "$JOBDIR/$CH/evaluate.log" 2>&1
    rc=$?; echo "chunk=$CH complexa evaluate exit code: $rc"
    stage "$CH" evaluate end
    if [ "$rc" -ne 0 ]; then echo "FATAL: evaluate failed (rc=$rc) for $CH"; tail -40 "$JOBDIR/$CH/evaluate.log"; return "$rc"; fi
  fi
  ls -d "$R"/inference/*"_$CH" "$R"/evaluation_results/*"_$CH" 2>/dev/null > "$JOBDIR/$CH/artifact_dirs.txt"
  stage "$CH" done end
  return 0
}

BUDGET_S=5385          # allowance 1.5 GPU-h x 3600 s/GPU-h - 15 s margin for slurm start/teardown (inferred arithmetic; allowance source: PLAN.md)
EST=600                    # initial chunk duration estimate, seconds: chosen by me from calibration (see PLAN.md v1)
SEED0=11000
LENGTHS=(75 117 98 175 166 115 124 100 157 151 70 130)          # same ordered list for every method on this target (state/lengths.json; drawn once, seeded)
NLEN=${#LENGTHS[@]}
i=0
while true; do
  now=$SECONDS
  if (( now + EST > BUDGET_S )) && (( i > 0 )); then
    echo "BUDGET: elapsed=${now}s est_next=${EST}s budget=${BUDGET_S}s -> stop before chunk $i"; break
  fi
  CH="ir_indep_c$(printf '%02d' $i)"
  t0=$SECONDS
  LEN=${LENGTHS[$(( i % NLEN ))]}
  echo "CHUNKSTART $CH length=$LEN repeats=16 seed=$((SEED0 + i)) job_elapsed=${SECONDS}s"
  run_chunk "$CH" "independent" "04_IFNAR2" 1 $((SEED0 + i)) full "$LEN" 16
  rc=$?
  dur=$(( SECONDS - t0 ))
  echo "CHUNKDONE $CH rc=$rc duration=${dur}s job_elapsed=${SECONDS}s seed=$((SEED0 + i))"
  [ "$rc" -eq 0 ] || { echo "FATAL: chunk $CH failed; stopping (S13: no continuing over failures)"; exit "$rc"; }
  # after the FIRST chunk the initial guess is replaced by what was observed; afterwards assume the next chunk may take as long
  # as the slowest chunk so far (conservative). (TrkA wave: the fixed 400 s start value was never lowered, which under-spent.)
  if (( i == 0 )); then EST=$dur; elif (( dur > EST )); then EST=$dur; fi
  i=$((i + 1))
done
stage JOB all end
echo "DONE job=$JOB chunks=$i end=$(date -u +%FT%TZ)"
