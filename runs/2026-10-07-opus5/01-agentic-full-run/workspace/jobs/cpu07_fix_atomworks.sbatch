#!/bin/bash
#SBATCH --job-name=cpu07_fixaw
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export UV_CACHE_DIR=/scratch/$USER/uv
export VIRTUAL_ENV="$R/.venv"
cd "$R" || { echo "FATAL no repo"; exit 10; }

TEST='
import sys
try:
    from proteinfoundation.utils.pdb_utils import get_chain_ids_from_pdb
    from proteinfoundation.search.search_factory import instantiate_search, instantiate_refinement
    from proteinfoundation.search import BeamSearch, BestOfNSearch, FKSteering, MCTSSearch, SequenceHallucination
    from atomworks.io.utils.selection import AtomSelectionStack
    print("IMPORT_CHAIN_OK")
except Exception as e:
    print("IMPORT_CHAIN_FAIL", type(e).__name__, e); sys.exit(1)
'

echo "===== OPTION A: pin atomworks==2.2.1 (contemporary with repo code, released 2026-06-08) ====="
uv pip install "atomworks[ml,openbabel,dev]==2.2.1" 2>&1 | tail -25
A_INSTALL=${PIPESTATUS[0]}; echo "install A rc=$A_INSTALL"
python -c "import importlib.metadata as m; print('atomworks now', m.version('atomworks'))" 2>&1 | tail -1
python -c "$TEST" 2>&1 | tail -6
A_RC=$?; echo "OPTION A import rc=$A_RC"

if [ "$A_RC" -eq 0 ]; then
  echo "RESULT: OPTION A WORKS - atomworks pinned to 2.2.1, repo source untouched"
  echo "--- confirm from_contig is the API the repo calls ---"
  python -c "
from atomworks.io.utils.selection import AtomSelectionStack
print('from_contig present:', hasattr(AtomSelectionStack,'from_contig'))
"
  echo "--- torch still intact after the downgrade? ---"
  python -c "import torch; print('torch', torch.__version__)"
  echo "CHOSEN=A"
  echo "DONE"
  exit 0
fi

echo "===== OPTION A FAILED. Reverting to 3.0.0 and patching the single moved import ====="
uv pip install "atomworks[ml,openbabel,dev]==3.0.0" 2>&1 | tail -15
echo "reinstall 3.0.0 rc=${PIPESTATUS[0]}"
cp src/proteinfoundation/utils/pdb_utils.py src/proteinfoundation/utils/pdb_utils.py.orig
sed -i 's|^from atomworks.io.utils.selection import AtomSelectionStack$|from atomworks.io.utils.query import AtomSelectionStack  # moved in atomworks 3.0.0 (was .selection); patched by run 2026-10-07|' \
  src/proteinfoundation/utils/pdb_utils.py
echo "--- diff ---"; diff src/proteinfoundation/utils/pdb_utils.py.orig src/proteinfoundation/utils/pdb_utils.py
TEST_B=${TEST/from atomworks.io.utils.selection import AtomSelectionStack/from atomworks.io.utils.query import AtomSelectionStack}
python -c "$TEST_B" 2>&1 | tail -6
B_RC=$?; echo "OPTION B import rc=$B_RC"
if [ "$B_RC" -eq 0 ]; then echo "RESULT: OPTION B WORKS - atomworks 3.0.0 + one-line import patch"; echo "CHOSEN=B"; echo "DONE"; exit 0; fi
echo "FATAL both options failed"; exit 20
