#!/bin/bash
# Build a PyTorch venv on /scratch, on a CPU node.
# The login node kills this (SIGKILL on `python -m venv`), and holding a GPU
# during a download is waste, so this runs CPU-only and deliberately requests
# no gres.
#SBATCH --job-name=build-torch
#SBATCH --partition=short
#SBATCH --time=00:40:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -euo pipefail
START=$(date +%s)
echo "PROGRESS step=1/5 node=$(hostname -f) started=$(date -Is)"

VENV=/scratch/$USER/venvs/torch
export PIP_CACHE_DIR=/scratch/$USER/pip
export TMPDIR=/scratch/$USER/tmp
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR" "$(dirname "$VENV")"

module load miniconda3/25.9.1
echo "python: $(python3 --version)  from $(command -v python3)"

echo "PROGRESS step=2/5 creating venv t=$(( $(date +%s) - START ))s"
rm -rf "$VENV"
python3 -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --upgrade pip >/dev/null

echo "PROGRESS step=3/5 installing torch cu128 t=$(( $(date +%s) - START ))s"
# Driver 570.86.15 reports CUDA 12.8, so take the cu128 wheels rather than the
# default index, which ships a CPU-only build on Linux for some versions.
python -m pip install torch --index-url https://download.pytorch.org/whl/cu128 2>&1 | tail -3

echo "PROGRESS step=4/5 verifying import t=$(( $(date +%s) - START ))s"
python - <<'PY'
import torch
print("torch", torch.__version__, "| wheel built for CUDA", torch.version.cuda)
print("cuda_available on this CPU node:", torch.cuda.is_available(), "(expected False here)")
PY

echo "PROGRESS step=5/5 sizing t=$(( $(date +%s) - START ))s"
du -sh "$VENV"
df -h /scratch | tail -1
echo "VENV_PATH=$VENV"
echo "elapsed=$(( $(date +%s) - START ))s"
echo "===== BUILD COMPLETE ====="
