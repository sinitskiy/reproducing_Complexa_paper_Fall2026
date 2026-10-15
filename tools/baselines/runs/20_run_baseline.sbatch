#!/bin/bash
# Run one baseline tool on one target. This is the body of subtasks 1.1, 1.2 and 1.3.
#
# Usage:
#   sbatch 20_run_baseline.sbatch bindcraft    TrkA
#   sbatch 20_run_baseline.sbatch boltzdesign1 IFNAR2
#   sbatch 20_run_baseline.sbatch alphadesign  VEGFA
#
# ----------------------------------------------------------------------------
# The one thing this script exists to get right
#
# Week 4 lost 8.3 GPU-hours - 54% of the first half of the run - to jobs that
# generated until Slurm killed them. From that run's README:
#
#   "job labels said `1.0 GPU-h allowance`, but the allowance appeared only in the
#    label. The binding cap was the connector's time: "02:00:00", so beam, FK and
#    MCTS generated until Slurm killed them. Four jobs died at STAGE_TS EVAL_start
#    - generation and filter complete, evaluation never started, zero folded
#    complexes."
#
# BindCraft makes this worse, not better: its config says number_of_final_designs
# 100 and the tool has no internal time limit, so it runs until it collects 100
# accepted designs or something stops it. Partition gpu caps walltime at 8 h.
#
# So the cap here is enforced three times over, and the innermost one is the point:
#   1. #SBATCH --time             - Slurm's hard kill, the outer bound
#   2. timeout --signal=TERM      - fires FIRST, with a margin, so the tool gets a
#                                   chance to flush partial results to disk
#   3. the ledger below           - records what was actually spent, not what was
#                                   budgeted, so 1.4 has real numbers
#
# A job that hits the cap with partial results is a usable data point on a
# success-vs-budget curve. A job killed by Slurm mid-write is not.
# ----------------------------------------------------------------------------
#
#SBATCH --job-name=bl_run
#SBATCH --partition=gpu
#SBATCH --gres=gpu:h200:1
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
# 24G, down from 64G. Measured from sacct MaxRSS on every completed run rather than
# guessed:
#   11074806  BoltzDesign1 TrkA   ReqMem 64G   MaxRSS 5400.50M
#   11093347  AlphaDesign  TrkA   ReqMem 64G   MaxRSS 5875576K
#   11093652  AlphaDesign  IFNAR2 ReqMem 64G   MaxRSS 6096220K
#   11097167  scoring, TrkA       ReqMem 32G   MaxRSS 6214432K
#
# Every one peaked between 5.4 and 6.2 GB. The 64G request was padding, and it was
# expensive padding: on 2026-10-15 bd_IFNAR2 and bd_VEGFA sat in PENDING (Priority)
# while d4053 and d4055 each had two free h200s and 36-48 GB free, because 64G did not
# fit and 24G would have. The GPU is the scarce resource here; reserving host memory
# nobody uses is how a job queues behind its own request.
#
# 24G is roughly 4x the measured peak, which covers a target several times larger than
# anything in this set.
#SBATCH --mem=24G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
TOOL=${1:?usage: sbatch 20_run_baseline.sbatch <bindcraft|boltzdesign1|alphadesign> <target>}
TARGET=${2:?usage: sbatch 20_run_baseline.sbatch <tool> <TrkA|IFNAR2|VEGFA>}

ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"

# B_max in GPU-seconds. See README section "Budget", and note it is a PROPOSAL that
# needs group sign-off: EVALUATION_PROTOCOL.md requires B_max per difficulty
# stratum, no stratum assignment exists in the repo, and no numeric B_max exists
# anywhere. Override on the command line once the group settles it.
B_MAX_SECONDS=${B_MAX_SECONDS:-10800}        # 3 GPU-hours
KILL_MARGIN=${KILL_MARGIN:-600}              # flush window before Slurm's own kill

OUTDIR=$ROOT/results/$TARGET/$TOOL
LEDGER=$OUTDIR/spend.txt
mkdir -p "$OUTDIR"

