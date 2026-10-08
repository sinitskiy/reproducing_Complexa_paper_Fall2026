#!/bin/bash
#SBATCH --job-name=cpu08_repair
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
# Repair: cpu07 reinstalled atomworks AFTER the build, which broke build_uv_env.sh's step-7 JAX pin
# (the script installs atomworks at step 6 and pins jax 0.4.29 at step 7, in that order).
# Re-apply the step-7 pin after atomworks. Source lines copied from env/build_uv_env.sh.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export UV_CACHE_DIR=/scratch/$USER/uv
export VIRTUAL_ENV="$R/.venv"
cd "$R" || { echo "FATAL no repo"; exit 10; }

echo "===== 0. restore repo source that cpu07 patched (I am choosing the pin, not the patch) ====="
if [ -f src/proteinfoundation/utils/pdb_utils.py.orig ]; then
  mv src/proteinfoundation/utils/pdb_utils.py.orig src/proteinfoundation/utils/pdb_utils.py
  echo "restored pdb_utils.py from .orig"
fi
git status --porcelain src/ | head
git diff --stat | tail -3
grep -n "^from atomworks" src/proteinfoundation/utils/pdb_utils.py

echo "===== 1. breadth of atomworks use in the repo (justifies pin vs patch) ====="
grep -rn "^from atomworks\|^import atomworks" --include=*.py src/ community_models/ 2>/dev/null | wc -l
grep -rhn "^from atomworks[a-z.]* import" --include=*.py src/ 2>/dev/null | sed 's/.*from //' | sort | uniq -c | sort -rn | head -20

echo "===== 2. pin atomworks to 2.2.1 (the API the repo source targets) ====="
uv pip install "atomworks[ml,openbabel,dev]==2.2.1" 2>&1 | tail -12
echo "atomworks install rc=${PIPESTATUS[0]}"

echo "===== 3. RE-APPLY build_uv_env.sh step 7 JAX pin, which the atomworks install clobbers ====="
uv pip install jaxlib==0.4.29+cuda12.cudnn91 \
    -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -6
echo "jaxlib rc=${PIPESTATUS[0]}"
uv pip install "jax[cuda12]==0.4.29" \
    -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -6
echo "jax rc=${PIPESTATUS[0]}"
uv pip install flax==0.9.0 --no-deps 2>&1 | tail -4
echo "flax rc=${PIPESTATUS[0]}"

echo "===== 4. versions now ====="
python - <<'PY'
import importlib.metadata as m
for p in ("atomworks","jax","jaxlib","flax","torch","colabdesign","numpy"):
    try: print(f"{p:14s}", m.version(p))
    except Exception as e: print(f"{p:14s} ABSENT ({type(e).__name__})")
PY

echo "===== 5. full import chain ====="
python - <<'PY'
import sys
try:
    from proteinfoundation.utils.pdb_utils import get_chain_ids_from_pdb
    from proteinfoundation.search.search_factory import instantiate_search, instantiate_refinement
    from proteinfoundation.search import BeamSearch, BestOfNSearch, FKSteering, MCTSSearch, SequenceHallucination, SinglePassGeneration
    from atomworks.io.utils.selection import AtomSelectionStack
    print("from_contig present:", hasattr(AtomSelectionStack, "from_contig"))
    import torch, jax
    print("torch", torch.__version__, "| jax", jax.__version__)
    print("IMPORT_CHAIN_OK")
except Exception as e:
    import traceback; traceback.print_exc()
    print("IMPORT_CHAIN_FAIL", type(e).__name__, e); sys.exit(1)
PY
CHAIN_RC=$?
echo "import chain rc=$CHAIN_RC"

echo "===== 6. reward + generate entry points (these are what the GPU job will import) ====="
python -c "
from proteinfoundation.rewards.alphafold2_reward import AF2RewardModel
from proteinfoundation.rewards.base_reward import CompositeRewardModel
print('rewards OK')" 2>&1 | tail -4
echo "rewards rc=$?"

echo "===== 7. freeze the resolved set next to the results (skill step 7: pin everything) ====="
uv pip freeze > /scratch/$USER/complexa_2026-10-07/logs/uv_pip_freeze.txt 2>&1
wc -l /scratch/$USER/complexa_2026-10-07/logs/uv_pip_freeze.txt
grep -iE "^(atomworks|jax|jaxlib|flax|torch|colabdesign|numpy|biotite)" /scratch/$USER/complexa_2026-10-07/logs/uv_pip_freeze.txt

if [ "$CHAIN_RC" -ne 0 ]; then echo "FATAL import chain still broken"; exit 21; fi
echo "DONE $(date -u +%FT%TZ)"
