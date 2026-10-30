#!/bin/bash
#SBATCH --job-name=cal_indep_trka_n2_r3
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# Chunk cal_indep_trka_n2_r3: method=independent (1 independent sampling) target=TrkA nsamples=2 seed=1003
# GPU, partition, time and account come from connector.py submit flags (gres gpu:h200:1 requested explicitly).
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
CH=cal_indep_trka_n2_r3
RUNDIR=$BASE/chunks/$CH
mkdir -p "$RUNDIR"
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled
source "$BASE/env/.venv/bin/activate"
cd "$R"
source ./env.sh      # written by `complexa init uv`; the CLI refuses to run without it (seen: smoke job 11246658)

TEL=$RUNDIR/telemetry.csv; HBF=$RUNDIR/heartbeat.log; STG=$RUNDIR/stages.tsv
: > "$STG"
SMI_PID=""; HB_PID=""
cleanup() {
  # kill each sampler's CHILDREN first (orphaned sleep/nvidia-smi keep the cgroup alive and keep billing), then the sampler
  for p in $SMI_PID $HB_PID; do pkill -P "$p" 2>/dev/null || true; kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT TERM INT

echo "chunk=$CH node=$(hostname) job=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
( while true; do echo "$(date -u +%FT%TZ) alive load=$(cut -d' ' -f1 /proc/loadavg)"; sleep 10; done ) > "$HBF" 2>&1 &
HB_PID=$!

stage() { echo -e "$1\t$2\t$(date -u +%s.%N)" >> "$STG"; echo "PROGRESS stage=$1 $2 t=$(date -u +%FT%TZ)"; }

stage attest start
bash "$BASE/tools/verify_env.sh" --repo "$R" --import proteinfoundation --precision "fp32-tf32allowed" --out "$RUNDIR/env_attestation.json"
rc=$?; echo "verify_env.sh exit code: $rc"
stage attest end
[ "$rc" -eq 0 ] || { echo "FATAL: environment attestation failed (rc=$rc)"; exit "$rc"; }

COMMON=(configs/search_binder_local_pipeline.yaml "++run_name=$CH" "++seed=1003" "++generation.task_name=33_TrkA")

stage generate start
complexa generate "${COMMON[@]}" \
  "++generation.dataloader.dataset.nres.nsamples=2" \
  ++generation.search.algorithm=single-pass \
  ++generation.reward_model=null \
   > "$RUNDIR/generate.log" 2>&1
rc=$?; echo "complexa generate exit code: $rc"
stage generate end
[ "$rc" -eq 0 ] || { echo "FATAL: generate failed (rc=$rc); not evaluating partial output"; tail -40 "$RUNDIR/generate.log"; exit "$rc"; }

stage evaluate start
complexa evaluate "${COMMON[@]}" \
  '++metric.sequence_types=[self,mpnn]' \
  ++metric.num_redesign_seqs=8 \
  ++metric.inverse_folding_model=protein_mpnn \
  ++metric.compute_monomer_metrics=false \
  ++metric.compute_esm_metrics=false \
  ++metric.compute_designability=false \
  ++metric.compute_codesignability=false \
  ++metric.compute_ss=false  > "$RUNDIR/evaluate.log" 2>&1
rc=$?; echo "complexa evaluate exit code: $rc"
stage evaluate end
[ "$rc" -eq 0 ] || { echo "FATAL: evaluate failed (rc=$rc)"; tail -40 "$RUNDIR/evaluate.log"; exit "$rc"; }

# record where this chunk's artifacts live, by run identity (S14)
ls -d "$R"/inference/*"_$CH" "$R"/evaluation_results/*"_$CH" 2>/dev/null > "$RUNDIR/artifact_dirs.txt"
cat "$RUNDIR/artifact_dirs.txt"
stage done end
echo "DONE chunk=$CH end=$(date -u +%FT%TZ)"