echo "=== $TOOL / $TARGET ==="
echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} started=$(date -Is)"
echo "B_max=${B_MAX_SECONDS}s  slurm_time=${SLURM_TIMELIMIT:-see --time}  kill_margin=${KILL_MARGIN}s"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader

# Single tenancy, section 2.5: no arm may run concurrently with another on the
# same device. Check rather than assume.
OTHERS=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | wc -l)
if [ "$OTHERS" -gt 0 ]; then
  echo "FATAL: $OTHERS other process(es) already on this GPU. Section 2.5 requires"
  echo "       single tenancy; a shared device makes the timing meaningless."
  nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
  exit 15
fi

CONFIG=$ROOT/baselines/$TOOL/target_configs/$TARGET.json
[ -f "$CONFIG" ] || { echo "FATAL: no config at $CONFIG"; exit 10; }
python - "$CONFIG" <<'PY' || exit 11
import json, pathlib, sys
cfg = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
field = next((k for k in ("starting_pdb", "pdb_path", "pdb") if k in cfg), None)
p = pathlib.Path(cfg[field])
print(f"  structure: {p}")
if not p.is_file():
    sys.exit("FATAL: structure not found. Run configs/fix_target_config_paths.py first.")
print("  structure present")
PY

case "$TOOL" in
  bindcraft)
    ENV=BindCraft
    CMD=(python "$ROOT/baselines/bindcraft/run_bindcraft.py"
         --bindcraft-repo "$ROOT/BindCraft" --target "$TARGET")
    ;;
  boltzdesign1)
    ENV=boltz_design
    # The MSA must already be cached; see 10_precompute_msa.sbatch for why a GPU
    # node is the wrong place to discover it is not.
    [ -f "$ROOT/shared/msa_cache/$TARGET.fasta" ] || {
      echo "FATAL: no cached MSA input for $TARGET."
      echo "       Run: sbatch 10_precompute_msa.sbatch $TARGET"
      exit 12; }
    # boltzdesign.py line 20 does `from boltzdesign_utils import *`, and that module is
    # NOT at the repo root - it is at BoltzDesign1/boltzdesign/boltzdesign_utils.py,
    # alongside utils.py, input_utils.py, alphafold_utils.py and pyrosetta_utils.py.
    # Upstream's own notebook resolves it with `sys.path.append('./BoltzDesign1/boltzdesign')`.
    # run_boltzdesign1.py calls boltzdesign.py through `subprocess.run(command)` with no
    # cwd, so nothing puts that directory on the path and the run dies in two seconds
    # with ModuleNotFoundError. Both entries go on PYTHONPATH: the subdirectory for the
    # sibling imports, the root for anything that imports `boltzdesign.<x>` or `boltz`.
    # Doing it this way rather than changing cwd keeps the outputs under this run's
    # results directory, where collect_baseline_results.py looks for them.
    export PYTHONPATH="$ROOT/BoltzDesign1/boltzdesign:$ROOT/BoltzDesign1${PYTHONPATH:+:$PYTHONPATH}"
    echo "  PYTHONPATH=$PYTHONPATH"
    [ -f "$ROOT/BoltzDesign1/boltzdesign/boltzdesign_utils.py" ] || {
      echo "FATAL: boltzdesign_utils.py not where expected; upstream layout changed"; exit 18; }
    CMD=(python "$ROOT/baselines/boltzdesign1/run_boltzdesign1.py"
         --boltzdesign-repo "$ROOT/BoltzDesign1" --target "$TARGET")
    ;;
  alphadesign)
    ENV=alphadesign
    # KNOWN GAP, found 2026-10-14 by reading the wrapper: run_alphadesign.py accepts
    # only --alphadesign-repo and --target, and never passes --param_path through to
    # template_binder_simple.py, even though alpha-design's README lists it as
    # required. Exporting AF_PARAMS is the most we can do without editing a group
    # file; if the design script does not read the environment, the wrapper needs a
    # --param_path passthrough added. That is a one-line change to
    # baselines/alphadesign/run_alphadesign.py and belongs in a reviewed commit, not
    # in a run script. This is the second omission in the week-3 AlphaDesign prep,
    # after the missing novobench checkout.
    export AF_PARAMS=$ROOT/shared/af2_params
    export ALPHAFOLD_PARAMS=$ROOT/shared/af2_params
    echo "  AF_PARAMS=$AF_PARAMS (exported; wrapper does not pass --param_path)"
    CMD=(python "$ROOT/baselines/alphadesign/run_alphadesign.py"
         --alphadesign-repo "$ROOT/alpha-design" --target "$TARGET")
    ;;
  *) echo "FATAL: unknown tool $TOOL"; exit 13 ;;
