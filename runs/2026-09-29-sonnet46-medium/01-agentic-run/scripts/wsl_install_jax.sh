#!/bin/bash
# Install JAX, ColabDesign, atomworks on top of the existing venv
# (from the first wsl_setup.sh run which installed base deps + torch but not JAX).
# Run as: wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_install_jax.sh
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"

DST="$HOME/complexa"
UV="$HOME/.local/bin/uv"
PY="$DST/.venv/bin/python"

if [ ! -f "$PY" ]; then
    echo "ERROR: $PY not found. Run wsl_setup.sh first."
    exit 1
fi

cd "$DST"

echo "=== 1. JAX 0.4.29 with CUDA 12 ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install jaxlib==0.4.29+cuda12.cudnn91 \
    -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -5
VIRTUAL_ENV="$DST/.venv" "$UV" pip install "jax[cuda12]==0.4.29" \
    -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -5
VIRTUAL_ENV="$DST/.venv" "$UV" pip install flax==0.9.0 --no-deps 2>&1 | tail -3

echo "=== 2. ColabDesign + alphafold-colabfold ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install colabdesign==1.1.1 alphafold-colabfold==2.3.7 2>&1 | tail -5
VIRTUAL_ENV="$DST/.venv" "$UV" pip install -e "$DST/community_models/colabdesign" 2>&1 | tail -3

echo "=== 3. pin dm-haiku==0.0.13 ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install --no-deps "dm-haiku==0.0.13" 2>&1 | tail -3

echo "=== 4. graphein, atomworks, torch_geometric ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install graphein==1.7.7 --no-deps 2>&1 | tail -3
VIRTUAL_ENV="$DST/.venv" "$UV" pip install "atomworks[ml,openbabel,dev]" 2>&1 | tail -5 || echo "Warning: atomworks partial"
VIRTUAL_ENV="$DST/.venv" "$UV" pip install torch_geometric 2>&1 | tail -3

echo "=== 5. biotite pin + rc-foundry ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install biotite==1.6.0 2>&1 | tail -3
VIRTUAL_ENV="$DST/.venv" "$UV" pip install "rc-foundry[all]" 2>&1 | tail -5 || echo "Warning: rc-foundry failed (optional)"

echo "=== 6. toolz and atomworks (direct, in case they were missed) ==="
VIRTUAL_ENV="$DST/.venv" "$UV" pip install toolz 2>&1 | tail -3

echo "=== 7. verify ==="
"$PY" - <<'PY'
import importlib, sys
print("Python:", sys.version.split()[0])
mods = ["torch", "jax", "haiku", "colabdesign", "proteinfoundation"]
all_ok = True
for m in mods:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:22s} OK  {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:22s} FAIL {type(e).__name__}: {e}")
        all_ok = False

import torch
print("torch cuda:", torch.cuda.is_available(), torch.version.cuda)

import jax
print("jax devices:", jax.devices())

if all_ok:
    print("\nALL IMPORTS OK")
else:
    print("\nSOME IMPORTS FAILED")
    sys.exit(1)
PY

echo ""
echo "STAGE-JAX-INSTALL-COMPLETE"
