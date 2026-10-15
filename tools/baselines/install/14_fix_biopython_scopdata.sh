#!/bin/bash
# Make the vendored AlphaFold import a table Biopython moved three releases ago.
#
#   bash 14_fix_biopython_scopdata.sh            # apply and verify
#   bash 14_fix_biopython_scopdata.sh --revert   # restore the .orig
#
# No GPU and no allocation: one import line in one file, run on the login node.
#
# ---------------------------------------------------------------------- the break
#
# 30_score_designs.sbatch completed cif->pdb and all 128 ProteinMPNN threadings, then
# both folds died identically before AF2 did any work:
#
#   File ".../alphafold/data/mmcif_parsing.py", line 22, in <module>
#       from Bio.Data import SCOPData
#   ImportError: cannot import name 'SCOPData' from 'Bio.Data'
#
# `Bio.Data.SCOPData` was deprecated in Biopython 1.78 and REMOVED in 1.80 (Nov 2022).
# The env has 1.88, because af2_binder_design.yml lists `biopython` with no version -
# the same unpinned-dependency shape as the numpy and dm-haiku problems in 13. This is
# the third instance, which is worth saying plainly: in that file, every dependency
# without a version is a dependency pinned to "whenever you happen to install this".
#
# ----------------------------------------------------------------- what it is used for
#
# Exactly one call site in the whole of dl_binder_design:
#
#   mmcif_parsing.py:22   from Bio.Data import SCOPData
#   mmcif_parsing.py:271  code = SCOPData.protein_letters_3to1.get(monomer.id, 'X')
#
# A three-letter to one-letter residue lookup, with 'X' for anything unknown. Biopython
# itself names the replacement in its 1.80 release notes:
# `Bio.Data.PDBData.protein_letters_3to1_extended`, 1032 entries on 1.88, ALA -> A.
#
# ------------------------------------------------------------------ why a shim
#
# The patch does not swap one import for the other. It tries the old name first and
# falls back, so the file works against both old and new Biopython:
#
#   try:
#       from Bio.Data import SCOPData as _scop_data
#   except ImportError:
#       from Bio.Data import PDBData as _scop_data
#
# and the call site reads `_scop_data.protein_letters_3to1*`. Hard-swapping would fix
# this machine and break anyone running the Biopython the file was written against,
# which is the opposite of the problem being solved.
#
# Applied to the /scratch working copy with a .orig beside it. Upstream is untouched
# and still pinned at cafa3853.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/dl_binder_design/af2_initial_guess/alphafold/data/mmcif_parsing.py
ORIG=$SRC.orig
PY=$ROOT/miniconda3/envs/af2_binder_design/bin/python

