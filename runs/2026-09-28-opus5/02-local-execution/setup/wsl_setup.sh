#!/bin/bash
# Stage 2: build the Complexa environment inside WSL2 Ubuntu.
# Run as: wsl -d Ubuntu --user root -- bash /mnt/c/Users/subha/Desktop/Workspace/binder-search-study/wsl_setup.sh
set -euo pipefail

SRC="/mnt/c/Users/subha/Desktop/Workspace/binder-search-study/repos/Proteina-Complexa"
DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"

echo "=== 1. copy repo to linux filesystem (excluding .git) ==="
mkdir -p "$DST"
if [ ! -f "$DST/pyproject.toml" ]; then
    tar -C "$SRC" --exclude=.git -cf - . | tar -C "$DST" -xf -
fi
du -sh "$DST"

echo "=== 2. python 3.12 ==="
uv python install 3.12
cd "$DST"
uv venv --python 3.12 .venv
./.venv/bin/python --version

echo "=== 3. install pytorch (cu124) ==="
VIRTUAL_ENV="$DST/.venv" uv pip install torch --torch-backend=cu124 2>&1 | tail -3

echo "=== 4. install proteinfoundation with pins UNMODIFIED ==="
# No --override here on purpose: the point is to test whether Linux needs any.
VIRTUAL_ENV="$DST/.venv" uv pip install -e . --index-strategy unsafe-best-match 2>&1 | tail -6
echo "UV_INSTALL_EXIT=${PIPESTATUS[0]}"

echo "=== 5. verify ==="
./.venv/bin/python - <<'PY'
import torch
print("torch      :", torch.__version__)
print("cuda avail :", torch.cuda.is_available())
if torch.cuda.is_available():
    p = torch.cuda.get_device_properties(0)
    print("device     :", torch.cuda.get_device_name(0))
    print("VRAM total : %.2f GB" % (p.total_memory / 1024**3))
import proteinfoundation
print("proteinfoundation: OK")
PY

echo "STAGE-2-COMPLETE"
