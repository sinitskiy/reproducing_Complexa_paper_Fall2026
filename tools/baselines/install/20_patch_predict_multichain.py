"""Let predict.py fold a complex whose target is more than one chain.

Called by 20_patch_predict_multichain.sh, which carries the explanation.

Usage:  python3 20_patch_predict_multichain.py <path to predict.py>
"""
from __future__ import annotations

import ast
import pathlib
import sys

p = pathlib.Path(sys.argv[1])
lines = p.read_text(encoding="utf-8").splitlines()

if any("PATCHED 2026-10-15 multichain" in l for l in lines):
    print("  already patched")
    raise SystemExit(0)

# ----------------------------------------------------------------- the guard
#
#     if len(splits) > 2:
#         raise Exception(f"Pose {tag} has more than two chains. ...")
#
# A hard refusal, not a miscalculation. Everything downstream already works for any
# number of target chains, because all of it keys off ONE boundary - binderlen - and
# treats everything past it as target.
hits = [i for i, l in enumerate(lines) if "len(splits) > 2" in l]
if len(hits) != 1:
    raise SystemExit(f"FATAL: {len(hits)} occurrences of 'len(splits) > 2', expected 1")
i = hits[0]

raises = [j for j in range(i, min(i + 4, len(lines))) if "raise Exception" in lines[j]]
if not raises:
    raise SystemExit("FATAL: no raise found under the guard; inspect predict.py")
j = raises[0]

ind = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
body = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
lines[i:j + 1] = [
    ind + "# PATCHED 2026-10-15 multichain: a target may be more than one chain.",
    ind + "# Upstream refused outright. Nothing downstream needed changing: the",
    ind + "# residue mask, the ipAE blocks and both pLDDT means all key off the single",
    ind + "# boundary binderlen and treat everything past it as target, which is",
    ind + "# already correct for any number of target chains. VEGFA is a homodimer and",
    ind + "# its complexes are binder + two identical 94-residue copies.",
    ind + "if len(splits) < 1:",
    body + "raise Exception( f\"Pose {tag} is empty. This is not supported by this script.\" )",
]

# The original's own `elif len(splits) < 1` is now unreachable after our new first
# branch, and the `elif len(splits) == 2` has to become the >= 2 case. Rewrite the
# chain of branches rather than leaving dead code behind.
k = next((m for m in range(i, min(i + 20, len(lines)))
          if "len(splits) < 1" in lines[m] and m > i + 6), None)
if k is None:
    raise SystemExit("FATAL: cannot find the original 'len(splits) < 1' branch")
# drop that branch and its raise
kr = next(m for m in range(k, min(k + 4, len(lines))) if "raise Exception" in lines[m])
del lines[k:kr + 1]

two = [m for m, l in enumerate(lines) if "len(splits) == 2" in l]
if len(two) != 1:
    raise SystemExit(f"FATAL: {len(two)} 'len(splits) == 2' branches, expected 1")
lines[two[0]] = lines[two[0]].replace("len(splits) == 2", "len(splits) >= 2")

source = "\n".join(lines) + "\n"
ast.parse(source)

# Prove the refusal is gone and the boundary is still the first chain.
if any("more than two chains" in l for l in lines):
    raise SystemExit("FATAL: the refusal text is still present")
if not any("binderlen = splits[1].size()" in l for l in lines):
    raise SystemExit("FATAL: binderlen is no longer taken from the first chain")

with p.open("w", encoding="utf-8", newline="") as fh:
    fh.write(source)
print("  patched: >2 chains allowed, binderlen still splits[1].size(), AST clean")
