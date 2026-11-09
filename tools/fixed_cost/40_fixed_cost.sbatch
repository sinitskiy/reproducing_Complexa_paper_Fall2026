#!/bin/bash
#SBATCH --job-name=fixedcost
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#
# Measures the per-invocation fixed cost (checkpoint load + JAX compile) that
# findings/CAN_AMORTIZE_PER_PAIR_COST.md asks for under "What we could not yet measure".
#
# Why the existing data cannot answer it: every chunk in the 2026-10-19 run held a
# CONSTANT candidate count (verified against workspace/results/stage_stats.csv: each
# job has exactly one distinct value of `candidates`), so fixed cost F and marginal
# cost m are perfectly confounded within every job. This script breaks that confound
# by varying REP with everything else held fixed.
#
# Model:  wall_s(REP) = F + m*REP
#   phase 1  REP in {1,2,4,8,16}, one fresh `complexa generate` each -> fit F and m
#   phase 2  REP=1 three more times                                  -> noise floor on F
#   phase 3  REP=1 three times with JAX_COMPILATION_CACHE_DIR set    -> control case for
#            option 2 of CAN_AMORTIZE_PER_PAIR_COST.md ("cheaper of the two options")
#
# Phase 3 is the control the finding's recommendation needs: without it, a small F would
# not tell us whether JAX's cache is already helping or whether there is nothing to cache.
#
# Everything else (target, method, binder length, seed, precision) is held at the values
# tr_indep.sbatch used in the 2026-10-19 run, so F is measured on a configuration this
# project has already characterised (3.79 s/candidate median, stage_stats.csv).
#
# usage:  python connector.py submit 40_fixed_cost.sbatch
#         (the connector supplies --gres/--partition/--time/--account)
#
# ---------------------------------------------------------------------------
# What run 11510388 found, and the prediction this second run tests.
#
# Measured 2026-10-30, phases 1 and 2 (phase 3 was refused by a budget-guard bug, fixed below):
#
#     invocation 1  REP=1   1243 s      <- the first call in the job
#     invocation 2  REP=2    219 s
#     invocation 3  REP=4    142 s
#     invocation 4  REP=8    115 s
#     invocation 5  REP=16   122 s
#     invocation 6  REP=1    163 s      <- phase 2, the control
#     invocation 7  REP=1    178 s
#     invocation 8  REP=1    113 s
#
# The REP sweep alone is uninterpretable, because REP rose with invocation number and the two
# are perfectly confounded. Phase 2 is what separates them: at the SAME REP=1, the first call
# cost 1243 s and the sixth to eighth cost 113-178 s. So the large term is paid once per job,
# not once per invocation, and across 113-219 s at every REP the per-candidate marginal cost
# is smaller than the invocation-to-invocation noise at these sizes.
#
# Two explanations for the ~1080 s, and they imply opposite things for
# findings/CAN_AMORTIZE_PER_PAIR_COST.md:
#   (a) an intrinsic per-job cost -- checkpoint load and JAX compile that every job pays. Then
#       batching pairs into one job (its option 1) saves roughly 0.3 GPU-h per job avoided.
#   (b) a cold page cache. The venv and checkpoints had not been read since 2026-10-19, eleven
#       days. Then it is not a standing cost and batching buys much less.
#
# (b) is the better fit to what the project already has: the 2026-10-19 run's own data shows
# no comparable penalty on any job's first chunk (median excess 2 s over later chunks, 7 of 15
# negative), and those jobs ran back to back on warm files.
#
# PREDICTION, registered before this run: under (a) invocation 1 costs ~1243 s again; under (b)
# it costs ~163 s. Suggestive, not conclusive -- a different node has a different page cache,
# so the node this lands on is reported and matters to the reading.
# ---------------------------------------------------------------------------

set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
JOB=fixedcost
JOBDIR=$BASE/chunks/$JOB
mkdir -p "$JOBDIR"

export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS_gpu.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled

source "$BASE/env/.venv/bin/activate" || { echo "FATAL: no venv at $BASE/env/.venv - /scratch may have been purged"; exit 10; }
cd "$R" || { echo "FATAL: no repo at $R - /scratch may have been purged"; exit 11; }
source ./env.sh                                  # the CLI refuses to run without it

TSV=$JOBDIR/fixed_cost.tsv
printf 'phase\trep\tseed\twall_s\trc\tjax_cache\n' > "$TSV"

echo "=== ALY6980 / week8 / per-invocation fixed cost ==="
echo "job=$JOB node=$(hostname) slurm=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"

