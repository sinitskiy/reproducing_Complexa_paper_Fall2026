#!/bin/bash
#SBATCH --job-name=hw6_envfix2
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
# CPU-only. Fix attempt 2: atomworks 3.0.4 lacks AtomSelectionStack, which the repo's pdb_utils.py imports.
# Deviation from repo installer (leaves atomworks unpinned): atomworks[ml,openbabel,dev]==2.2.0
#   source: chosen by me; PyPI upload dates fetched this session (2.2.0 = 2025-12-19, newest release before repo v1.1.0 on 2026-05-19)
set -uo pipefail
BASE=/scratch/$USER/hw6run
export PYTHONUNBUFFERED=1 HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export UV_PYTHON_INSTALL_DIR=$BASE/uv-python UV_CACHE_DIR=$BASE/env/.uv-cache UV_HTTP_TIMEOUT=300
export PATH="$BASE/uvboot/bin:$PATH"
source "$BASE/env/.venv/bin/activate"

echo "PROGRESS 1/4 pin atomworks"
uv pip install "atomworks[ml,openbabel,dev]==2.2.0"
rc=$?; echo "atomworks pin exit code: $rc"; [ "$rc" -eq 0 ] || exit "$rc"
uv pip check; echo "uv pip check exit code: $?"
uv pip freeze > "$BASE/env/pip_freeze_fix2.txt"

echo "PROGRESS 2/4 import chain"
cd "$BASE/Proteina-Complexa"
python - <<'PY'
import importlib, traceback
mods = ["torch", "jax", "haiku", "colabdesign", "proteinfoundation",
        "proteinfoundation.rewards.alphafold2_reward", "proteinfoundation.utils.colabdesign_utils",
        "proteinfoundation.utils.pdb_utils"]
bad = 0
for m in mods:
    try:
        mod = importlib.import_module(m); print("OK  ", m, getattr(mod, "__version__", ""))
    except Exception:
        bad += 1; print("FAIL", m); traceback.print_exc()
raise SystemExit(1 if bad else 0)
PY
rc=$?; echo "import chain exit code: $rc"; [ "$rc" -eq 0 ] || exit "$rc"

echo "PROGRESS 3/4 complexa CLI"
complexa --help 2>&1 | head -40
rc=${PIPESTATUS[0]}; echo "complexa --help exit code: $rc"; [ "$rc" -eq 0 ] || exit "$rc"

echo "PROGRESS 4/4 download subcommand help"
complexa download --help 2>&1 | head -40
rc=${PIPESTATUS[0]}; echo "complexa download --help exit code: $rc"; exit "$rc"
