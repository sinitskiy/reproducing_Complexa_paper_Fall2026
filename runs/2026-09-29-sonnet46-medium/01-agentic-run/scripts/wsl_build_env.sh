#!/bin/bash
# Rebuild Complexa venv from scratch (non-root user, HOME forced to /home/ritwi).
# Run as: wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_build_env.sh
set -euo pipefail

export HOME=/home/ritwi
export PATH=/home/ritwi/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

DST=/home/ritwi/complexa

echo "=== HOME=$HOME, user=$(whoami) ==="
echo "=== uv: $(uv --version 2>&1 || echo MISSING) ==="

echo "=== 1. remove partial venv ==="
rm -rf "$DST/.venv"
echo "removed"

echo "=== 2. repo build script ==="
cd "$DST"
bash env/build_uv_env.sh 2>&1
echo "BUILD_EXIT=$?"

echo "=== 3. pin dm-haiku==0.0.13 ==="
VIRTUAL_ENV="$DST/.venv" uv pip install --no-deps "dm-haiku==0.0.13" 2>&1 | tail -3

echo "=== 4. verify imports ==="
"$DST/.venv/bin/python" - <<'PY'
import importlib, sys
mods = ['torch','jax','haiku','colabdesign','proteinfoundation','biotite']
ok = True
for m in mods:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:22s} OK  {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:22s} FAIL {type(e).__name__}: {e}")
        ok = False
import torch, jax
print("torch cuda   :", torch.cuda.is_available(), getattr(torch.version,'cuda','?'))
print("jax devices  :", jax.devices())
sys.exit(0 if ok else 1)
PY

echo ""
echo "STAGE-BUILD-COMPLETE"
