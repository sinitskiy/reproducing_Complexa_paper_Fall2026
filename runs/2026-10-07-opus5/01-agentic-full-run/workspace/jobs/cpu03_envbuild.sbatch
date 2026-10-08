#!/bin/bash
#SBATCH --job-name=cpu03_envbuild
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
# CPU-only: env build + weight staging outside any GPU allocation (brief Compute; S6; skill step 5).
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
export UV_CACHE_DIR=/scratch/$USER/uv
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" "$UV_CACHE_DIR"
cd "$R" || { echo "FATAL no repo"; exit 10; }
echo "PROGRESS 0/4 start $(date -u +%FT%TZ) host=$(hostname)"
echo "commit=$(git rev-parse HEAD)"

echo "PROGRESS 1/4 ensure uv present"
if ! command -v uv >/dev/null 2>&1; then
  export CARGO_HOME=/scratch/$USER/cargo UV_INSTALL_DIR=/scratch/$USER/bin
  mkdir -p "$UV_INSTALL_DIR"
  curl -LsSf https://astral.sh/uv/install.sh 2>/dev/null | sh 2>&1 | tail -5
  export PATH="$UV_INSTALL_DIR:$PATH"
fi
command -v uv && uv --version; echo "uv rc=$?"

echo "PROGRESS 2/4 show the repo's declared installer before running it"
sed -n '1,200p' env/build_uv_env.sh

echo "PROGRESS 3/4 run the repo's own installer"
chmod +x env/build_uv_env.sh
export PATH="/scratch/$USER/bin:$PATH"
bash env/build_uv_env.sh 2>&1 | tail -80
BUILD_RC=${PIPESTATUS[0]}
echo "build_uv_env.sh rc=$BUILD_RC"
if [ "$BUILD_RC" -ne 0 ]; then
  echo "FATAL env build failed rc=$BUILD_RC - stopping before any GPU spend (S13: no unconditional exit 0)"
  exit "$BUILD_RC"
fi

echo "PROGRESS 4/4 env inventory"
ls -la .venv/bin/ 2>/dev/null | head -20
.venv/bin/python -V; echo "python rc=$?"
.venv/bin/python -c "import torch; print('torch', torch.__version__, 'cuda_build', torch.version.cuda)" 2>&1 | tail -5
.venv/bin/pip freeze > /scratch/$USER/complexa_2026-10-07/logs/pip_freeze.txt 2>&1
wc -l /scratch/$USER/complexa_2026-10-07/logs/pip_freeze.txt
echo "DONE $(date -u +%FT%TZ)"