esac

[ -d "$CONDA_ROOT/envs/$ENV" ] || { echo "FATAL: conda env $ENV missing - run the install steps"; exit 14; }
# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/$ENV" || exit 16

cd "$OUTDIR" || exit 17
T0=$(date +%s)
echo "STAGE_TS GEN_start $(date -u +%FT%TZ)"
echo "CMD: ${CMD[*]}"

# How many times to invoke the tool inside this one allocation.
#
# Measured 2026-10-14: BoltzDesign1 produces ONE stochastic design per invocation and
# exits, taking 543-662 s. Two runs with identical settings gave different binder
# lengths (98 and 70) and different metrics, so each call is an independent sample.
# Its `--num_designs` flag is accepted but does not change how many designs land in
# results_final. The way to spend a budget with this tool is therefore to call it
# repeatedly, not to pass a larger number.
#
# That matters for matched compute: a single call finishes at about 5% of B_max, so a
# one-shot run measures "what the tool does by default" rather than "what the tool
# achieves on the search arm's budget", and section 2 is explicitly about the latter.
# Looping until the budget is gone is what makes the comparison a comparison.
case "$TOOL" in
  boltzdesign1) REPEAT=${REPEAT:-99} ;;   # bounded by the budget below, not by this
  *)            REPEAT=${REPEAT:-1}  ;;   # the others are not known to behave this way
esac
echo "  repeat budget: up to $REPEAT invocations, or until B_max is spent"

RC=0
ATTEMPT=0
PRODUCED=0
DEADLINE=$((T0 + B_MAX_SECONDS - KILL_MARGIN))
while [ "$ATTEMPT" -lt "$REPEAT" ]; do
  NOW=$(date +%s)
  REMAIN=$((DEADLINE - NOW))
  # Stop before starting a call that cannot finish. 300 s is below the fastest
  # observed design, so anything less than that would only produce a killed process.
  if [ "$REMAIN" -lt 300 ]; then
    echo "STAGE_TS BUDGET_spent remaining=${REMAIN}s after $ATTEMPT invocation(s)"
    RC=124
    break
  fi
  ATTEMPT=$((ATTEMPT + 1))
  echo "STAGE_TS CALL_start n=$ATTEMPT remaining=${REMAIN}s $(date -u +%FT%TZ)"

  # The cap that actually binds. --signal=TERM gives the tool a chance to write what
  # it has; --kill-after promotes to SIGKILL if it ignores that.
  timeout --signal=TERM --kill-after=120 "$REMAIN" "${CMD[@]}" 2>&1 | tail -60
  CALL_RC=${PIPESTATUS[0]}
  echo "STAGE_TS CALL_end n=$ATTEMPT rc=$CALL_RC"

  if [ "$CALL_RC" -ne 0 ]; then
    RC=$CALL_RC
    [ "$ATTEMPT" -eq 1 ] && break    # first call failed: a real failure, report it
    echo "  invocation $ATTEMPT failed after $PRODUCED successful one(s); stopping here"
    RC=0                             # earlier designs are still valid output
    break
  fi

  # Park this design so the next invocation cannot overwrite it. Without this the
  # tool writes to the same results_final path every time and only the last survives.
  if [ -d "$OUTDIR/outputs" ]; then
    mkdir -p "$OUTDIR/designs"
    mv "$OUTDIR/outputs" "$OUTDIR/designs/design_$(printf '%02d' "$ATTEMPT")"
    PRODUCED=$((PRODUCED + 1))
  fi
