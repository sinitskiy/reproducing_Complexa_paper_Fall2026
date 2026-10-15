#!/bin/bash
# Step 2: BoltzDesign1. Run 00_bootstrap.sbatch first.
#
# Three things about this one that the week-3 notes do not cover:
#
# 1. setup.sh opens with `set -e`, so the first failure aborts silently from the
#    caller's point of view. The log's last line is the only clue about where it
#    stopped, which is why every stage below prints a marker.
# 2. It hardcodes Path('~/.boltz') for the weights. 00_bootstrap.sbatch already
#    symlinked that onto /scratch; this script refuses to run if that is missing,
#    because the failure otherwise appears as a home quota error several GB in.
# 3. boltzdesign/DAlphaBall.gcc is a precompiled binary. A binary built against a
#    different glibc will not run here, and that surfaces only when Rosetta scoring
#    is invoked. We disable Rosetta (--run_rosetta False), so it should never be
#    called, but step 4 probes it anyway: a surprise is cheaper now than mid-run.
#
#SBATCH --job-name=bl02_boltzdesign1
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
[ -d "$ROOT/BoltzDesign1" ] || { echo "FATAL: $ROOT/BoltzDesign1 missing"; exit 11; }
[ -L "$HOME/.boltz" ] || {
  echo "FATAL: ~/.boltz is not a symlink onto scratch."
  echo "       setup.sh will download several GB into your home directory."
  echo "       Fix: ln -s $ROOT/boltz_cache ~/.boltz   (00_bootstrap does this)"
  exit 12
}
echo "  ~/.boltz -> $(readlink -f "$HOME/.boltz")"
df -h "$(readlink -f "$HOME/.boltz")" | tail -1

cd "$ROOT/BoltzDesign1" || exit 13
echo "BoltzDesign1 at $(git rev-parse HEAD)"

echo "PROGRESS step=2/4 show setup.sh before running it  t=$(( $(date +%s) - START ))s"
grep -nE "conda create|pip install|pyrosetta|download|get_model_params|DAlphaBall|ipykernel" setup.sh

echo "PROGRESS step=3/4 running the repo's own setup.sh  t=$(( $(date +%s) - START ))s"
chmod +x setup.sh
./setup.sh 2>&1 | tail -70
RC=${PIPESTATUS[0]}
echo "setup.sh rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: setup.sh failed rc=$RC (it uses set -e, so look at the last marker above)"; exit "$RC"; }

echo "PROGRESS step=4/4 verify  t=$(( $(date +%s) - START ))s"
# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/boltz_design" || exit 41
python - <<'PY'
import importlib.metadata as m
import sys
ok = True
for pkg in ("boltz", "torch", "numpy", "prody", "pyrosetta"):
    try:
        print(f"  {pkg:12s} {m.version(pkg)}")
    except Exception as exc:                      # noqa: BLE001
        print(f"  {pkg:12s} ABSENT ({type(exc).__name__})")
        ok = False
try:
    import torch
    print(f"  torch CUDA build: {torch.version.cuda}")
except Exception as exc:                          # noqa: BLE001
    print(f"  torch import FAILED: {exc}")
    ok = False
sys.exit(0 if ok else 1)
PY
[ $? -eq 0 ] || { echo "FATAL: environment incomplete"; exit 42; }

echo "  Boltz weight cache:"
du -sh "$(readlink -f "$HOME/.boltz")" 2>/dev/null || echo "    (empty - check setup.sh's download stage)"
ls "$ROOT/BoltzDesign1/LigandMPNN/model_params" 2>/dev/null | head -5

echo "  DAlphaBall.gcc probe (expected unused, but check it is not a glibc mismatch):"
if [ -x boltzdesign/DAlphaBall.gcc ]; then
  ./boltzdesign/DAlphaBall.gcc --help >/dev/null 2>&1
  echo "    exit=$?  (nonzero is fine if it is a usage error; 126/127 means it cannot execute here)"
  ldd boltzdesign/DAlphaBall.gcc 2>&1 | grep -i "not found" && \
    echo "    WARNING: missing shared libraries. Rosetta scoring is disabled, so this should not matter." || \
    echo "    no missing shared libraries"
else
  echo "    not executable - setup.sh's chmod stage did not run"
fi

echo
echo "===== BoltzDesign1 installed in $(( $(date +%s) - START ))s ====="
echo "Next: sbatch 03_install_alphadesign.sbatch   (the hard one)"
