#!/bin/bash
# Reinstall torch from the cu128 wheel index inside the boltz_design environment.
#
# BoltzDesign1 reached the GPU on 2026-10-14 and died at model load with:
#
#   RuntimeError: The NVIDIA driver on your system is too old (found version 12080).
#
# pip had resolved torch 2.14.1, which is built against CUDA 13.0, while this cluster's
# driver reports CUDA 12.8 (12080). Week 4 hit exactly this and recorded the fix in
# runs/2026-10-06-smoke-h200/build_torch_env.sbatch:
#
#   "Driver 570.86.15 reports CUDA 12.8, so take the cu128 wheels rather than the
#    default index, which ships a CPU-only build on Linux for some versions."
#
# So this is a known cluster property, not a new discovery - it just was not in the
# baseline install recipe because BoltzDesign1's setup.sh picks its own torch.
#
#SBATCH --job-name=bl06_torch
#SBATCH --partition=short
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
export PATH="$ROOT/miniconda3/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR"

# shellcheck disable=SC1091
source "$ROOT/miniconda3/bin/activate" "$ROOT/miniconda3/envs/boltz_design" || exit 10

echo "PROGRESS before host=$(hostname -f)"
python - <<'PY'
import torch
print(f"  torch {torch.__version__}  cuda build {torch.version.cuda}")
PY

echo "PROGRESS installing cu128 build"
pip install --force-reinstall torch \
    --index-url https://download.pytorch.org/whl/cu128 2>&1 | tail -8
RC=${PIPESTATUS[0]}
echo "pip rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: torch reinstall failed"; exit 20; }

echo "PROGRESS verify"
python - <<'PY'
import sys
import torch
print(f"  torch {torch.__version__}  cuda build {torch.version.cuda}")
if not (torch.version.cuda or "").startswith("12"):
    sys.exit("FATAL: still not a CUDA 12 build")
print("  OK - CUDA 12 build in place.")
print("  GPU visibility itself is only testable on a GPU node; the next design run is the test.")
PY
[ $? -eq 0 ] || exit 21

echo
echo "===== torch pinned to the cu128 build ====="
echo "Next: resubmit the BoltzDesign1 runs."
