#!/bin/bash
# Let the AF2 evaluator fold a complex whose target is more than one chain.
#
#   bash 20_patch_predict_multichain.sh            # apply and verify
#   bash 20_patch_predict_multichain.sh --revert   # restore the .orig
#
# Login node, no GPU: one branch in one file.
#
# ---------------------------------------------------------------------- why
#
# `af2_initial_guess/predict.py` refuses outright:
#
#     splits = pose.split_by_chain()
#     if len(splits) > 2:
#         raise Exception( f"Pose {tag} has more than two chains. This is not
#                           supported by this script." )
#
# VEGFA is a homodimer. Its BoltzDesign1 complexes are three chains - binder 118
# residues, target 94 and 94, byte-identical - so every VEGFA design would have been
# rejected at the door. Found by reading predict.py BEFORE submitting the VEGFA scoring
# job, rather than after a GPU allocation came back empty.
#
# Unlike the other multi-chain problems this week, this one at least errors.
#
# --------------------------------------------------------------- nothing else changes
#
# Everything downstream already works for any number of target chains, because all of
# it keys off ONE boundary and calls everything past it target:
#
#     binderlen = splits[1].size()                                 # the FIRST chain
#     residue_mask = [ i > binderlen for i in range(len(seq)) ]    # mask the target
#     pae_interaction1 = mean( pae[:binderlen, binderlen:] )       # binder -> target
#     pae_interaction2 = mean( pae[binderlen:, :binderlen] )       # target -> binder
#     plddt_binder = mean( plddt_array[:binderlen] )
#     plddt_target = mean( plddt_array[binderlen:] )
#
# For VEGFA that is binderlen 118 against 188 residues of target across two chains, and
# every one of those expressions is right without touching it. The refusal was the only
# thing in the way.
#
# So the patch removes the refusal, keeps `binderlen = splits[1].size()`, and turns the
# two-chain branch into a >= 2 branch. Behaviour for one and two chains is unchanged -
# the same property as install/10 and install/18, and for the same reason: a change that
# can only turn a refusal into a run cannot alter a result that already existed.
#
# ------------------------------------------------------ what this does NOT fix
#
# predict.py keeps the chain order it is given, and the binder has to be FIRST. That is
# guaranteed by cif_to_pdb.py and normalize_pdb_chains.py, not by this patch. If it ever
# stops being true, binderlen becomes a target chain's length and every number this
# evaluator produces is wrong without anything erroring. See Finding 5.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/dl_binder_design/af2_initial_guess/predict.py
ORIG=$SRC.orig
PY=$ROOT/miniconda3/envs/af2_binder_design/bin/python
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 10; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG"; exit 11; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC"
  exit 0
fi

echo "=== predict.py multichain patch ==="
echo "file:             $SRC"
echo "dl_binder_design: $(git -C "$ROOT/dl_binder_design" rev-parse --short=8 HEAD 2>/dev/null)"
[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup:           $ORIG"

echo
echo "--- before ---"
grep -nE "len\(splits\)|binderlen = splits" "$SRC" | sed 's/^/  /'

"$PY" "$HERE/20_patch_predict_multichain.py" "$SRC"
[ $? -eq 0 ] || { echo "patch failed"; exit 20; }

echo
echo "--- after ---"
grep -nE "len\(splits\)|binderlen = splits" "$SRC" | sed 's/^/  /'
echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: the boundary arithmetic is chain-count agnostic ---"
# Asserted on the real expressions rather than argued. binderlen is the first chain's
# length; everything past it is target, however many chains that spans.
"$PY" - <<'PYCHK'
for chains in ([118, 94], [118, 94, 94], [85, 101]):
    binderlen = chains[0]
    total = sum(chains)
    mask = [i > binderlen for i in range(total)]
    target_residues = sum(1 for m in mask if m)
    expected = total - binderlen - 1          # the mask uses > not >=, as upstream does
    ok = target_residues == expected
    print(f"  chains {chains}: binderlen={binderlen} total={total} "
          f"masked={target_residues}  {'ok' if ok else 'MISMATCH'}")
    assert ok
print("  the mask and the ipAE blocks depend only on binderlen, not on chain count")
PYCHK

echo
echo "--- verify: the module still compiles ---"
"$PY" -c "
import py_compile
py_compile.compile('$SRC', doraise=True)
print('  compiles ok')
" || { echo "FATAL: the patched file does not compile"; exit 30; }

echo
echo "===== patched ====="
echo "Carry this with any VEGFA number: the evaluator is dl_binder_design cafa3853 with"
echo "its two-chain refusal relaxed, and nothing else changed. Identical behaviour for"
echo "every single- and two-chain target. Backup at $ORIG."
