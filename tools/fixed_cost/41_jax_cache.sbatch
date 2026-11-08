#!/bin/bash
#SBATCH --job-name=jaxcache
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#
# The control arm that subtasks8 section 6.1 asked for and that run 11510388 did not deliver.
#
# ---------------------------------------------------------------------------
# WHY THE FIRST ATTEMPT DID NOT ANSWER THIS
#
# 40_fixed_cost.sbatch ran phase 3 with JAX_COMPILATION_CACHE_DIR set and reported:
#
#     jax cache dir after phase 3: 0 files, 0
#
# in both jobs that reached it. That reads like "nothing to cache", which is one of the two
# answers section 6.1 wanted to distinguish. It is not that answer. Every invocation in that
# job carried `++generation.reward_model=null`, held fixed from tr_indep.sbatch so the
# configuration would match a characterised one. With the reward model off, the generation
# path is PyTorch end to end -- `grep -ic jax` over the generate logs returns 0 -- so JAX
# never compiled anything and an empty cache directory is the only possible outcome. The
# experiment held the variable fixed at the value that removes the effect.
#
# Three of the five categories in tr_indep.sbatch DO use the reward model: beam-search,
# fk-steering and mcts set no `reward_model` override, so they take the default in
# configs/pipeline/binder/binder_generate.yaml, which is
#
#     reward_models.af2folding: proteinfoundation.rewards.alphafold2_reward.AF2RewardModel
#
# and `rewards/alphafold2_reward.py` is one of only two files under `rewards/` that import
# JAX. independent and refine are the two that pass `reward_model=null`. So the JAX compile
# that option 2 proposes to cache exists on three of the five categories and on neither of
# the two that 40_fixed_cost.sbatch copied its settings from.
#
# This job uses the already-declared but never-invoked variant:
#
#     GENOV_independent_reward=('++generation.search.algorithm=single-pass')
#
# single-pass with the reward model left on. That is the cheapest configuration that still
# reaches JAX: one sample, one AF2 evaluation, so the compile is the dominant term and the
# cache's effect on it is as visible as it can be made.
#
# ---------------------------------------------------------------------------
# WHAT RUN 11510388 / 11511143 / 11511144 DID ESTABLISH, which shapes the design below
#
# Three jobs, each starting with an invocation at REP=1, on two nodes:
#
#     11510388  d4055  22:20 local, files unread for 11 days   first call 1243 s
#     11511143  d4052  22:06 local, first job on that node      first call  462 s
#     11511144  d4052  22:22 local, node already warm           first call   83 s
#
# Steady-state invocations in all three jobs sit at 83-220 s regardless of REP. So the large
# first-call term is a cold file cache, not a standing per-job cost, and it decays as the
# files get read. Two consequences for this job:
#
#   1. The FIRST invocation is uninterpretable and is discarded. It is labelled p0 and
#      excluded from every comparison below, rather than being quietly averaged in.
#   2. Phases are interleaved, not blocked. A cold-to-warm drift over the job would otherwise
#      land entirely on whichever phase ran first and would be indistinguishable from the
#      cache effect this job is trying to measure.
#
# ---------------------------------------------------------------------------
# DESIGN
#
#   p0   1 invocation, no cache, DISCARDED -- absorbs the cold-cache transient
#   pB1  cache set, cache dir empty    -> populates it, expected to be no faster
#   pB2  cache set, cache dir warm     -> the benefit, if there is one
#   pA1  cache unset                   -> the control, run between two cached calls
#   pB3  cache set, cache dir warm
#   pA2  cache unset
#
# Read as: median(pB2, pB3) against median(pA1, pA2). p0 and pB1 are excluded by design and
# are reported so a reader can see they were excluded rather than missing.
#
# PREDICTION, registered before the run: if JAX compiles anything on this path, the cache
# directory is non-empty after pB1 and pB2/pB3 beat pA1/pA2. If the directory is still empty,
# the reward model does not reach JAX either and option 2 of CAN_AMORTIZE_PER_PAIR_COST.md
# has nothing to act on, on any configuration this project runs.
#
# ---------------------------------------------------------------------------
# THE COLLISION FIX
#
# 11511143 and 11511144 both wrote to $BASE/chunks/fixedcost -- a fixed directory name with no
# job id in it -- because an sbatch that reported
#
#     Batch job submission failed: Unexpected message received
#
# had in fact submitted. The retry made a second job, the two ran concurrently on one node,
# and each truncated the other's TSV on startup. The per-job stdout files were unaffected and
# the two runs were separated from those, but the shared TSV is unusable. JOBDIR now carries
# the slurm job id.
# ---------------------------------------------------------------------------

set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
JOB=jaxcache_${SLURM_JOB_ID:-manual}
JOBDIR=$BASE/chunks/$JOB
mkdir -p "$JOBDIR"

export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS_gpu.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled

source "$BASE/env/.venv/bin/activate" || { echo "FATAL: no venv at $BASE/env/.venv"; exit 10; }
cd "$R" || { echo "FATAL: no repo at $R"; exit 11; }
source ./env.sh

