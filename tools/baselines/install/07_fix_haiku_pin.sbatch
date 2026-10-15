#!/bin/bash
# Pin dm-haiku to a version that matches the pinned JAX in the alphadesign env.
#
# After 03_install_alphadesign.sbatch, every import test passed but the first design
# run died with:
#
#   File ".../haiku/_src/dot.py", line 44, in <module>
#     take_current_trace = jax.core.take_current_trace
#   AttributeError: module 'jax.core' has no attribute 'take_current_trace'
#
# `jax.core.take_current_trace` is a newer JAX API. alpha-design's setup.py asks for an
# unbounded `jax[cuda12]`, so pip installed jax 0.6.2 together with a contemporaneous
# dm-haiku; step 5 of the install then pinned JAX back to 0.4.29 for this cluster's
# driver but left dm-haiku where it was. The pin fixed one half of the pair.
#
# This is the same failure mode as week 4's cpu08 repair job, one layer further in:
# pinning one package after the resolver has run leaves its peers mismatched. The
# general lesson for the brief is that an unbounded dependency cannot be fixed by
# pinning a single package afterwards - the whole cluster of co-dependent packages has
# to be pinned together.
#
# 0.0.12 is the dm-haiku release contemporaneous with jax 0.4.x. If it still mismatches,
# the import test below says so rather than leaving a broken env for a GPU node to find.
#
#SBATCH --job-name=bl07_haiku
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
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR"

# shellcheck disable=SC1091
source "$ROOT/miniconda3/bin/activate" "$ROOT/miniconda3/envs/alphadesign" || exit 10

echo "PROGRESS before"
python - <<'PY'
import importlib.metadata as m
for p in ("jax", "jaxlib", "dm-haiku", "optax", "chex", "flax"):
    try:
        print(f"  {p:10s} {m.version(p)}")
    except Exception:                             # noqa: BLE001
        print(f"  {p:10s} absent")
PY

for CAND in 0.0.12 0.0.11 0.0.10; do
  echo "PROGRESS trying dm-haiku==$CAND"
  pip install -q "dm-haiku==$CAND" 2>&1 | tail -4
  if python -c "import haiku" 2>/dev/null; then
    echo "  dm-haiku $CAND imports cleanly"
    break
  fi
  echo "  dm-haiku $CAND still fails to import, trying the next one"
done

echo "PROGRESS verify the whole chain the design script needs"
python - <<'PY'
import importlib.metadata as m
import sys
for p in ("jax", "jaxlib", "dm-haiku", "alphafold"):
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
  echo "===== alphadesign env still broken ====="
  echo "Report this rather than trying more versions blindly. The honest finding is that"
  echo "alpha-design's unbounded jax[cuda12] cannot be reconciled with this cluster's"
  echo "CUDA 12.8 driver by pinning packages one at a time, and the whole co-dependent"
  echo "set (jax, jaxlib, dm-haiku, chex, optax, alphafold) needs pinning together -"
  echo "which is a change to the brief, not to a run script."
  exit 30
fi

echo
echo "===== alphadesign import chain is clean ====="
echo "Next: resubmit the AlphaDesign runs for TrkA and IFNAR2."