done

T1=$(date +%s)
ELAPSED=$((T1 - T0))
echo "STAGE_TS GEN_end $(date -u +%FT%TZ)  rc=$RC  elapsed=${ELAPSED}s"
echo "  invocations=$ATTEMPT  designs_parked=$PRODUCED"

case "$RC" in
  0)   STATUS="completed" ;;
  124) STATUS="hit_B_max"  ; echo "NOTE: stopped at B_max, not a failure. Partial design list is a valid curve point." ;;
  137) STATUS="killed"     ; echo "WARNING: SIGKILL. Partial results may be truncated." ;;
  *)   STATUS="failed_rc$RC" ;;
esac

# Spend ledger in section 2's terms: GPU-seconds, end to end, this arm only.
# Generation, in-loop verifier calls, filtering, retries and failed trajectories
# are all inside ELAPSED because they all happened inside this one allocation.
{
  echo "tool              $TOOL"
  echo "target            $TARGET"
  echo "status            $STATUS"
  echo "slurm_job_id      ${SLURM_JOB_ID:-none}"
  echo "host              $(hostname -f)"
  echo "gpu               $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
  echo "driver            $(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)"
  echo "gpus_allocated    1"
  echo "b_max_seconds     $B_MAX_SECONDS"
  echo "invocations       $ATTEMPT"
  echo "designs_parked    $PRODUCED"
  echo "elapsed_seconds   $ELAPSED"
  echo "gpu_seconds       $ELAPSED        # 1 GPU x wall, single-tenant, end to end"
  echo "gpu_hours         $(awk "BEGIN{printf \"%.4f\", $ELAPSED/3600}")"
  echo "fraction_of_bmax  $(awk "BEGIN{printf \"%.3f\", $ELAPSED/$B_MAX_SECONDS}")"
  echo "charged_excludes  held-out evaluation, one-time setup, shared target preprocessing"
  echo "started_utc       $(date -u -d "@$T0" +%FT%TZ 2>/dev/null || echo "$T0")"
  echo "ended_utc         $(date -u -d "@$T1" +%FT%TZ 2>/dev/null || echo "$T1")"
} | tee "$LEDGER"

# sacct is the authority on what Slurm actually charged; the ledger above is what
# we measured. Keeping both is how week 4 caught its own curve bug.
if [ -n "${SLURM_JOB_ID:-}" ]; then
  sacct -j "$SLURM_JOB_ID" --units=M \
    --format=JobID,JobName%22,Partition,AllocTRES%44,Elapsed,TotalCPU,State,ExitCode \
    > "$OUTDIR/sacct_${SLURM_JOB_ID}.txt" 2>/dev/null
  echo
  cat "$OUTDIR/sacct_${SLURM_JOB_ID}.txt"
fi

echo
echo "Designs written under $OUTDIR - these are the files R8 requires to ship with"
echo "any count derived from them. Do not report a number without committing them."

# Propagate the real outcome to Slurm.
#
# The first version of this script ended in a bare `exit 0`, so four runs that had
# failed inside a second each showed up as State=COMPLETED in sacct while their
# ledgers said failed_rc1. A job state that disagrees with the ledger is worse than
# no job state: it makes a failed run look like a finished one in every summary that
# reads sacct rather than the ledger.
#
# Hitting B_max is deliberately NOT a failure - section 2.4 treats a partial design
# list at a known budget as a valid curve point - so exit 0 for that case only.
case "$STATUS" in
  completed|hit_B_max) exit 0 ;;
  *) echo "EXIT: reporting failure to Slurm (status=$STATUS)"; exit 1 ;;
esac
