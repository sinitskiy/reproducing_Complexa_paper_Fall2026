#!/bin/bash
#SBATCH --job-name=cpu09_rebuild
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
# Clean rebuild from the repo's own installer, then at most three targeted fixes, each applied
# only if its own probe fails. Rationale: cpu07/cpu08 perturbed the dependency graph by
# reinstalling atomworks after the build, which clobbers the step-7 jax pin and upgrades dm-haiku.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
mkdir -p "$L"
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export UV_CACHE_DIR=/scratch/$USER/uv
export PATH="/scratch/$USER/bin:$PATH"
cd "$R" || { echo "FATAL no repo"; exit 10; }
echo "PROGRESS 0/6 start $(date -u +%FT%TZ) host=$(hostname)"

echo "PROGRESS 1/6 restore repo source to pristine, then rebuild venv from scratch"
rm -f src/proteinfoundation/utils/pdb_utils.py.orig
git checkout -- src/ 2>&1 | head -3
git status --porcelain | head -5
echo "repo clean (empty above = pristine)"
rm -rf .venv
bash env/build_uv_env.sh 2>&1 | tail -25
BRC=${PIPESTATUS[0]}; echo "build_uv_env.sh rc=$BRC"
[ "$BRC" -ne 0 ] && { echo "FATAL clean build failed"; exit "$BRC"; }
export PATH="$R/.venv/bin:$PATH"

echo "PROGRESS 2/6 versions as the repo's own installer resolves them"
python - <<'PY'
import importlib.metadata as m
for p in ("atomworks","jax","jaxlib","dm-haiku","flax","torch","torchaudio","colabdesign","transformers","numpy"):
    try: print(f"{p:14s}", m.version(p))
    except Exception: print(f"{p:14s} ABSENT")
PY

echo "PROGRESS 3/6 PROBE A: does atomworks still export AtomSelectionStack from .selection?"
if python -c "from atomworks.io.utils.selection import AtomSelectionStack" 2>/dev/null; then
  echo "PROBE A: pass, no source patch needed"; PATCHED=no
else
  echo "PROBE A: fail -> applying the one-line import patch (atomworks 3.0.0 moved it to .query)"
  sed -i 's|^from atomworks\.io\.utils\.selection import AtomSelectionStack$|from atomworks.io.utils.query import AtomSelectionStack  # atomworks>=3.0.0 moved this symbol from .selection; patched 2026-10-07|' \
    src/proteinfoundation/utils/pdb_utils.py
  git diff --stat src/proteinfoundation/utils/pdb_utils.py
  python -c "from proteinfoundation.utils.pdb_utils import get_chain_ids_from_pdb; print('pdb_utils imports after patch')" 2>&1 | tail -3
  PATCHED=yes
fi

echo "PROGRESS 4/6 PROBE B: does haiku import against the pinned jax 0.4.29?"
if python -c "import haiku" 2>/dev/null; then
  echo "PROBE B: pass, dm-haiku compatible as built"
else
  echo "PROBE B: fail (jax.core.take_current_trace needs jax>=0.4.34) -> pin dm-haiku down"
  for V in 0.0.13 0.0.12; do
    uv pip install "dm-haiku==$V" --no-deps 2>&1 | tail -3
    if python -c "import haiku" 2>/dev/null; then echo "dm-haiku==$V WORKS"; break; else echo "dm-haiku==$V still fails"; fi
  done
fi

echo "PROGRESS 5/6 PROBE C: torchaudio ABI (blocks transformers -> ESM2 path)"
if python -c "import torchaudio" 2>/dev/null; then
  echo "PROBE C: pass"
else
  echo "PROBE C: fail -> reinstall torchaudio from the cu126 index to match torch 2.7.0+cu126"
  uv pip install "torchaudio==2.7.0+cu126" --index-url https://download.pytorch.org/whl/cu126 2>&1 | tail -4
  python -c "import torchaudio; print('torchaudio', torchaudio.__version__)" 2>&1 | tail -2
fi

echo "PROGRESS 6/6 FULL IMPORT CHAIN (the thing the GPU job will do)"
python - <<'PY'
import sys
try:
    from proteinfoundation.utils.pdb_utils import get_chain_ids_from_pdb
    from proteinfoundation.search.search_factory import instantiate_search, instantiate_refinement
    from proteinfoundation.search import (BeamSearch, BestOfNSearch, FKSteering, MCTSSearch,
                                          SequenceHallucination, SinglePassGeneration)
    from proteinfoundation.rewards.alphafold2_reward import AF2RewardModel
    from proteinfoundation.rewards.base_reward import CompositeRewardModel
    from colabdesign import mk_afdesign_model
    import torch, jax
    print("torch", torch.__version__, "| jax", jax.__version__, "| jax devices", jax.devices())
    print("IMPORT_CHAIN_OK")
except Exception:
    import traceback; traceback.print_exc(); print("IMPORT_CHAIN_FAIL"); sys.exit(1)
PY
CRC=$?; echo "import chain rc=$CRC"
echo "PATCHED_SOURCE=${PATCHED:-unknown}"
uv pip freeze > "$L/uv_pip_freeze.txt" 2>&1; wc -l "$L/uv_pip_freeze.txt"
git diff > "$L/repo_source_patch.diff" 2>&1; wc -l "$L/repo_source_patch.diff"
[ "$CRC" -ne 0 ] && { echo "FATAL import chain broken after rebuild"; exit 22; }
echo "DONE $(date -u +%FT%TZ)"
