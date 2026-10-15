#!/bin/bash
# Pin dm-haiku WITHOUT letting pip touch JAX, then re-pin JAX. One last attempt.
#
# 07_fix_haiku_pin.sbatch failed, and its log shows why the approach was wrong rather
# than the versions being wrong:
#
#   before : jax 0.4.29  jaxlib 0.4.29+cuda12.cudnn91  dm-haiku 0.0.17
#   after  : jax 0.6.2   jaxlib 0.6.2                  dm-haiku 0.0.10
#
# Each `pip install dm-haiku==X` re-resolved JAX and pulled it back up to 0.6.2, so the
# loop walked dm-haiku down while pip walked JAX up. The two errors bracket the target:
#
#   jax 0.4.29 + haiku 0.0.17 -> AttributeError: jax.core has no 'take_current_trace'   (haiku too new)
#   jax 0.6.2  + haiku 0.0.10 -> AttributeError: jax has no 'linear_util'               (haiku too old)
#
# So a compatible pair exists in between; the installer just has to stop moving both
# ends at once. --no-deps installs dm-haiku alone, and JAX is re-pinned afterwards
# regardless, so the loop can only change one variable.
#
# This is the LAST attempt on AlphaDesign in this pass. If it fails, the finding is
# reported as-is: AlphaDesign is the hardest of the three installs, our week-3 prep for
# it had three separate defects (missing novobench, missing --param_path, an off-by-one
# in the wrapper's command assembly), and the source paper's own Figure 7 shows it
# producing almost no unique successes. It is the cheapest of the three to defer.
#
#SBATCH --job-name=bl08_haiku2
#SBATCH --partition=short
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
export PATH="$ROOT/miniconda3/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp
JAX_INDEX=https://storage.googleapis.com/jax-releases/jax_cuda_releases.html

# shellcheck disable=SC1091
source "$ROOT/miniconda3/bin/activate" "$ROOT/miniconda3/envs/alphadesign" || exit 10

repin_jax() {
  pip install -q --no-deps "jaxlib==0.4.29+cuda12.cudnn91" -f "$JAX_INDEX" 2>&1 | tail -2
  pip install -q --no-deps "jax==0.4.29" 2>&1 | tail -2
}

for CAND in 0.0.13 0.0.12 0.0.14; do
  echo "PROGRESS dm-haiku==$CAND with --no-deps, then re-pinning jax 0.4.29"
  pip install -q --no-deps "dm-haiku==$CAND" 2>&1 | tail -3
  repin_jax
  python - <<'PY'
import importlib.metadata as m
for p in ("jax", "jaxlib", "dm-haiku"):
    try:
        print(f"    {p:10s} {m.version(p)}")
    except Exception:                             # noqa: BLE001
        print(f"    {p:10s} absent")
PY
  if python -c "import haiku, alphadesign.dsl" 2>/tmp/haiku_err.txt; then
    echo "  SUCCESS: haiku and alphadesign.dsl both import with dm-haiku $CAND"
    break
  fi
  echo "  still failing: $(tail -1 /tmp/haiku_err.txt)"
done

echo "PROGRESS final verification"
python - <<'PY'
import importlib.metadata as m
import sys
for p in ("jax", "jaxlib", "dm-haiku", "alphafold", "chex"):
    try:
        print(f"  {p:10s} {m.version(p)}")
    except Exception:                             # noqa: BLE001
        print(f"  {p:10s} absent")
ok = True
for mod in ("jax", "haiku", "alphadesign", "alphadesign.dsl"):
    try:
        __import__(mod)
        print(f"  import {mod}: ok")
    except Exception as exc:                      # noqa: BLE001
        print(f"  import {mod}: FAILED - {type(exc).__name__}: {exc}")
        ok = False
sys.exit(0 if ok else 1)
PY
RC=$?

if [ "$RC" -ne 0 ]; then
  echo
  echo "===== AlphaDesign stays blocked, and that is the finding ====="
  echo "Three defects in the week-3 prep plus an unbounded jax[cuda12] that cannot be"
  echo "reconciled with this driver by pinning packages individually. Pinning the whole"
  echo "co-dependent set belongs in the brief. The source paper's Figure 7 shows"
  echo "AlphaDesign producing almost no unique successes, so deferring it costs least."
  exit 30
fi
echo
echo "===== alphadesign import chain clean - resubmit the TrkA and IFNAR2 runs ====="
