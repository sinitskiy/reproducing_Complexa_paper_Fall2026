#!/bin/bash
# Stage 3 (v2): strip CRLF line endings introduced by the Windows clone,
# then initialise config and fetch ONLY the Complexa protein weights.
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== 0. strip CRLF from shell scripts (Windows clone artifact) ==="
find "$DST" -type f \( -name '*.sh' -o -name '.env*' -o -name 'Makefile' \) \
    -not -path '*/.venv/*' -print0 | xargs -0 sed -i 's/\r$//'
echo "fixed: $(find "$DST" -name '*.sh' -not -path '*/.venv/*' | wc -l) shell scripts"

echo "=== 1. complexa init uv ==="
./.venv/bin/complexa init uv 2>&1 | tail -20

echo "=== 2. download status BEFORE ==="
./.venv/bin/complexa download --status 2>&1 | tail -30

echo "=== 3. download complexa protein weights ==="
./.venv/bin/complexa download --complexa 2>&1 | tail -30
echo "DOWNLOAD_EXIT=$?"

echo "=== 4. ckpts on disk ==="
find "$DST" -name '*.ckpt' -o -name '*.pt' 2>/dev/null | head -10
ls -lh "$DST/ckpts" 2>/dev/null || echo "(no ckpts dir)"

echo "STAGE-3-COMPLETE"
