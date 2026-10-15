#!/bin/bash
# Let BoltzDesign1 build a YAML that Boltz will accept for a homodimer target.
#
#   bash 17_fix_boltzdesign_homodimer_msa.sh            # apply and verify
#   bash 17_fix_boltzdesign_homodimer_msa.sh --revert   # restore the .orig
#
# Login node, no GPU: one expression in one file.
#
# ---------------------------------------------------------------------- the break
#
# `20_run_baseline.sbatch boltzdesign1 VEGFA` died after 62 s:
#
#   ValueError: All proteins with the same sequence must share the same MSA!
#   boltz/src/boltz/data/parse/schema.py:572
#
# The YAML BoltzDesign1 generated says exactly why:
#
#   - protein: {id: [B], sequence: VVKFMDVYQ...CECRPK, msa: .../VEGFA_B_env/msa.npz}
#   - protein: {id: [C], sequence: VVKFMDVYQ...CECRPK, msa: .../VEGFA_C_env/msa.npz}
#
# Identical 94-residue sequences - VEGFA is a homodimer - with two different MSA files.
# Both files are byte-identical in content (3127 sequences x 94 residues each), because
# they were computed from the same sequence; they just have different names.
#
# boltzdesign/input_utils.py:314 keys the MSA path on the CHAIN:
#
#   msa_path = config.MSA_DIR / f"{name}_{chain_id}_env/msa.npz"
#
# One path per chain. For a monomeric target that is the same thing as one path per
# sequence, which is why TrkA and IFNAR2 get through this step and VEGFA does not.
# Boltz then enforces the invariant the naming scheme quietly breaks.
#
# ---------------------------------------------------------------------- the fix
#
# Key it on the sequence instead: the first chain carrying a given sequence owns the
# MSA, and any later chain with the same sequence points at that same file. The MSA is
# computed once rather than twice, which is also what section 2.2 means by shared
# per-target preprocessing.
#
# This is the third distinct way VEGFA's homodimer has broken something this week, and
# the first that is fixable:
#   - AlphaDesign cannot say which chain its hotspots are on, and never will be able to
#     within its config format (Finding 2). Not run.
#   - normalize_pdb_chains.py refuses a complex where both chains match the target,
#     because which copy the binder sits on cannot be read off the structure.
#   - this: two names for one sequence, rejected downstream.
#
# Applied to the /scratch working copy with a .orig beside it. The clone stays pinned
# at 31aeedd7.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/BoltzDesign1/boltzdesign/input_utils.py
ORIG=$SRC.orig
PY=$ROOT/miniconda3/envs/boltz_design/bin/python

[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 10; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG"; exit 11; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC"
  exit 0
fi

echo "=== BoltzDesign1 homodimer MSA patch ==="
echo "file:         $SRC"
echo "BoltzDesign1: $(git -C "$ROOT/BoltzDesign1" rev-parse --short=8 HEAD 2>/dev/null)"
[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup:       $ORIG"

echo
echo "--- before ---"
grep -n "_env/msa.npz" "$SRC" | sed 's/^/  /'

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$PY" "$HERE/17_patch_input_utils.py" "$SRC"
[ $? -eq 0 ] || { echo "patch failed"; exit 20; }

echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: the module still imports and compiles ---"
"$PY" -c "
import py_compile, sys
py_compile.compile('$SRC', doraise=True)
print('  compiles ok')
" || { echo "FATAL: the patched file does not compile"; exit 30; }

( cd "$ROOT/BoltzDesign1" && PYTHONPATH="$ROOT/BoltzDesign1/boltzdesign:$ROOT/BoltzDesign1" \
  "$PY" -c "
import input_utils
print('  import input_utils: ok')
" 2>&1 | tail -3 )

echo
echo "===== patched ====="
echo "Carry this with any VEGFA BoltzDesign1 number: the generator is upstream 31aeedd7"
echo "with input_utils.py keying MSA files on sequence rather than chain, so the two"
echo "copies of a homodimer target share one MSA as Boltz requires. Backup at $ORIG."
echo
echo "Next: sbatch runs/20_run_baseline.sbatch boltzdesign1 VEGFA"
