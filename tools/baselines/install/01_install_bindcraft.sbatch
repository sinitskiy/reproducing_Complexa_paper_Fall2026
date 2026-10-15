#!/bin/bash
# Step 1: BindCraft. Run 00_bootstrap.sbatch first.
#
# Runs the repo's own install_bindcraft.sh unmodified. That script already checks
# every package group it installs and exits non-zero on a missing one, which is
# why nothing here second-guesses it; it is the best-behaved of the three.
#
# --cuda 12.8 matches the driver measured on the gpu partition (570.86.15 reports
# CUDA 12.8; see runs/2026-10-06-smoke-h200/build_torch_env.sbatch). The flag sets
# CONDA_OVERRIDE_CUDA so conda resolves the *cuda build of jaxlib on a CPU node
# that has no GPU of its own to probe.
#
# CPU only and no --gres on purpose: this downloads several GB and builds an
# environment. Section 2.2 of EVALUATION_PROTOCOL.md excludes all of it from the
# compute budget.
#
#SBATCH --job-name=bl01_bindcraft
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"
export TMPDIR=$ROOT/tmp PIP_CACHE_DIR=$ROOT/pip
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR"

echo "PROGRESS step=1/4 host=$(hostname -f) started=$(date -Is)"
[ -x "$CONDA_ROOT/bin/conda" ] || { echo "FATAL: run 00_bootstrap.sbatch first"; exit 10; }
[ -d "$ROOT/BindCraft" ] || { echo "FATAL: $ROOT/BindCraft missing"; exit 11; }
cd "$ROOT/BindCraft" || exit 12
echo "BindCraft at $(git rev-parse HEAD)"

echo "PROGRESS step=2/4 show the installer before running it  t=$(( $(date +%s) - START ))s"
# Printing the script we are about to run is the same discipline the week-4 env
# build used: if the upstream file changed since we pinned the commit, the log
# shows it rather than the failure showing up 40 minutes later.
sed -n '1,40p' install_bindcraft.sh
echo "..."
grep -n "pyrosetta\|alphafold_params\|CONDA_OVERRIDE_CUDA" install_bindcraft.sh

echo "PROGRESS step=3/4 running the repo's own installer  t=$(( $(date +%s) - START ))s"
chmod +x install_bindcraft.sh
./install_bindcraft.sh --cuda '12.8' --pkg_manager conda 2>&1 | tail -60
RC=${PIPESTATUS[0]}
echo "install_bindcraft.sh rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: installer failed rc=$RC - stopping before any GPU spend"; exit "$RC"; }

echo "PROGRESS step=4/4 verify the environment  t=$(( $(date +%s) - START ))s"
# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/BindCraft" || exit 41
python - <<'PY'
import importlib.metadata as m
import sys
ok = True
for pkg in ("jax", "jaxlib", "numpy", "biopython", "pyrosetta", "colabdesign"):
    try:
        print(f"  {pkg:14s} {m.version(pkg)}")
    except Exception as exc:                      # noqa: BLE001
        print(f"  {pkg:14s} ABSENT ({type(exc).__name__})")
        ok = False
try:
    import pyrosetta  # noqa: F401
    print("  pyrosetta imports")
except Exception as exc:                          # noqa: BLE001
    print(f"  pyrosetta import FAILED: {exc}")
    ok = False
sys.exit(0 if ok else 1)
PY
[ $? -eq 0 ] || { echo "FATAL: environment incomplete"; exit 42; }

# BindCraft calls check_jax_gpu() at startup and exits without an Nvidia GPU, so a
# CPU node cannot prove the GPU path works. What it *can* prove is that the CUDA
# build of jaxlib was installed rather than the CPU-only one, which is the failure
# mode the --cuda flag exists to avoid.
python -c "
import jaxlib, jax
print('  jaxlib build:', jaxlib.__file__.split('site-packages/')[-1])
print('  jax backends known to this build:', jax.lib.xla_bridge.backends().keys() if hasattr(jax.lib,'xla_bridge') else 'n/a')
" 2>&1 | head -5
echo "  NOTE: GPU detection is not testable on a CPU node. 02_smoke_gpu.sbatch does that."

echo
echo "===== BindCraft installed in $(( $(date +%s) - START ))s ====="
echo "Next: sbatch 02_install_boltzdesign1.sbatch"
