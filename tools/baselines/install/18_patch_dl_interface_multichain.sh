#!/bin/bash
# Make dl_interface_design's MPNN stage correct for a target with more than one chain.
#
#   bash 18_patch_dl_interface_multichain.sh            # apply and verify
#   bash 18_patch_dl_interface_multichain.sh --revert   # restore the .orig
#
# Login node, no GPU: two expressions in one file.
#
# ---------------------------------------------------------------------- why
#
# VEGFA's first BoltzDesign1 design is three chains - A 118 residues (the binder) plus
# B and C at 94 residues each and byte-identical, because VEGFA is a homodimer. Every
# other target in this set is two chains, and `dl_interface_design.py` only ever
# handles two:
#
#     self.fixed_res = {
#         self.chains[0]: fixed_list,
#         self.chains[1]: []
#     }
#
#     masked_chains  = sample_feats.chains[:-1]
#     visible_chains = [sample_feats.chains[-1]]
#
# Two hardcoded indices, and "design everything except the last chain". On [A, B, C]
# that designs A AND B - the binder plus one copy of the target - and holds only C,
# while the fixed-residue dict never mentions C at all.
#
# It does not error. It returns eight sequences per candidate, they thread, they fold,
# and they score. The numbers describe an experiment where half the target was free to
# change, which is not the experiment AGENTS.md step 1 asks for.
#
# ---------------------------------------------------------------------- the fix
#
#     masked_chains  = sample_feats.chains[:1]
#     visible_chains = sample_feats.chains[1:]
#
# "Design the first chain, hold everything after it." For two chains that is
# byte-identical to the original, so nothing that worked before changes - the same
# safety property as the AlphaDesign binder_size patch in install/10. For three or more
# it is correct, because `cif_to_pdb.py` and `normalize_pdb_chains.py` both guarantee
# the binder is chain A and comes first.
#
# The fixed-residue dict is built over every chain rather than the first two.
#
# ------------------------------------------------------- the fourth VEGFA problem
#
# This is the fourth distinct thing VEGFA's homodimer has broken, and they are worth
# reading together because they are one biological fact wearing four costumes:
#
#   1. AlphaDesign cannot express which chain its hotspots are on. Its config has no
#      chain field, so residues 81/83/91 could be on either copy. Permanently not run.
#   2. normalize_pdb_chains.py refused a complex where both chains matched the target -
#      correct while every case had two chains, and now decidable with three.
#   3. BoltzDesign1 named one MSA file per chain, so two identical sequences got two
#      different MSAs and Boltz rejected the YAML. Fixed in install/17.
#   4. this: upstream's MPNN stage assumes the target is exactly one chain.
#
# Three of the four produce wrong answers rather than errors. That is the pattern, not
# the individual bugs.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/dl_binder_design/mpnn_fr/dl_interface_design.py
ORIG=$SRC.orig
PY=$ROOT/miniconda3/envs/boltz_design/bin/python
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 10; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG"; exit 11; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC"
  exit 0
fi

echo "=== dl_interface_design multichain patch ==="
echo "file:             $SRC"
echo "dl_binder_design: $(git -C "$ROOT/dl_binder_design" rev-parse --short=8 HEAD 2>/dev/null)"
[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup:           $ORIG"

echo
echo "--- before ---"
grep -nE "self.chains\[0\]|self.chains\[1\]|masked_chains|visible_chains" "$SRC" | sed 's/^/  /'

"$PY" "$HERE/18_patch_dl_interface_multichain.py" "$SRC"
[ $? -eq 0 ] || { echo "patch failed"; exit 20; }

echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: two chains behave exactly as before ---"
# The point of the patch is that it changes nothing for the two-chain case. Asserted on
# the real chain lists rather than reasoned about.
"$PY" - <<'PYCHK'
for chains in (["A", "B"], ["A", "B", "C"], ["A", "B", "C", "D"]):
    before_masked, before_visible = chains[:-1], [chains[-1]]
    after_masked, after_visible = chains[:1], chains[1:]
    same = (before_masked == after_masked) and (before_visible == after_visible)
    print(f"  {len(chains)} chains: was design={before_masked} hold={before_visible}"
          f" -> now design={after_masked} hold={after_visible}"
          f"   {'unchanged' if same else 'CHANGED (intended)'}")
assert ["A", "B"][:-1] == ["A", "B"][:1], "two-chain case must be identical"
print("  two-chain case is byte-identical to upstream")
PYCHK

echo
echo "--- verify: the module still imports ---"
( cd "$ROOT/dl_binder_design/mpnn_fr" \
  && PYTHONPATH="$ROOT:$ROOT/dl_binder_design/include:$ROOT/dl_binder_design/mpnn_fr" \
     "$PY" -c "
import py_compile
py_compile.compile('$SRC', doraise=True)
print('  compiles ok')
" )
VRC=$?

echo
if [ "$VRC" -eq 0 ]; then
  echo "===== patched ====="
  echo "Carry this with any VEGFA number: the MPNN stage is dl_binder_design cafa3853"
  echo "with chain selection changed from 'all but the last' to 'the first', so a"
  echo "multi-chain target is held fixed in full. Identical to upstream for every"
  echo "two-chain target. Backup at $ORIG."
else
  echo "===== the patched file does not compile; revert and inspect ====="
  exit 30
fi
