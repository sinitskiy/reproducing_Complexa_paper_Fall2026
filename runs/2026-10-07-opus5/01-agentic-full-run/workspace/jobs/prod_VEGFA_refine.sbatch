#!/bin/bash
#SBATCH --job-name=p_VEGF_refine
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# 5 model-seeded refinement, repo-internal variant on VEGFA (hard). Matched-budget allowance 1.0 GPU-h.
# nsamples=22 chosen to land inside that allowance at the MEASURED per-candidate cost
# for this method/target; it is deliberately NOT equal across methods (brief: match compute,
# not nominal sample count).
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
mkdir -p "$L"
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false
[ -f env.sh ] && { set +u; source env.sh; set -u; }
export AF2_DIR="${AF2_DIR:-$R/community_models/ckpts/AF2}"

RUN=prod_VEGFA_refine_r2
TASK=36_VEGFA
SEED=1205
N=22
CKPT="$R/ckpts"

SAMPLE="$L/${RUN}_telemetry_${SLURM_JOB_ID}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do
    echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total \
          --format=csv,noheader,nounits | head -1 | tr -d ' ')"
    sleep 5
  done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup(){ pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }
trap cleanup EXIT TERM INT

mark(){ echo "STAGE_TS $1 $(date -u +%FT%TZ) epoch=$(date -u +%s)"; }
echo "RUN_IDENTITY run=$RUN task=$TASK seed=$SEED nsamples=$N algo=best-of-n refine=sequence_hallucination job=$SLURM_JOB_ID"

mark GEN_start
complexa generate configs/search_binder_local_pipeline.yaml \
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED \
  ++generation.search.algorithm=best-of-n \
  ++generation.dataloader.dataset.nres.nsamples=$N \
  ++generation.refinement.algorithm=sequence_hallucination \
  ++ckpt_path="$CKPT" ++ckpt_name=complexa.ckpt \
  ++autoencoder_ckpt_path="$CKPT/complexa_ae.ckpt" --verbose 2>&1 | tail -40
GEN_RC=${PIPESTATUS[0]}; mark GEN_end
echo "generate rc=$GEN_RC"
[ "$GEN_RC" -ne 0 ] && { echo "FATAL generate failed (S13: no unconditional exit 0)"; exit "$GEN_RC"; }

# GUARD added after three jobs TIMEOUT'd on 2026-10-07: with keep_lookahead_samples=true the repo
# keeps every lookahead state as an evaluable candidate (beam nsamples=17 produced 1156, not 68),
# so evaluation was handed ~17x the work and was killed at the walltime. Those runs cost 6.02 GPU-h
# for zero results. This aborts BEFORE evaluation if the candidate count is not what sizing assumed.
CAND_CAP=76
KEPT=$(find inference -path "*${RUN}*" -mindepth 2 -maxdepth 2 -type d          -not -name filtered_out_samples 2>/dev/null | wc -l)
echo "CANDIDATE_COUNT kept=$KEPT cap=$CAND_CAP expected_finals=44"
if [ "$KEPT" -gt "$CAND_CAP" ]; then
  echo "FATAL candidate count $KEPT exceeds cap $CAND_CAP - refusing to start evaluation."
  echo "       Sizing assumed 44 final candidates. Not spending the allowance on this."
  exit 90
fi

mark FILTER_start
complexa filter configs/search_binder_local_pipeline.yaml \
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED 2>&1 | tail -15
F_RC=${PIPESTATUS[0]}; mark FILTER_end
echo "filter rc=$F_RC"
[ "$F_RC" -ne 0 ] && { echo "FATAL filter failed"; exit "$F_RC"; }

mark EVAL_start
complexa evaluate configs/search_binder_local_pipeline.yaml \
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED \
  ++metric.sequence_types="[self,mpnn]" \
  ++metric.num_redesign_seqs=8 \
  ++metric.inverse_folding_model=protein_mpnn \
  ++metric.compute_esm_metrics=false \
  ++metric.compute_monomer_metrics=false \
  ++metric.compute_designability=false \
  ++metric.compute_codesignability=false 2>&1 | tail -40
E_RC=${PIPESTATUS[0]}; mark EVAL_end
echo "evaluate rc=$E_RC"
[ "$E_RC" -ne 0 ] && { echo "FATAL evaluate failed"; exit "$E_RC"; }

mark ANALYZE_start
# The repo's `complexa analyze` stage is DELIBERATELY SKIPPED for this run.
# Reason: I do not use its output. All scoring (strict ipAE/pLDDT/scRMSD per sequence), the
# native-vs-ProteinMPNN split, the TM-align clustering and the compute curves are computed by my
# own analysis from evaluation_results/*/binder_results_*.csv, which `evaluate` has already
# written. On prod_TrkA_fk_r2 (job 10895455) `analyze` ran past the walltime and the job was
# recorded TIMEOUT at 1.7586 GPU-h instead of the ~0.93 it was sized for, after evaluate had
# already succeeded. Skipping it spends the allowance on data I actually use.
A_RC=0
echo "analyze rc=$A_RC (SKIPPED BY DESIGN - see comment above)"
mark ANALYZE_end

# Harvest by RUN IDENTITY, never by mtime window (S14). No truncation caps (S12).
echo "===== ARTIFACTS for run=$RUN ====="
find inference evaluation_results -path "*${RUN}*" -name "*.csv" -printf "%T@\t%s\t%p\n" 2>/dev/null | sort -n
echo "===== SAMPLE DIRS with timestamps (every one; a missing mtime is a hard error) ====="
find inference -path "*${RUN}*" -mindepth 1 -maxdepth 4 -type d -printf "%T@\t%p\n" 2>/dev/null | sort -n
echo "===== PEAK VRAM (H200, float32) ====="
awk -F, 'NR>1 && $3+0>m{m=$3+0} END{print "peak_mem_used_mib="m}' "$SAMPLE"
echo "RC_SUMMARY gen=$GEN_RC filter=$F_RC eval=$E_RC analyze=$A_RC"
[ "$A_RC" -ne 0 ] && exit "$A_RC"
echo "DONE $(date -u +%FT%TZ)"
