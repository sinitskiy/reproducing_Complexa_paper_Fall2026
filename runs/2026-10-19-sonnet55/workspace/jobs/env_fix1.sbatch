#!/bin/bash
#SBATCH --job-name=hw6_envfix1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
# CPU-only. Fix attempt 1: dm-haiku 0.0.17 needs a newer jax than the repo's pinned jax 0.4.29.
# Deviation from repo installer (which leaves haiku unpinned): pin dm-haiku==0.0.12  # source: chosen by me, no external source
set -uo pipefail
BASE=/scratch/$USER/hw6run
export PYTHONUNBUFFERED=1 HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export UV_PYTHON_INSTALL_DIR=$BASE/uv-python UV_CACHE_DIR=$BASE/env/.uv-cache UV_HTTP_TIMEOUT=300
export PATH="$BASE/uvboot/bin:$PATH"
source "$BASE/env/.venv/bin/activate"

echo "PROGRESS 1/3 pin dm-haiku"
uv pip install "dm-haiku==0.0.12"
rc=$?; echo "haiku pin exit code: $rc"; [ "$rc" -eq 0 ] || exit "$rc"
uv pip freeze > "$BASE/env/pip_freeze_fix1.txt"

echo "PROGRESS 2/3 import chain"
cd "$BASE/Proteina-Complexa"
python - <<'PY'
import importlib, traceback
mods = ["torch", "jax", "haiku", "colabdesign", "proteinfoundation",
        "proteinfoundation.rewards.alphafold2_reward", "proteinfoundation.utils.colabdesign_utils"]
bad = 0
for m in mods:
    try:
        mod = importlib.import_module(m); print("OK  ", m, getattr(mod, "__version__", ""))
    except Exception:
        bad += 1; print("FAIL", m); traceback.print_exc()
raise SystemExit(1 if bad else 0)
PY
rc=$?; echo "import chain exit code: $rc"; [ "$rc" -eq 0 ] || exit "$rc"

echo "PROGRESS 3/3 complexa CLI"
complexa --help | head -30
rc=${PIPESTATUS[0]}; echo "complexa --help exit code: $rc"; exit "$rc"
