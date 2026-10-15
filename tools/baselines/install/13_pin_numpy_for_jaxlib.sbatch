#!/bin/bash
# Make the evaluator environment's 2023-era pins agree with each other: numpy below
# 2.0 for jaxlib's C ABI, and dm-haiku below 0.0.17 for jax 0.4.20's internals.
#
#   sbatch 13_pin_numpy_for_jaxlib.sbatch
#
# ------------------------------------------------------------------ what broke
#
# 30_score_designs.sbatch got through cif->pdb and all of ProteinMPNN (16 fasta
# files, 8 sequences each, ~2.8 s per design) and then died on `import jax`:
#
#   AttributeError: _ARRAY_API not found
#   ...
#   NumPy 2.4.6 as it may crash. To support both 1.x and 2.x versions of NumPy,
#   modules must be compiled with NumPy 2.0.
#
# jaxlib ships compiled extension modules. `jaxlib 0.4.20+cuda12.cudnn89` was built
# in 2023, against the NumPy 1.x C API, and NumPy 2.0 changed that ABI. The env has
# numpy 2.4.6 because nothing in af2_binder_design.yml constrains it - the file was
# written when "numpy" could only mean 1.x, so the constraint was never stated.
#
# This is the same class of problem as the dm-haiku/jax mismatch that 07 and 08 dealt
# with: an environment file from a pinned era, resolved in the present.
#
# ------------------------------------------------------------------ the choice
#
# Two ways to make jax and numpy agree:
#
#   a) raise jaxlib to a build that supports NumPy 2
#   b) lower numpy to 1.x
#
# (a) means changing the evaluator's declared jax version. af2_binder_design.yml pins
# `jax[cuda12_pip]==0.4.20` explicitly, and section 1 of EVALUATION_PROTOCOL.md is
# about declaring each arm's predictors - the evaluator least of all should drift.
#
# (b) restores what the file assumed when it was written. numpy<2 is not a deviation
# from the declared environment; it is the environment the declaration described.
#
# So: numpy 1.26.4, which is above tensorflow 2.21's floor and within jaxlib's ABI.
#
# ------------------------------------------------------------------ the risk
#
# Everything else in the env has to survive the downgrade, and two things in it were
# installed AFTER numpy 2 was already present:
#   tensorflow 2.21.0 (pip, moved there in 09 over a conda-forge clobber)
#   pyrosetta 2026.39+release.49e05e797c (pip, from the east mirror in 12)
# so step 3 re-imports every one of them and fails loudly rather than leaving a
# half-working evaluator to be discovered on a GPU node.
#
#SBATCH --job-name=bl13_numpy
#SBATCH --partition=short
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
PY=$CONDA_ROOT/envs/af2_binder_design/bin/python
export PATH="$CONDA_ROOT/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp

[ -x "$PY" ] || { echo "FATAL: af2_binder_design env missing"; exit 10; }
echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} started=$(date -Is)"

echo "PROGRESS step=1/4 before"
"$PY" - <<'PYBEFORE'
import importlib.metadata as m
for p in ("numpy", "jax", "jaxlib", "tensorflow", "dm-haiku", "pyrosetta"):
    try:
        print(f"  {p:12s} {m.version(p)}")
    except Exception:                                      # noqa: BLE001
        print(f"  {p:12s} absent")
PYBEFORE

# --no-deps so pip changes numpy and nothing else. Without it the resolver is free to
# move jax, tensorflow or pyrosetta to satisfy their own numpy ranges, and 07 is the
# record of what that costs: pinning one package while the resolver moves another is
# how an env ends up worse than it started.
echo "PROGRESS step=2/4 downgrade numpy  t=$(( $(date +%s) - START ))s"
"$PY" -m pip install --no-deps --force-reinstall "numpy==1.26.4" 2>&1 | tail -4
RC=${PIPESTATUS[0]}
echo "  pip rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: numpy downgrade failed"; exit 20; }

# ------------------------------------------------------------ dm-haiku vs jax
#
# Fixing numpy let `import jax` through, which immediately uncovered the next layer:
#
#   import haiku   FAILED - AttributeError: module 'jax.core' has no attribute
#                           'take_current_trace'
#
# dm-haiku 0.0.17 reaches into jax.core internals that jax 0.4.20 does not have. The
# yml pins jax and leaves dm-haiku unpinned, so pip installed the current release
# against a 2023 jax. Nothing caught it earlier because 09's own import check lives in
# its step 5 and job 11093310 died at step 4 on the PyRosetta download.
#
# This exact error was already solved once in this project, in the alphadesign env -
# see 07 (failed) and 08 (worked). The answer there was dm-haiku 0.0.13 installed with
# --no-deps. 07 is kept as the record of why --no-deps matters: without it, each
# `pip install dm-haiku==X` re-resolved jax and walked it UP, so the loop walked
# dm-haiku down while pip walked jax up and the two never met.
#
# Same fix here, against jax 0.4.20 rather than 0.4.29.
HAIKU_WANT=0.0.13
JAX_INDEX=https://storage.googleapis.com/jax-releases/jax_cuda_releases.html

