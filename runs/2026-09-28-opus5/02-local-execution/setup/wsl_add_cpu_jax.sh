#!/bin/bash
# Stage 6: install CPU-only JAX to satisfy an unconditional import.
#
# proteinfoundation/search/__init__.py line 12 imports SequenceHallucination,
# which does `import jax` at module load. That happens regardless of
# search.algorithm or refinement.algorithm, so a JAX-free install cannot even
# reach the generation code.
#
# CPU JAX is enough: with reward_model=null and refinement.algorithm=null,
# nothing ever calls into jax. This deliberately does NOT install jax[cuda12],
# which is the heavy AF2 path we don't need for generation.
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== install CPU-only jax ==="
VIRTUAL_ENV="$DST/.venv" uv pip install --index-strategy unsafe-best-match jax jaxlib 2>&1 | tail -8
echo "JAX_INSTALL_EXIT=${PIPESTATUS[0]}"

echo "=== verify: jax present, CPU only ==="
./.venv/bin/python - <<'PY'
import jax
print("jax version :", jax.__version__)
print("jax devices :", jax.devices())
import torch
print("torch       :", torch.__version__, "| cuda:", torch.cuda.is_available())
PY

echo "STAGE-6-COMPLETE"
