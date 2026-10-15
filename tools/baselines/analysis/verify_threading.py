#!/usr/bin/env python3
"""Check that ProteinMPNN threading changed the binder and nothing else.

    python3 verify_threading.py <original.pdb> <threaded_dir>

Exits non-zero if any target chain differs from the original. Run it before committing
GPU time to a full scoring pass, not after.

------------------------------------------------------------------------ why

`dl_interface_design.py` decides which chain to redesign from chain ORDER, and upstream
decides it as "every chain except the last":

    masked_chains  = sample_feats.chains[:-1]
    visible_chains = [sample_feats.chains[-1]]

On a two-chain complex that is exactly "design the binder, hold the target". On VEGFA's
three-chain homodimer complex it designs the binder AND one copy of the target, holding
only the second copy, and the fixed-residue dict never mentions the third chain at all.

None of that errors. Eight sequences per candidate come out, they thread, they fold,
they score, and the numbers describe an experiment in which half the target was free to
change. `install/18` fixes the selection; this script is how you know it is in effect on
the data in front of you rather than in principle.

The same failure exists in the other direction. If the binder is not first - AlphaDesign
writes the target first - then "hold the last chain" holds the BINDER and redesigns the
101-residue target. `normalize_pdb_chains.py` and `cif_to_pdb.py` both put the binder at
chain A for that reason, and this check is what confirms they did.

------------------------------------------------------------------- what it asserts

  binder chain (the first)   must differ from the original      - otherwise MPNN did nothing
  every other chain          must be byte-identical by sequence - otherwise the target moved

Measured on real data rather than reasoned about:

    two chains   (AlphaDesign TrkA)      binder differs at 37-41 of 59 positions,  target same
    three chains (BoltzDesign1 VEGFA)    binder differs at 77-82 of 118 positions, B and C same
"""
from __future__ import annotations

import pathlib
import sys

THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V",
}


def sequences(path: pathlib.Path) -> dict:
    """chain id -> one-letter sequence, from the CA atoms in file order."""
    out: dict = {}
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("ATOM") and line[12:16].strip() == "CA":
            out.setdefault(line[21], []).append(
                THREE_TO_ONE.get(line[17:20].strip(), "X"))
    return {k: "".join(v) for k, v in out.items()}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[2])
        return 2

    original = pathlib.Path(sys.argv[1])
    threaded = pathlib.Path(sys.argv[2])
    orig = sequences(original)
    if len(orig) < 2:
        print(f"FATAL: {original.name} has {len(orig)} chain(s); expected at least 2")
        return 2

    print(f"  original {original.name}: "
          + "  ".join(f"{c}={len(s)}res" for c, s in sorted(orig.items())))

    files = sorted(threaded.glob("*.pdb"))
    if not files:
        print(f"FATAL: no *.pdb under {threaded}")
        return 2

    ok, empty, checked = True, 0, 0
    for f in files:
        if f.stat().st_size == 0:
            # A zero-byte file is what an upstream crash during pose.dump_pdb leaves
            # behind, and it is indistinguishable from a real one in any count of files.
            print(f"  {f.name:36s} ZERO BYTES - upstream crashed while writing this")
            empty += 1
            continue
        s = sequences(f)
        chains = sorted(s)
        if not chains:
            print(f"  {f.name:36s} no CA atoms")
            ok = False
            continue
        binder = chains[0]
        if binder not in orig:
            print(f"  {f.name:36s} chain {binder} is not in the original")
            ok = False
            continue
        diffs = sum(1 for a, b in zip(s[binder], orig[binder]) if a != b)
        detail = []
        for c in chains[1:]:
            same = c in orig and s[c] == orig[c]
            detail.append(f"{c}:{'same' if same else 'CHANGED'}")
            if not same:
                ok = False
        if diffs == 0:
            print(f"  {f.name:36s} binder {binder} IDENTICAL to the original - "
                  f"MPNN produced no change")
            ok = False
            continue
        checked += 1
        print(f"  {f.name:36s} binder {binder} differs at "
              f"{diffs}/{len(orig[binder])} positions   targets {' '.join(detail)}")

    print()
    if empty:
        print(f"  {empty} zero-byte file(s) - those candidates are under-sampled, and "
              f"nothing downstream will say so")
    if ok and checked:
        print(f"  VERDICT: binder redesigned in all {checked}, every target chain "
              f"untouched")
        return 0
    print("  VERDICT: do NOT score this. A target chain moved, or the binder did not.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
