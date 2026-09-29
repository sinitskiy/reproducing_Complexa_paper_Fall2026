#!/bin/bash
# Stage 7: FULL environment build (no --minimal).
#
# Why the escalation: generation cannot be run on a minimal install. The chain is
#   proteinfoundation/search/__init__.py
#     -> sequence_hallucination.py
#       -> import jax, dm-haiku, colabdesign (AF2 stack)
# and that import is unconditional, i.e. it happens regardless of
# search.algorithm / refinement.algorithm / reward_model. Installing CPU jax only
# moved the failure from `jax` to `haiku`; chasing modules one at a time is futile.
#
# The full build installs jax[cuda12]==0.4.29, colabdesign and alphafold-colabfold,
# which is the environment the repository actually expects. It also enables the
# AF2 scoring stage later.
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== full build (jax[cuda12] + colabdesign + alphafold-colabfold) ==="
bash env/build_uv_env.sh --clean --python 3.12 --root "$DST" 2>&1 | tail -30
echo "BUILDER_EXIT=${PIPESTATUS[0]}"

echo "=== verify imports ==="
./.venv/bin/python - <<'PY'
import importlib
for m in ["torch", "jax", "haiku", "colabdesign", "atomworks", "toolz", "proteinfoundation"]:
    try:
        mod = importlib.import_module(m)
        print(f"  {m:18s} OK   {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"  {m:18s} FAIL {type(e).__name__}: {e}")
import torch, jax
print("torch cuda :", torch.cuda.is_available())
print("jax devices:", jax.devices())
PY

echo "STAGE-7-COMPLETE"
