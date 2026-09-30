#!/bin/bash
# Stage 1: build the full Complexa environment inside WSL2 Ubuntu.
# Run from PowerShell as:
#   wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_setup.sh 2>&1 | tee /tmp/setup.log
#
# Strategy: use the repo's own env/build_uv_env.sh (handles JAX CUDA URLs correctly),
# then apply the dm-haiku pin that the previous run found necessary (0.0.13 vs latest).
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"

REPO_URL="https://github.com/NVIDIA-BioNeMo/Proteina-Complexa.git"
DST="$HOME/complexa"

echo "=== 0. system packages ==="
apt-get update -qq && apt-get install -y -qq git curl build-essential 2>&1 | tail -3

echo "=== 1. install uv ==="
if ! command -v uv &>/dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi
uv --version

echo "=== 2. clone Proteina-Complexa ==="
if [ ! -d "$DST/.git" ]; then
    git clone "$REPO_URL" "$DST" 2>&1 | tail -5
else
    echo "already present; git pull"
    git -C "$DST" pull --ff-only 2>&1 | tail -3
fi
echo "CLONE_COMMIT=$(git -C "$DST" rev-parse HEAD)"
git -C "$DST" log --oneline -1

echo "=== 3. fix CRLF (clone may have been done on Windows earlier) ==="
find "$DST" -type f \( -name '*.sh' -o -name 'Makefile' \) -not -path '*/.venv/*' \
    -print0 | xargs -0 sed -i 's/\r$//'

echo "=== 4. run repo's own full build script ==="
cd "$DST"
bash env/build_uv_env.sh 2>&1

echo "=== 5. pin dm-haiku==0.0.13 (latest haiku breaks jax 0.4.29 compat) ==="
# Repo does not pin haiku; newest haiku needs jax.core.take_current_trace which
# is not present in jax 0.4.29. --no-deps prevents it pulling jax forward.
VIRTUAL_ENV="$DST/.venv" uv pip install --no-deps "dm-haiku==0.0.13" 2>&1 | tail -3

echo "=== 6. verify all critical imports ==="
./.venv/bin/python - <<'PY'
import importlib, torch, jax
mods = ["torch","jax","haiku","colabdesign","proteinfoundation"]
for m in mods:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:22s} OK  {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:22s} FAIL {type(e).__name__}: {e}")
print("torch cuda   :", torch.cuda.is_available())
print("jax devices  :", jax.devices())
PY

echo ""
echo "STAGE-SETUP-COMPLETE"
echo "Next: run wsl_download.sh to fetch checkpoints (~6.7 GB)"
