"""Rewrite BoltzDesign1's per-chain MSA path into a per-sequence one.

Called by 17_fix_boltzdesign_homodimer_msa.sh, which carries the full explanation of
why. Kept as its own file rather than a heredoc inside that script: the patch needs
Python quoting and f-strings, and nesting that in a shell heredoc broke the first
attempt - the inner terminator closed the outer one.

Usage:  python3 17_patch_input_utils.py <path to input_utils.py>
"""
from __future__ import annotations

import ast
import pathlib
import sys

p = pathlib.Path(sys.argv[1])
lines = p.read_text(encoding="utf-8").splitlines()

if any("_msa_owner_by_seq" in l for l in lines):
    print("  already patched")
    raise SystemExit(0)

# --------------------------------------------------------------- the call site
#
# Located by line rather than by matching the block as one string. The original carries
# trailing whitespace on two of its lines, and a whole-block match is a hostage to every
# space surviving every copy between a laptop and the cluster. It did not survive.
starts = [i for i, l in enumerate(lines)
          if "msa_path = (config.MSA_DIR" in l and "_env/msa.npz" in l]
if len(starts) != 1:
    raise SystemExit(f"FATAL: {len(starts)} msa_path assignments, expected exactly 1")
i = starts[0]

ends = [j for j in range(i, min(i + 12, len(lines))) if "Processed MSA for" in lines[j]]
if not ends:
    raise SystemExit("FATAL: cannot find the end of the block (the Processed MSA print)")
j = ends[0]

ind = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
lines[i:j + 1] = [
    ind + "# PATCHED 2026-10-15: key the MSA on the SEQUENCE, not the chain.",
    ind + "# Boltz rejects a YAML where two chains share a sequence but name different",
    ind + "# MSA files (schema.py:572), which is exactly what the original per-chain",
    ind + "# naming produces for a homodimer target such as VEGFA. The first chain with",
    ind + "# a given sequence owns the file; later chains with the same sequence reuse",
    ind + "# it, so the MSA is also computed once instead of once per copy - which is",
    ind + "# what section 2.2 means by shared per-target preprocessing.",
    ind + "if use_msa and not all(x == 'X' for x in info['sequence']):",
    ind + "    _seq = info['sequence']",
    ind + "    _owner = _msa_owner_by_seq.get(_seq)",
    ind + "    if _owner is None:",
    ind + "        _msa_owner_by_seq[_seq] = chain_id",
    ind + '        msa_path = config.MSA_DIR / f"{name}_{chain_id}_env/msa.npz"',
    ind + "        process_msa(chain_id, _seq, name, config)",
    ind + '        print(f"Processed MSA for {name} chain {chain_id}")',
    ind + "    else:",
    ind + '        msa_path = config.MSA_DIR / f"{name}_{_owner}_env/msa.npz"',
    ind + '        print(f"Reusing chain {_owner} MSA for {name} chain {chain_id}"',
    ind + '              f" (identical sequence)")',
    ind + "else:",
    ind + '    msa_path = "empty"',
]

# ------------------------------------------------------------- the declaration
#
# The dict has to exist before the loop that fills it, and inside the function rather
# than at module scope, so two targets processed in one interpreter cannot leak MSA
# paths into each other.
#
# SKIP THE DOCSTRING ENTIRELY. The first version tested each line for a leading triple
# quote, which is true of the opening line and false of every line of prose inside it,
# so the declaration was inserted into the middle of the docstring and the name never
# existed at runtime:
#
#     NameError: name '_msa_owner_by_seq' is not defined
#
# at input_utils.py:327, which is how a patch that reported success produced a job that
# failed in 62 seconds.
loop = next(k for k, l in enumerate(lines) if "_msa_owner_by_seq.get(_seq)" in l)
fn = max(k for k, l in enumerate(lines[:loop]) if l.startswith("def "))

body = fn + 1
while body < loop and not lines[body].strip():
    body += 1

if body < loop:
    stripped = lines[body].lstrip()
    for q in ('"""', "'''"):
        if not stripped.startswith(q):
            continue
        rest = stripped[len(q):]
        if q in rest:                       # one-line docstring
            body += 1
        else:
            body += 1
            while body < loop and q not in lines[body]:
                body += 1
            body += 1                       # the closing delimiter's own line
        while body < loop and not lines[body].strip():
            body += 1
        break

if body >= loop:
    raise SystemExit("FATAL: found no statement to insert the declaration before")

bi = lines[body][:len(lines[body]) - len(lines[body].lstrip())]
lines[body:body] = [
    bi + "# PATCHED 2026-10-15: sequence -> the chain that owns its MSA file.",
    bi + "# Function-local on purpose; at module scope one target's paths would leak",
    bi + "# into the next in the same interpreter.",
    bi + "_msa_owner_by_seq = {}",
]

# ------------------------------------------------------------------- prove it
#
# Checked against the parsed AST, not against the text, because "the line is there" is
# exactly what was true the first time and exactly what was not enough.
source = "\n".join(lines) + "\n"
tree = ast.parse(source)
assigned = {n.id
            for node in ast.walk(tree) if isinstance(node, ast.Assign)
            for n in node.targets if isinstance(n, ast.Name)}
if "_msa_owner_by_seq" not in assigned:
    raise SystemExit("FATAL: _msa_owner_by_seq is not an assignment in the parsed AST - "
                     "it has probably landed inside a docstring again")

decl = next(k for k, l in enumerate(lines) if l.strip() == "_msa_owner_by_seq = {}")
use = next(k for k, l in enumerate(lines) if "_msa_owner_by_seq.get(_seq)" in l)
if decl >= use:
    raise SystemExit(f"FATAL: declared at line {decl + 1}, used at {use + 1}")

with p.open("w", encoding="utf-8", newline="") as fh:
    fh.write(source)
print(f"  patched; declared line {decl + 1}, used line {use + 1}, AST confirms assignment")
