#!/bin/bash
# Make the evaluator actually use the GPU it is allocated.
#
#   sbatch 15_fix_cudnn_for_jaxlib.sbatch
#
# Runs on the gpu partition on purpose: the only check that means anything here is
# `jax.devices()` on a node with a GPU, and the login node has none - a CPU answer
# there is correct and tells you nothing.
#
# ---------------------------------------------------------------------- the find
#
# 30_score_designs.sbatch was folding at 148-260 s per structure on an H200. A
# ~190-residue complex with max_extra_msa=5 and max_msa_clusters=5 should take on the
# order of ten seconds there, so the rate itself was the symptom.
#
# The first hypothesis was XLA recompiling per sequence length, since the BoltzDesign1
# designs are all different lengths. It was wrong, and measuring killed it: AlphaDesign's
# designs are ALL 85-residue binders on the same 101-residue target - one single shape -
# and result_0 took 260 s while result_1 took 148 s. Same shape, no speedup, so it was
# never compilation.
#
# Asked on the GPU node itself, via srun --overlap into the running job:
#
#   CUDA backend failed to initialize: Found cuDNN version 0, but JAX was built
#   against version 8904, which is newer. The copy of cuDNN that is installed must
#   be at least as new as the version against which JAX was built.
#   jax.devices(): [CpuDevice(id=0)]
#   default backend: cpu
#
# AF2 was running entirely on CPU while holding an H200 it could not touch.
#
# ------------------------------------------------------------------- the cause
#
#   jaxlib  0.4.20+cuda12.cudnn89   built against cuDNN 8.9.4
#   nvidia-cudnn-cu12  9.27.0.42    what pip installed
#
# cuDNN 9 is not API-compatible with 8.x, and jaxlib cannot even read a version out of
# it - hence "version 0" rather than "version 9270". The yml pins
# `jax[cuda12_pip]==0.4.20`, and that extra pulls whatever nvidia-cudnn-cu12 pip
# currently offers, which in 2026 is a 9.x. Fourth instance of the same shape as numpy,
# dm-haiku and biopython: a pinned 2023 component resolved against a 2026 index.
#
# This one is worse than the others, because it does not fail. It degrades, silently,
# by a factor of ten, and every number it produces is still correct.
#
# ---------------------------------------------------------------------- the fix
#
# nvidia-cudnn-cu12 8.9.7.29, the last of the 8.9 line, with --no-deps so pip cannot
# move jax or jaxlib to satisfy it. Not a deviation from the declared environment:
# `jax[cuda12_pip]==0.4.20` is a pin, and 8.9.x is the cuDNN that pin means.
#
#SBATCH --job-name=bl15_cudnn
#SBATCH --partition=gpu
#SBATCH --gres=gpu:h200:1
#SBATCH --time=00:40:00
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
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | sed 's/^/  /'

echo
echo "PROGRESS step=1/3 before"
"$PY" - <<'PYBEFORE'
import importlib.metadata as m
for p in ("jax", "jaxlib", "nvidia-cudnn-cu12", "nvidia-cublas-cu12", "numpy"):
    try:
        print(f"  {p:22s} {m.version(p)}")
    except Exception:                                      # noqa: BLE001
        print(f"  {p:22s} absent")
import jax
print(f"  jax.devices(): {jax.devices()}")
print(f"  default backend: {jax.default_backend()}")
PYBEFORE

echo
echo "PROGRESS step=2/3 install cuDNN 8.9.7.29  t=$(( $(date +%s) - START ))s"
JAX_BEFORE=$("$PY" -c "import importlib.metadata as m;print(m.version('jax'))" 2>/dev/null)
JAXLIB_BEFORE=$("$PY" -c "import importlib.metadata as m;print(m.version('jaxlib'))" 2>/dev/null)
"$PY" -m pip install --no-deps --force-reinstall "nvidia-cudnn-cu12==8.9.7.29" 2>&1 | tail -5
RC=${PIPESTATUS[0]}
echo "  pip rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: could not install cuDNN 8.9.7.29"; exit 20; }

JAX_AFTER=$("$PY" -c "import importlib.metadata as m;print(m.version('jax'))" 2>/dev/null)
JAXLIB_AFTER=$("$PY" -c "import importlib.metadata as m;print(m.version('jaxlib'))" 2>/dev/null)
if [ "$JAX_AFTER" != "$JAX_BEFORE" ] || [ "$JAXLIB_AFTER" != "$JAXLIB_BEFORE" ]; then
  echo "FATAL: --no-deps still moved jax ($JAX_BEFORE -> $JAX_AFTER) or"
  echo "       jaxlib ($JAXLIB_BEFORE -> $JAXLIB_AFTER). Stopping; the evaluator's"
  echo "       declared versions are not something to change over a cuDNN pin."
  exit 21
fi
echo "  jax $JAX_AFTER / jaxlib $JAXLIB_AFTER unchanged"

echo
echo "PROGRESS step=3/3 verify ON THE GPU  t=$(( $(date +%s) - START ))s"
"$PY" - <<'PYCHECK'
import sys
import time

import jax
import jax.numpy as jnp

devs = jax.devices()
print(f"  jax.devices(): {devs}")
print(f"  default backend: {jax.default_backend()}")
if jax.default_backend() != "gpu":
    sys.exit("  STILL ON CPU - the cuDNN swap did not take")

# A convolution is the thing cuDNN is actually for, so exercise one rather than a
# matmul, which would succeed through cuBLAS even with cuDNN broken.
key = jax.random.PRNGKey(0)
x = jax.random.normal(key, (1, 32, 32, 8))
w = jax.random.normal(key, (3, 3, 8, 16))
conv = jax.jit(lambda a, b: jax.lax.conv_general_dilated(
    a, b, (1, 1), "SAME", dimension_numbers=("NHWC", "HWIO", "NHWC")))
out = conv(x, w).block_until_ready()
print(f"  cuDNN convolution ok, output {out.shape}")

# And a rough throughput number, so the next person can tell at a glance whether the
# evaluator is on the GPU without reading jax.devices().
t0 = time.time()
a = jax.random.normal(key, (4096, 4096))
for _ in range(10):
    a = jnp.dot(a, a.T) / 4096.0
a.block_until_ready()
dt = time.time() - t0
print(f"  10x 4096^2 matmul in {dt:.2f}s "
      f"({'GPU-like' if dt < 5 else 'SUSPICIOUSLY SLOW - check again'})")
PYCHECK
[ $? -eq 0 ] || { echo "FATAL: jax still cannot use the GPU"; exit 30; }

echo
echo "===== cuDNN pinned to 8.9.7.29 and the GPU is live, in $(( $(date +%s) - START ))s ====="
echo
echo "Everything scored before this ran was computed ON CPU. The numbers are not"
echo "wrong - same model, same weights, same recycles - but they came from different"
echo "kernels than everything scored after, and section 2.5 is about not mixing"
echo "execution environments inside one comparison. Re-score from scratch rather than"
echo "appending to those tables:"
echo "  sbatch runs/30_score_designs.sbatch TrkA boltzdesign1 both"
echo "  sbatch runs/30_score_designs.sbatch TrkA alphadesign  both"
