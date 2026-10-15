#!/bin/bash
# Fix an upstream bug that makes AlphaDesign unrunnable at any binder length but 50.
#
#   bash 10_patch_alphadesign_binder_size.sh          # apply and verify
#   bash 10_patch_alphadesign_binder_size.sh --revert # restore the .orig
#
# No GPU, no allocation: this is a three-character edit to one source file, run on the
# login node.
#
# ---------------------------------------------------------------------------- the bug
#
# alpha-design/alphadesign/binder_inputs.py (commit bd6dddc8) builds the argument
# string for run_alphadesign.py. Line 33, verbatim:
#
#     args = """--sequence {target_design_sequence}:x[50] """ \
#            """--init_sequence {target_sequence}{binder_constraint} """ \
#            """--pdb {target_path}:{target_constraint}{binder_constraint} """ \
#
# `binder_constraint` is "X" * binder_size and honours the --binder_size option.
# The `x[50]` on the first line does not. It is a literal.
#
# So with --binder_size 85 against our 101-residue TrkA target the two halves of the
# same command disagree about how long the binder is:
#
#     --sequence       declares 101 + 50 = 151 positions
#     --init_sequence  declares 101 + 85 = 186 positions
#
# which surfaces downstream as
#
#     IndexError: index 186 is out of bounds for axis 0 with size 151
#
# an error that names neither the option nor the file responsible.
#
# ------------------------------------------------------- why this is a bug, not syntax
#
# `x[50]` could plausibly have been a range, e.g. a minimum with the length sampled
# above it. It is not. From alphadesign/blueprints/blueprint_parser.py:21, the Lark
# grammar is:
#
#     free: "x[" num "]"
#     num: INT
#
# One INT. No range form exists in the grammar, so x[50] means exactly 50 free
# positions and nothing else.
#
# ----------------------------------------------------------- why the fix is safe
#
# At the default --binder_size 50 the patched string is byte-identical to the original,
# so nothing that worked before changes. At any other value the unpatched code raises
# IndexError and produces no output at all. The patch can therefore only convert a
# crash into a run; there is no behaviour it can silently alter.
#
# Applied to the /scratch working copy only, with a .orig kept beside it. Upstream is
# untouched, the pinned commit is still bd6dddc8, and the deviation is recorded here
# rather than in a shell history. Section 1 of EVALUATION_PROTOCOL.md asks for each
# arm's setup to be declared in writing; a patched generator counts.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/alpha-design/alphadesign/binder_inputs.py
ORIG=$SRC.orig

[ -f "$SRC" ] || { echo "FATAL: $SRC missing - run 00_bootstrap.sbatch first"; exit 10; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG to revert to"; exit 11; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC from $ORIG"
  exit 0
fi

echo "=== AlphaDesign binder_size patch ==="
echo "file:   $SRC"
echo "commit: $(git -C "$ROOT/alpha-design" rev-parse --short=8 HEAD 2>/dev/null)"

[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup: $ORIG"

echo
echo "--- before ---"
grep -n 'x\[50\]' "$SRC" || echo "  (no literal x[50] found)"

python3 - "$SRC" <<'PY'
import pathlib
import sys

p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8")

needle = '"""--sequence {target_design_sequence}:x[50] """'
fixed = '"""--sequence {target_design_sequence}:x[{binder_size}] """'

if fixed in text:
    print("  already patched")
    sys.exit(0)
if needle not in text:
    sys.exit("FATAL: the x[50] line is not where it was; upstream changed, inspect it")
if text.count(needle) != 1:
    sys.exit(f"FATAL: {text.count(needle)} matches, expected exactly 1")
text = text.replace(needle, fixed)

# {binder_size} now appears in the format string, so it has to be passed to .format().
# Appending it to the existing keyword list rather than relying on argument order,
# because the call site spans several lines and positional edits there are how the
# run_alphadesign.py off-by-one in this same project happened.
anchor = "                binder_constraint=\"X\" * binder_size,"
if anchor not in text:
    sys.exit("FATAL: cannot find the binder_constraint keyword to append after")
text = text.replace(anchor, anchor + "\n                binder_size=binder_size,")

with p.open("w", encoding="utf-8", newline="") as fh:
    fh.write(text)
print("  patched")
PY
RC=$?
[ "$RC" -eq 0 ] || { echo "patch failed rc=$RC"; exit 20; }

echo
echo "--- after ---"
grep -n 'x\[{binder_size}\]\|binder_size=binder_size' "$SRC"
echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: the two halves must now agree ---"
# Proof, not assertion. Call binder_args at a non-default size against the real target
# and check that the length --sequence declares equals the length --init_sequence does.
# TrkA's structure is 1www_cropped.pdb, not TrkA.pdb - targets/targets.yaml maps the
# benchmark name onto Proteina-Complexa's bundled construct file, so the name on disk
# is the PDB id. Any target works for this check; TrkA is the one we have designs for.
BUNDLED=$ROOT/targets/structures/proteina_complexa_bundled
TARGET=${TARGET_PDB:-$BUNDLED/1www_cropped.pdb}
if [ ! -f "$TARGET" ]; then
  echo "  SKIPPED: $TARGET not found; patch applied but UNVERIFIED"
  echo "  Pass TARGET_PDB=<path> to verify against another construct."
  exit 0
fi
echo "  target: $TARGET"

"$ROOT/miniconda3/envs/alphadesign/bin/python" - "$ROOT" "$TARGET" <<'PY'
import re
import sys

root, target = sys.argv[1], sys.argv[2]
sys.path.insert(0, f"{root}/alpha-design")
from alphadesign.binder_inputs import binder_args          # noqa: E402

bad = 0
for size in (50, 85, 120):
    args = binder_args(target, binder_size=size)
    seq_spec = re.search(r"--sequence (\S+)", args).group(1)
    init_spec = re.search(r"--init_sequence (\S+)", args).group(1)

    # --sequence is target:x[N]; --init_sequence is one concatenated string.
    declared = int(re.search(r"x\[(\d+)\]", seq_spec.split(":")[-1]).group(1))
    target_len = len(seq_spec.split(":")[0])
    init_len = len(init_spec)

    ok = declared == size and target_len + declared == init_len
    bad += 0 if ok else 1
    print(f"  binder_size={size:<4} --sequence says {target_len}+{declared}="
          f"{target_len + declared}  --init_sequence says {init_len}  "
          f"{'ok' if ok else 'MISMATCH'}")

sys.exit(0 if bad == 0 else 1)
PY
VRC=$?
echo
if [ "$VRC" -eq 0 ]; then
  echo "===== patched and verified at three binder sizes ====="
  echo "AlphaDesign can now be run at a binder length other than 50. Carry this"
  echo "sentence with any AlphaDesign number: the generator is upstream bd6dddc8"
  echo "plus this one-line fix to binder_inputs.py, backup at $ORIG."
else
  echo "===== VERIFICATION FAILED - the lengths still disagree ====="
  echo "Do not run AlphaDesign on this. Inspect the diff above."
  exit 30
fi
