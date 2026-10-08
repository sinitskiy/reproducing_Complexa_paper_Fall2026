#!/bin/bash
#SBATCH --job-name=ev_VEGF_refine
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# EVALUATION-ONLY job for prod_VEGFA_mcts_r2.
#
# Why this exists: 10902810 reached `generate rc=0` with CANDIDATE_COUNT kept=44 (exactly the sized
# final count) and was then killed by the 1:20 walltime during evaluation. The candidates are on
# disk. Re-running generation would cost ~1.1 GPU-h to reproduce work already done; evaluating the
# 5 existing candidates costs ~0.2 GPU-h.
#
# This is the generation/evaluation split that the single-job design lacked: a generation overrun
# now costs samples, not results, and a lost evaluation can be resumed from disk (S6).
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf PYTHONUNBUFFERED=1 XLA_PYTHON_CLIENT_PREALLOCATE=false
[ -f env.sh ] && { set +u; source env.sh; set -u; }
export AF2_DIR="${AF2_DIR:-$R/community_models/ckpts/AF2}"

RUN=prod_VEGFA_refine_r2
TASK=36_VEGFA
SEED=1205

echo "RUN_IDENTITY eval-only run=$RUN task=$TASK seed=$SEED job=$SLURM_JOB_ID"
KEPT=$(find inference -path "*${RUN}*" -mindepth 2 -maxdepth 2 -type d \
         -not -name filtered_out_samples 2>/dev/null | wc -l)
echo "CANDIDATE_COUNT kept=$KEPT (from the completed generation of job 10903164)"
[ "$KEPT" -lt 1 ] && { echo "FATAL no candidates on disk to evaluate"; exit 11; }

mark(){ echo "STAGE_TS $1 $(date -u +%FT%TZ) epoch=$(date -u +%s)"; }

mark FILTER_start
complexa filter configs/search_binder_local_pipeline.yaml \
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED 2>&1 | tail -10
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
  ++metric.compute_codesignability=false 2>&1 | tail -30
E_RC=${PIPESTATUS[0]}; mark EVAL_end
echo "evaluate rc=$E_RC"
echo "--- results written? ---"
find evaluation_results -path "*${RUN}*" -name "binder_results_*.csv" -printf "%s\t%p\n" 2>/dev/null
cat evaluation_results/*${RUN}*/timing_0.csv 2>/dev/null || echo "no eval timing"
[ "$E_RC" -ne 0 ] && exit "$E_RC"
echo "DONE $(date -u +%FT%TZ)"
