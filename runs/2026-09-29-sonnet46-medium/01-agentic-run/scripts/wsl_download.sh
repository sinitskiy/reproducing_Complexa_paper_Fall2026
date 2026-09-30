#!/bin/bash
# Stage 2: initialise Complexa config and download the Protein-Target checkpoint.
# Run after wsl_setup.sh completes.
# Run as: wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_download.sh
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== 1. complexa init uv ==="
./.venv/bin/complexa init uv 2>&1 | tail -20

echo "=== 2. set DATA_PATH if not set by env.sh ==="
source ./env.sh 2>/dev/null || true
echo "DATA_PATH=${DATA_PATH:-UNSET}"
if [ "${DATA_PATH:-UNSET}" = "UNSET" ] || [[ "$DATA_PATH" == *"path/to"* ]]; then
    export DATA_PATH="$DST/assets"
    sed -i "s|DATA_PATH=.*|DATA_PATH=$DST/assets|" env.sh 2>/dev/null || true
fi
echo "DATA_PATH=$DATA_PATH"

echo "=== 3. download status ==="
./.venv/bin/complexa download --status 2>&1 | tail -30

echo "=== 4. download complexa protein-target weights ==="
# nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1 is the variant specified in AGENTS.md
./.venv/bin/complexa download --complexa 2>&1 | tail -30
echo "DOWNLOAD_EXIT=$?"

echo "=== 5. checkpoints on disk ==="
find "$DST" \( -name '*.ckpt' -o -name '*.pt' \) 2>/dev/null | head -10
ls -lh "$DST/ckpts/" 2>/dev/null || echo "(no ckpts dir yet)"

echo ""
echo "STAGE-DOWNLOAD-COMPLETE"
