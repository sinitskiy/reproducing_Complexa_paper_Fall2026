#!/bin/bash
# Stage 5: build the environment using the REPO'S OWN installer.
#
# Rationale: `uv pip install -e .` is not sufficient. pyproject.toml omits
# `atomworks` and `toolz`, which src/proteinfoundation/patches/atomworks_patches.py
# imports at module load. env/build_uv_env.sh installs those plus torch-geometric,
# graphein and biotite==1.6.0.
#
# --minimal skips JAX, ColabFold and tmol, which is exactly the generation-only
# configuration we want (and avoids the Linux JAX/AF2 stack we don't need yet).
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== fix DATA_PATH placeholder in .env ==="
sed -i "s|^DATA_PATH=.*|DATA_PATH=$DST/assets|" .env
grep -n '^DATA_PATH=' .env

echo "=== run repo installer (minimal: no JAX/ColabFold/tmol) ==="
bash env/build_uv_env.sh --clean --minimal --python 3.12 --root "$DST" 2>&1 | tail -40
echo "BUILDER_EXIT=${PIPESTATUS[0]}"

echo "=== verify key imports ==="
./.venv/bin/python - <<'PY'
import importlib
for m in ["torch", "toolz", "atomworks", "proteinfoundation", "biotite"]:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:20s} OK  {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:20s} FAIL {type(e).__name__}: {e}")
import torch
print("cuda avail:", torch.cuda.is_available())
PY

echo "STAGE-5-COMPLETE"