TEL=$JOBDIR/telemetry.csv
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
trap 'pkill -P "$SMI_PID" 2>/dev/null; kill "$SMI_PID" 2>/dev/null' EXIT TERM INT

# Held fixed across every invocation below. Source: tr_indep.sbatch of the 2026-10-19 run.
TID=33_TrkA
LEN=67                 # first entry of that run's LENGTHS list for TrkA
SEED=20000             # outside the 2026-10-19 range (10000+) so these are new samples
GEN=('++generation.search.algorithm=single-pass' '++generation.reward_model=null')

BUDGET_S=3540          # 1.0 GPU-h minus 60 s margin. Stops before a phase it cannot finish.

# one_gen PHASE REP SEED CACHE_LABEL -> appends a row to fixed_cost.tsv
one_gen() {
  local PH=$1 REP=$2 SD=$3 CACHE=$4
  local CH="fc_${PH}_r${REP}_s${SD}"
  mkdir -p "$JOBDIR/$CH"
  local t0=$SECONDS
  complexa generate configs/search_binder_local_pipeline.yaml \
      "++run_name=$CH" "++seed=$SD" "++generation.task_name=$TID" \
      "++generation.dataloader.dataset.nres.low=$LEN" \
      "++generation.dataloader.dataset.nres.high=$LEN" \
      "++generation.dataloader.dataset.nres.nsamples=1" \
      "++generation.dataloader.dataset.nrepeat_per_sample=$REP" \
      "${GEN[@]}" > "$JOBDIR/$CH/generate.log" 2>&1
  local rc=$?
  local dur=$(( SECONDS - t0 ))
  printf '%s\t%d\t%d\t%d\t%d\t%s\n' "$PH" "$REP" "$SD" "$dur" "$rc" "$CACHE" >> "$TSV"
  echo "FC phase=$PH rep=$REP seed=$SD wall=${dur}s rc=$rc jax_cache=$CACHE job_elapsed=${SECONDS}s"
  [ "$rc" -eq 0 ] || { echo "FATAL: generate failed (rc=$rc) at phase=$PH rep=$REP"; tail -40 "$JOBDIR/$CH/generate.log"; return "$rc"; }
  return 0
}

budget_ok() {   # budget_ok ESTIMATE_S LABEL
  if (( SECONDS + $1 > BUDGET_S )); then
    echo "BUDGET: elapsed=${SECONDS}s est=$1s budget=${BUDGET_S}s -> stop before $2"
    return 1
  fi
  return 0
}

unset JAX_COMPILATION_CACHE_DIR      # phases 1-2 run with no persistent cache, as the project does today

# EST tracks the MOST RECENT invocation, not the slowest seen. Run 11510388 ratcheted EST up
# to the first invocation's 1243 s and never let it down, so phase 3 was refused with 1236 s
# of budget still unspent and the JAX-cache control never ran. A ratchet is the wrong shape
# here: the first invocation is the outlier, not the forecast.
EST=600
for REP in 1 2 4 8 16; do
  budget_ok "$EST" "phase1 rep=$REP" || break
  t0=$SECONDS
  one_gen p1 "$REP" "$SEED" none || exit $?
  EST=$(( (SECONDS - t0) * 3 / 2 + 30 ))     # last duration plus 50% margin
done

echo "--- phase 2: REP=1 repeats (noise floor on F) ---"
for k in 1 2 3; do
  budget_ok "$EST" "phase2 run=$k" || break
  t0=$SECONDS
  one_gen p2 1 $(( SEED + 100 + k )) none || exit $?
  EST=$(( (SECONDS - t0) * 3 / 2 + 30 ))
done

echo "--- phase 3: REP=1 with JAX persistent compilation cache (control case) ---"
export JAX_COMPILATION_CACHE_DIR=/scratch/$USER/jaxcache
mkdir -p "$JAX_COMPILATION_CACHE_DIR"
echo "JAX_COMPILATION_CACHE_DIR=$JAX_COMPILATION_CACHE_DIR"
for k in 1 2 3; do
  budget_ok "$EST" "phase3 run=$k" || break
  t0=$SECONDS
  one_gen p3 1 $(( SEED + 200 + k )) set || exit $?
  EST=$(( (SECONDS - t0) * 3 / 2 + 30 ))
done
echo "jax cache dir after phase 3: $(find "$JAX_COMPILATION_CACHE_DIR" -type f 2>/dev/null | wc -l) files, $(du -sh "$JAX_COMPILATION_CACHE_DIR" 2>/dev/null | cut -f1)"

echo
echo "=== rows written to $TSV ==="
cat "$TSV"
echo "DONE job=$JOB end=$(date -u +%FT%TZ) job_elapsed=${SECONDS}s"