[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 10; }
[ -x "$PY" ] || { echo "FATAL: af2_binder_design env missing"; exit 11; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG"; exit 12; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC"
  exit 0
fi

echo "=== Biopython SCOPData shim ==="
echo "file:       $SRC"
echo "biopython:  $("$PY" -c 'import Bio;print(Bio.__version__)')"
[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup:     $ORIG"

echo
echo "--- before ---"
grep -n "SCOPData" "$SRC" || echo "  (no SCOPData reference)"

"$PY" - "$SRC" <<'PY'
import pathlib
import sys

p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8")

if "_scop_data" in text:
    print("  already patched")
    sys.exit(0)

old_import = "from Bio.Data import SCOPData"
new_import = (
    "# PATCHED 2026-10-15: Bio.Data.SCOPData was removed in Biopython 1.80; the table\n"
    "# lives in Bio.Data.PDBData now. Tries the old name first so this file still works\n"
    "# against the Biopython it was written against.\n"
    "try:\n"
    "    from Bio.Data import SCOPData as _scop_data\n"
    "except ImportError:  # Biopython >= 1.80\n"
    "    from Bio.Data import PDBData as _scop_data"
)
if old_import not in text:
    sys.exit("FATAL: the SCOPData import is not where it was; inspect the file")
if text.count(old_import) != 1:
    sys.exit(f"FATAL: {text.count(old_import)} import lines, expected exactly 1")
text = text.replace(old_import, new_import)

# The two modules name the table differently, and the ORDER of the getattr chain is
# the whole correctness of this patch. Measured on Biopython 1.88:
#
#   PDBData.protein_letters_3to1            20 entries, standard residues only
#   PDBData.protein_letters_3to1_extended   1032 entries, MSE -> M, and so on
#
# BOTH exist, so asking for protein_letters_3to1 first silently gets the 20-entry
# table and every modified residue becomes 'X'. The first version of this patch did
# exactly that, and its own verification caught it: "20 entries, ALA->A, MSE->None".
# The removed SCOPData.protein_letters_3to1 was the FULL table, so the extended one
# is its equivalent and must be preferred. Old SCOPData has no _extended attribute,
# so checking for that first is also correct against the Biopython this file was
# written against.
#
# Rebuilt line by line at the original indentation; doing string surgery on
# indentation is how the YAML bug in 09 happened.
old_use = "code = SCOPData.protein_letters_3to1.get(monomer.id, 'X')"
if old_use not in text:
    sys.exit("FATAL: the SCOPData call site changed; inspect line 271")

lines = text.splitlines()
hits = [i for i, l in enumerate(lines) if l.strip() == old_use]
if len(hits) != 1:
    sys.exit(f"FATAL: {len(hits)} call sites, expected exactly 1")
i = hits[0]
indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
lines[i:i + 1] = [
    f"{indent}_table = getattr(_scop_data, 'protein_letters_3to1_extended', None)",
    f"{indent}if _table is None:",
    f"{indent}    _table = _scop_data.protein_letters_3to1",
    f"{indent}code = _table.get(monomer.id, 'X')",
]
text = "\n".join(lines) + "\n"

with p.open("w", encoding="utf-8", newline="") as fh:
    fh.write(text)
print("  patched")
PY
[ $? -eq 0 ] || { echo "patch failed"; exit 20; }

echo
echo "--- after ---"
grep -n "_scop_data\|_table\|code = " "$SRC" | head -8
echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: the whole predict.py import chain ---"
# Not just this file. predict.py pulls in alphafold.data.pipeline -> templates ->
# mmcif_parsing, plus jax, haiku, tensorflow and pyrosetta, and the point of this
# check is to find the NEXT 2023-era import break now rather than on a GPU node.
( cd "$ROOT/dl_binder_design/af2_initial_guess" \
  && "$PY" -c "
import sys
from alphafold.data import mmcif_parsing
t = getattr(mmcif_parsing._scop_data, 'protein_letters_3to1_extended', None)
if t is None:
    t = mmcif_parsing._scop_data.protein_letters_3to1
assert t.get('ALA') == 'A' and t.get('TRP') == 'W', 'standard residues are wrong'
# MSE is the canary: present in the table SCOPData had, absent from the 20-entry
# one, so it is what separates the right table from the plausible-looking wrong one.
assert t.get('MSE') == 'M', f'expected MSE->M, got {t.get(chr(77)+chr(83)+chr(69))} - wrong table'
print(f'  residue table ok: {len(t)} entries, ALA->A, TRP->W, MSE->{t.get(chr(77)+chr(83)+chr(69))}')
from alphafold.data import pipeline, templates
print('  alphafold.data.pipeline and templates: ok')
" 2>&1 | tail -6 )
VRC=$?

echo
( cd "$ROOT/dl_binder_design/af2_initial_guess" \
  && "$PY" predict.py --help 2>&1 | head -4 | sed 's/^/  /' )

echo
if [ "$VRC" -eq 0 ]; then
  echo "===== patched and the import chain is clean ====="
  echo "Carry this with any scored number: the evaluator is dl_binder_design cafa3853"
  echo "plus a two-line Biopython compatibility shim in its vendored"
  echo "alphafold/data/mmcif_parsing.py. Backup at $ORIG."
else
  echo "===== the import chain is still broken; read the error above ====="
  exit 30
fi
