#!/bin/bash
#SBATCH --job-name=nodecfg
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#
# Separates two things that commit 281dc85e ran together and attributed to the wrong one.
#
# ---------------------------------------------------------------------------
# THE CLAIM THIS TESTS, WHICH IS MINE AND MAY BE WRONG
#
# findings/CAN_AMORTIZE_PER_PAIR_COST.md now says, under "The number does not transfer":
#
#     Same node family, same request, same configuration, and a factor of two to three in
#     wall time between two software environments. /scratch/$USER/hw6run/env/.venv is a
#     separate build from the one that run used, and nothing read so far says why.
#
# Job 11512852 then ran on d4053 out of the SAME venv and came back at 59-83 s per
# invocation -- inside week 6's own 55-67 s range. If the venv were the explanation, it
# could not have done that. So the attribution to "two software environments" is not
# established, and the alternative is the node or its co-tenants: `sinfo` reports d4052,
# d4053 and d4055 all `mixed`, so every one of these runs shared its node with other users.
#
# The comparison is also confounded in the opposite direction from the one that matters.
# 11512852 had the AF2 reward model ON and still ran FASTER than 11510388 at 91-195 s with
# the reward model OFF. More work finishing sooner means the difference is not in the work.
#
# ---------------------------------------------------------------------------
# DESIGN: one node, both configurations, interleaved
#
#   p0     reward off, DISCARDED -- absorbs the cold-file-cache transient that
#          11510388/11511143/11511144 established
#   then   on, off, on, off, on, off
#
# Pinned to d4055 with --nodelist, which is where 11510388 ran and where week 6 ran part of
# its own. That makes three readings possible from one job:
#
#   * reward on vs reward off, same node, same job, minutes apart -- the configuration
#     effect, with node and co-tenancy held fixed. This is the only clean one.
#   * d4055 reward-off here against 11510388's 91-195 s reward-off on d4055 eleven hours
#     earlier -- reproducibility of this environment on this node over time.
#   * d4055 reward-on here against 11512852's 59-83 s reward-on on d4053 -- the node effect,
#     with the configuration held fixed.
#
# Interleaved rather than blocked for the same reason as 41_jax_cache.sbatch: a warm-up
# drift across the job would otherwise land entirely on whichever arm ran first.
#
# PREDICTION, registered before the run. If the venv is the explanation, every invocation
# here lands at 91-195 s and the d4053 result is the anomaly. If the node or its co-tenants
# are, the reward-off invocations here land near 59-83 s and the pushed sentence needs
# correcting. If reward-off is genuinely slower than reward-on -- which would be strange --
# the two arms separate within this job and nothing about nodes is needed to explain it.
#
# This job is NOT a measurement of the fixed cost. It exists to find out whether a sentence
# I pushed is true.
# ---------------------------------------------------------------------------

set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
JOB=nodecfg_${SLURM_JOB_ID:-manual}
JOBDIR=$BASE/chunks/$JOB
mkdir -p "$JOBDIR"

export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled
unset JAX_COMPILATION_CACHE_DIR                  # no cache on either arm, so it is not a variable

source "$BASE/env/.venv/bin/activate" || { echo "FATAL: no venv at $BASE/env/.venv"; exit 10; }
cd "$R" || { echo "FATAL: no repo at $R"; exit 11; }
source ./env.sh

TSV=$JOBDIR/node_vs_config.tsv
printf 'phase\tseed\treward\twall_s\trc\tuse\n' > "$TSV"

echo "=== ALY6980 / week8 / node against configuration ==="
echo "job=$JOB node=$(hostname) slurm=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
echo "co-tenancy on this node right now:"
squeue -w "$(hostname)" -h -o '  %i %u %C cpus %b' 2>/dev/null | head -12
echo "  (this job is one of the rows above; the others are what it shares the node with)"

TID=33_TrkA
LEN=67
SEED=40000
BUDGET_S=1740                                     # 0.5 GPU-h minus a minute

# one_gen PHASE SEED REWARD USE    REWARD is on|off
one_gen() {
  local PH=$1 SD=$2 RW=$3 USE=$4
  local CH="nc_${PH}_s${SD}"
  mkdir -p "$JOBDIR/$CH"
  local -a GEN=('++generation.search.algorithm=single-pass')
  [ "$RW" = "off" ] && GEN+=('++generation.reward_model=null')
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
  printf '%s\t%d\t%s\t%d\t%d\t%s\n' "$PH" "$SD" "$RW" "$dur" "$rc" "$USE" >> "$TSV"
  echo "NC phase=$PH seed=$SD reward=$RW wall=${dur}s rc=$rc use=$USE job_elapsed=${SECONDS}s"
  [ "$rc" -eq 0 ] || { echo "FATAL: generate failed (rc=$rc) at $PH"; tail -40 "$JOBDIR/$CH/generate.log"; return "$rc"; }
  return 0
}

EST=400
run_step() {   # run_step PHASE SEED REWARD USE
  if (( SECONDS + EST > BUDGET_S )); then
    echo "BUDGET: elapsed=${SECONDS}s est=${EST}s budget=${BUDGET_S}s -> stop before $1"
    return 9
  fi
  local t0=$SECONDS
  one_gen "$1" "$2" "$3" "$4" || exit $?
  EST=$(( (SECONDS - t0) * 3 / 2 + 30 ))          # last duration plus 50%, never a maximum
  return 0
}

echo "--- p0: discarded warm-up ---"
run_step p0 $(( SEED + 0 )) off discard

echo "--- interleaved: reward on against reward off, same node, same job ---"
run_step on1  $(( SEED + 11 )) on  compare
run_step off1 $(( SEED + 21 )) off compare
run_step on2  $(( SEED + 12 )) on  compare
run_step off2 $(( SEED + 22 )) off compare
run_step on3  $(( SEED + 13 )) on  compare
run_step off3 $(( SEED + 23 )) off compare

echo
echo "=== rows written to $TSV ==="
cat "$TSV"
echo "DONE job=$JOB node=$(hostname) end=$(date -u +%FT%TZ) job_elapsed=${SECONDS}s"