echo "PROGRESS step=3/4 pin dm-haiku to $HAIKU_WANT  t=$(( $(date +%s) - START ))s"
JAX_BEFORE=$("$PY" -c "import importlib.metadata as m;print(m.version('jax'))" 2>/dev/null)
JAXLIB_BEFORE=$("$PY" -c "import importlib.metadata as m;print(m.version('jaxlib'))" 2>/dev/null)
echo "  jax $JAX_BEFORE / jaxlib $JAXLIB_BEFORE before"

"$PY" -m pip install -q --no-deps "dm-haiku==$HAIKU_WANT" 2>&1 | tail -3

JAX_AFTER=$("$PY" -c "import importlib.metadata as m;print(m.version('jax'))" 2>/dev/null)
JAXLIB_AFTER=$("$PY" -c "import importlib.metadata as m;print(m.version('jaxlib'))" 2>/dev/null)
echo "  jax $JAX_AFTER / jaxlib $JAXLIB_AFTER after"

# --no-deps should leave them alone. Checked rather than assumed, because 07's whole
# failure mode was pip moving jax behind the fix's back.
if [ "$JAX_AFTER" != "$JAX_BEFORE" ] || [ "$JAXLIB_AFTER" != "$JAXLIB_BEFORE" ]; then
  echo "  jax moved despite --no-deps; re-pinning to $JAX_BEFORE / $JAXLIB_BEFORE"
  "$PY" -m pip install -q --no-deps "jaxlib==$JAXLIB_BEFORE" -f "$JAX_INDEX" 2>&1 | tail -2
  "$PY" -m pip install -q --no-deps "jax==$JAX_BEFORE" 2>&1 | tail -2
fi
# numpy too: --no-deps protects it, but it is the thing this job exists to set.
NP=$("$PY" -c "import importlib.metadata as m;print(m.version('numpy'))" 2>/dev/null)
[ "$NP" = "1.26.4" ] || {
  echo "  numpy drifted to $NP; restoring 1.26.4"
  "$PY" -m pip install -q --no-deps --force-reinstall "numpy==1.26.4" 2>&1 | tail -2
}

echo "PROGRESS step=4/4 re-import everything that matters  t=$(( $(date +%s) - START ))s"
"$PY" - <<'PYCHECK'
import importlib.metadata as m
import sys

print(f"  numpy now {m.version('numpy')}")

ok = True
# jax first: it is what failed, and jaxlib's compiled extensions are the reason.
for mod in ("numpy", "jax", "jaxlib", "haiku", "tree", "tensorflow", "pyrosetta", "Bio"):
    try:
        __import__(mod)
        print(f"  import {mod:12s} ok")
    except Exception as exc:                               # noqa: BLE001
        print(f"  import {mod:12s} FAILED - {type(exc).__name__}: {exc}")
        ok = False

# Importing jax is not the same as jax being able to see the GPU, but this job runs on
# a CPU partition, so that check belongs to the scoring job and not here. What matters
# now is that the extension modules load at all.
if ok:
    import jax
    import numpy as np
    x = jax.numpy.asarray(np.arange(6, dtype="float32")).reshape(2, 3)
    print(f"  jax.numpy round trip ok, shape {x.shape}, sum {float(x.sum())}")

    import pyrosetta
    pyrosetta.init("-mute all")
    p = pyrosetta.pose_from_sequence("AAAA")
    print(f"  pyrosetta still works after the downgrade, {p.size()} residues")

sys.exit(0 if ok else 1)
PYCHECK
[ $? -eq 0 ] || { echo "FATAL: the downgrade broke something; evaluator not usable"; exit 30; }

echo
echo "===== evaluator pins reconciled in $(( $(date +%s) - START ))s ====="
echo "  numpy    1.26.4   (jaxlib 0.4.20's C ABI predates NumPy 2.0)"
echo "  dm-haiku $HAIKU_WANT   (0.0.17 needs jax.core internals jax 0.4.20 lacks)"
echo "Not a deviation: af2_binder_design.yml pins jax 0.4.20 and states no numpy"
echo "constraint because none was needed when it was written. 1.26.4 is the numpy"
echo "that pin always implied."
echo
echo "Next: sbatch runs/30_score_designs.sbatch TrkA boltzdesign1 both"
