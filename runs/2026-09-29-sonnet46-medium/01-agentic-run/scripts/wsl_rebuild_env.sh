#!/bin/bash
# Rebuild the Complexa environment from scratch using the repo's own build script.
# Deletes the existing .venv, runs env/build_uv_env.sh in one pass (so the resolver
# pins jax==0.4.29 before rc-foundry can upgrade it), then pins dm-haiku==0.0.13.
#
# Run as: wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_rebuild_env.sh
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"

DST="$HOME/complexa"
cd "$DST"

echo "=== 1. remove existing venv ==="
rm -rf .venv
echo "removed"

echo "=== 2. run repo's build script (full install, one resolver pass) ==="
bash env/build_uv_env.sh 2>&1

echo "=== 3. pin dm-haiku==0.0.13 ==="
# Newest haiku needs jax.core.take_current_trace (not in 0.4.29).
# --no-deps prevents it from pulling jax forward.
VIRTUAL_ENV="$DST/.venv" uv pip install --no-deps "dm-haiku==0.0.13" 2>&1 | tail -3

echo "=== 4. verify ==="
./.venv/bin/python -c "
import importlib, sys
mods = ['torch','jax','haiku','colabdesign','proteinfoundation','biotite']
ok = True
for m in mods:
    try:
        mod = importlib.import_module(m)
        print(f'  {m:22s} OK  ' + getattr(mod,'__version__',''))
    except Exception as e:
        print(f'  {m:22s} FAIL ' + str(e))
        ok = False
import torch, jax
print('torch cuda:', torch.cuda.is_available(), torch.version.cuda)
print('jax version:', jax.__version__)
sys.exit(0 if ok else 1)
"

echo ""
echo "STAGE-REBUILD-COMPLETE"
