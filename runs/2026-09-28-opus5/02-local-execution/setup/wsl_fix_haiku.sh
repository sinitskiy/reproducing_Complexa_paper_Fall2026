#!/bin/bash
# Stage 8: pin dm-haiku to a version compatible with jax 0.4.29.
#
# env/build_uv_env.sh pins jax==0.4.29 but does not pin dm-haiku, so the resolver
# takes the latest haiku, which expects jax.core.take_current_trace (added in a
# much later jax). Result: `import haiku` and `import colabdesign` both fail with
#   AttributeError: module 'jax.core' has no attribute 'take_current_trace'
#
# --no-deps so haiku cannot drag jax forward again.
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== currently installed ==="
./.venv/bin/python -c "import jax; print('jax', jax.__version__)"
VIRTUAL_ENV="$DST/.venv" uv pip show dm-haiku 2>/dev/null | head -3

for V in 0.0.13 0.0.12 0.0.11; do
    echo "=== trying dm-haiku==$V ==="
    VIRTUAL_ENV="$DST/.venv" uv pip install --no-deps "dm-haiku==$V" 2>&1 | tail -3
    if ./.venv/bin/python -c "import haiku, colabdesign" 2>/dev/null; then
        echo "SUCCESS with dm-haiku==$V"
        break
    else
        echo "  still failing with $V:"
        ./.venv/bin/python -c "import haiku" 2>&1 | tail -2
    fi
done

echo "=== final verify ==="
./.venv/bin/python - <<'PY'
import importlib
for m in ["torch", "jax", "haiku", "colabdesign", "proteinfoundation"]:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:18s} OK   {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:18s} FAIL {type(e).__name__}: {e}")
import torch, jax
print("torch cuda :", torch.cuda.is_available())
print("jax devices:", jax.devices())
PY

echo "STAGE-8-COMPLETE"
