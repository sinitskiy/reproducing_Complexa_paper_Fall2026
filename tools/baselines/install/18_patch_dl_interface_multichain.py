"""Make dl_interface_design treat chain 1 as the binder and ALL the rest as fixed.

Called by 18_patch_dl_interface_multichain.sh, which carries the explanation.

Usage:  python3 18_patch_dl_interface_multichain.py <path to dl_interface_design.py>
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

changed = []

# ---------------------------------------------------------------- fixed_res dict
#
#     self.fixed_res = {
#         self.chains[0]: fixed_list,
#         self.chains[1]: []
#     }
#
# Two hardcoded indices. A three-chain complex leaves the third chain out of the dict
# entirely.
starts = [i for i, l in enumerate(lines) if l.strip() == "self.fixed_res = {"]
if len(starts) != 1:
    raise SystemExit(f"FATAL: {len(starts)} fixed_res assignments, expected exactly 1")
i = starts[0]
close = next(j for j in range(i, min(i + 8, len(lines))) if lines[j].strip() == "}")
ind = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
lines[i:close + 1] = [
    ind + "# PATCHED 2026-10-15 multichain: every chain gets an entry, not just two.",
    ind + "# The original hardcoded self.chains[0] and self.chains[1], so a complex",
    ind + "# with three chains left the third out of the dict entirely.",
    ind + "self.fixed_res = {c: [] for c in self.chains}",
    ind + "self.fixed_res[self.chains[0]] = fixed_list",
]
changed.append("fixed_res")

# ------------------------------------------------------- masked / visible chains
#
#     masked_chains  = sample_feats.chains[:-1]
#     visible_chains = [sample_feats.chains[-1]]
#
# "Everything except the last is designed." With two chains that is the binder; with
# three it is the binder AND one copy of the target. Inverted to "the first is designed,
# everything after it is held", which is identical for two chains and correct for any
# number - our normalisation guarantees the binder is first.
mi = [k for k, l in enumerate(lines) if "masked_chains" in l and "chains[:-1]" in l]
vi = [k for k, l in enumerate(lines) if "visible_chains" in l and "chains[-1]" in l]
if len(mi) != 1 or len(vi) != 1:
    raise SystemExit(f"FATAL: masked={len(mi)} visible={len(vi)} lines, expected 1 each")
m, v = mi[0], vi[0]
if abs(m - v) > 2:
    raise SystemExit(f"FATAL: the two lines are {abs(m - v)} apart; inspect them")
mind = lines[m][:len(lines[m]) - len(lines[m].lstrip())]
lo, hi = min(m, v), max(m, v)
lines[lo:hi + 1] = [
    mind + "# PATCHED 2026-10-15 multichain: design the FIRST chain, hold every other.",
    mind + "# The original designed chains[:-1] and held only chains[-1], which on a",
    mind + "# three-chain complex redesigns one copy of the target along with the",
    mind + "# binder - without erroring. Identical to the original for two chains.",
    mind + "masked_chains  = sample_feats.chains[:1]",
    mind + "visible_chains = sample_feats.chains[1:]",
]
changed.append("masked/visible")

source = "\n".join(lines) + "\n"
ast.parse(source)

# Prove both edits are real statements, not text that happens to be present.
tree = ast.parse(source)
got = set()
for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
        for tgt in node.targets:
            if isinstance(tgt, ast.Name) and tgt.id in ("masked_chains", "visible_chains"):
                got.add(tgt.id)
if got != {"masked_chains", "visible_chains"}:
    raise SystemExit(f"FATAL: AST sees {sorted(got)}, expected both assignments")

with p.open("w", encoding="utf-8", newline="") as fh:
    fh.write(source)
print(f"  patched: {', '.join(changed)}; AST confirms both assignments")