# The default reward model in configs/pipeline/binder/binder_generate.yaml is
# rewards.alphafold2_reward.AF2RewardModel, which is the project's only JAX consumer and
# takes its weights from $AF2_DIR. If that is unset the reward model cannot load, the run
# falls back to the no-JAX path, and this job would repeat 11510388's mistake while looking
# like it had answered the question. Fail here instead.
[ -n "${AF2_DIR:-}" ] && [ -d "${AF2_DIR:-}" ] || {
  echo "FATAL: AF2_DIR unset or not a directory (AF2_DIR='${AF2_DIR:-}')."
  echo "Without it the AF2 reward model cannot load and this job measures the same"
  echo "PyTorch-only path run 11510388 already measured."
  exit 12
}
echo "AF2_DIR=$AF2_DIR ($(find "$AF2_DIR" -maxdepth 2 -type f 2>/dev/null | wc -l) files)"

CACHE_DIR=/scratch/$USER/jaxcache_$JOB
rm -rf "$CACHE_DIR"; mkdir -p "$CACHE_DIR"      # start genuinely empty, not merely present

TSV=$JOBDIR/jax_cache.tsv
printf 'phase\tseed\twall_s\trc\tjax_cache\tcache_files_before\tcache_files_after\tuse\n' > "$TSV"

echo "=== ALY6980 / week8 / JAX compilation cache control ==="
echo "job=$JOB node=$(hostname) slurm=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
echo "cache_dir=$CACHE_DIR"

TEL=$JOBDIR/telemetry.csv
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
trap 'pkill -P "$SMI_PID" 2>/dev/null; kill "$SMI_PID" 2>/dev/null' EXIT TERM INT

TID=33_TrkA
LEN=67
SEED=30000
# The difference from 40_fixed_cost.sbatch is the absence of reward_model=null. Everything
# else is held at the same values, so the two jobs are comparable invocation for invocation.
GEN=('++generation.search.algorithm=single-pass')

BUDGET_S=3540

count_cache() { find "$CACHE_DIR" -type f 2>/dev/null | wc -l; }

# one_gen PHASE SEED CACHE_ON USE
one_gen() {
  local PH=$1 SD=$2 CACHE_ON=$3 USE=$4
  local CH="jc_${PH}_s${SD}"
  mkdir -p "$JOBDIR/$CH"
  local before; before=$(count_cache)
  if [ "$CACHE_ON" = "set" ]; then
    export JAX_COMPILATION_CACHE_DIR="$CACHE_DIR"
  else
    unset JAX_COMPILATION_CACHE_DIR
  fi
  local t0=$SECONDS
  complexa generate configs/search_binder_local_pipeline.yaml \
      "++run_name=$CH" "++seed=$SD" "++generation.task_name=$TID" \
      "++generation.dataloader.dataset.nres.low=$LEN" \
      "++generation.dataloader.dataset.nres.high=$LEN" \
      "++generation.dataloader.dataset.nres.nsamples=1" \
      "++generation.dataloader.dataset.nrepeat_per_sample=1" \
      "${GEN[@]}" > "$JOBDIR/$CH/generate.log" 2>&1
  local rc=$?
  local dur=$(( SECONDS - t0 ))
  local after; after=$(count_cache)
  printf '%s\t%d\t%d\t%d\t%s\t%d\t%d\t%s\n' \
         "$PH" "$SD" "$dur" "$rc" "$CACHE_ON" "$before" "$after" "$USE" >> "$TSV"
  echo "JC phase=$PH seed=$SD wall=${dur}s rc=$rc cache=$CACHE_ON files=${before}->${after} use=$USE job_elapsed=${SECONDS}s"
  [ "$rc" -eq 0 ] || { echo "FATAL: generate failed (rc=$rc) at phase=$PH"; tail -40 "$JOBDIR/$CH/generate.log"; return "$rc"; }
  return 0
}

budget_ok() {
  if (( SECONDS + $1 > BUDGET_S )); then
    echo "BUDGET: elapsed=${SECONDS}s est=$1s budget=${BUDGET_S}s -> stop before $2"
    return 1
  fi
  return 0
}

# EST tracks the MOST RECENT invocation plus 50%, never a running maximum. A maximum ratchets
# up on the first call -- which is the outlier by construction here -- and then refuses every
# later phase. That is what cost run 11510388 its phase 3 with 1236 s of budget unspent.
EST=900
run_step() {   # run_step PHASE SEED CACHE_ON USE LABEL
  budget_ok "$EST" "$5" || return 9
  local t0=$SECONDS
  one_gen "$1" "$2" "$3" "$4" || exit $?
  EST=$(( (SECONDS - t0) * 3 / 2 + 30 ))
  return 0
}

echo "--- p0: discarded warm-up, absorbs the cold-file-cache transient ---"
run_step p0  $(( SEED + 0 )) none discard "p0"

echo "--- interleaved: pB populates then benefits, pA is the control between them ---"
run_step pB1 $(( SEED + 11 )) set  populate "pB1"
run_step pB2 $(( SEED + 12 )) set  compare  "pB2"
run_step pA1 $(( SEED + 21 )) none compare  "pA1"
run_step pB3 $(( SEED + 13 )) set  compare  "pB3"
run_step pA2 $(( SEED + 22 )) none compare  "pA2"

echo
echo "cache dir: $(count_cache) files, $(du -sh "$CACHE_DIR" 2>/dev/null | cut -f1)"
echo "did any invocation touch JAX at all:"
grep -ilE 'jax' "$JOBDIR"/jc_*/generate.log 2>/dev/null | sed 's|.*/\(jc_[^/]*\)/.*|  \1 mentions jax|' || echo "  no generate.log mentions jax"
echo
echo "=== rows written to $TSV ==="
cat "$TSV"
echo "DONE job=$JOB end=$(date -u +%FT%TZ) job_elapsed=${SECONDS}s"
