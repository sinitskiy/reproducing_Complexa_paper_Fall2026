#!/bin/bash
#SBATCH --job-name=hw6_envbuild
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
# CPU-only job: partition/time/account/gres are supplied by connector.py submit.
# Builds the repo's own UV environment (env/build_uv_env.sh) under /scratch. Costs 0 GPU-hours.
# Scaffolding note: this follows the gpu-env-build skill (read repo-declared installer, caches off /home).
set -euo pipefail

BASE=/scratch/$USER/hw6run
export PYTHONUNBUFFERED=1
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
export UV_PYTHON_INSTALL_DIR=$BASE/uv-python     # keep interpreter downloads off /home
export UV_HTTP_TIMEOUT=300                        # source: chosen by me, no external source
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" "$UV_PYTHON_INSTALL_DIR"

echo "PROGRESS 0/4 bootstrap uv from PyPI (avoids the installer's curl|sh step)"
rm -rf "$BASE/uvboot"
python3 -m venv "$BASE/uvboot"
"$BASE/uvboot/bin/pip" install --quiet uv
export PATH="$BASE/uvboot/bin:$PATH"
uv --version

echo "PROGRESS 1/4 run repo installer env/build_uv_env.sh"
cd "$BASE/Proteina-Complexa"
bash env/build_uv_env.sh --root "$BASE/env"
rc=$?
echo "installer exit code: $rc"
[ "$rc" -eq 0 ] || { echo "FATAL installer failed"; exit "$rc"; }

echo "PROGRESS 2/4 freeze resolved environment"
source "$BASE/env/.venv/bin/activate"
uv pip freeze > "$BASE/env/pip_freeze.txt"
wc -l "$BASE/env/pip_freeze.txt"

echo "PROGRESS 3/4 import check (CPU only; no CUDA expected on this node)"
python - <<'PY'
import importlib, sys
for m in ["torch", "proteinfoundation", "jax", "colabdesign"]:
    mod = importlib.import_module(m)
    print(m, getattr(mod, "__version__", "n/a"))
import torch
print("torch.cuda.is_available() =", torch.cuda.is_available(), "(False expected on CPU node)")
PY
rc=$?
echo "import check exit code: $rc"
[ "$rc" -eq 0 ] || exit "$rc"
echo "PROGRESS 4/4 done"
