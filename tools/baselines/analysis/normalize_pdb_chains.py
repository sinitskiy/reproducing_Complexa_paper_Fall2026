#!/usr/bin/env python3
"""Relabel a design complex so the binder is chain A and the target is chain B.

The three generators do not agree on chain order, and the disagreement is silent:

    BoltzDesign1   binder first   (cif_to_pdb.py already normalises this)
    AlphaDesign    TARGET first   - verified on result_0.pdb, 2026-10-15:
                                    chain A 101 residues, chain B 85 residues,
                                    where 101 is TrkA and 85 is the binder
    BindCraft      not yet measured

That matters because `30_score_designs.sbatch` passes `--chain_list "B"` to
ProteinMPNN's assign_fixed_chains, meaning "hold B fixed, redesign everything else".
Run on an AlphaDesign output as written, that redesigns the 101-residue TARGET and
holds the binder fixed - the exact inverse of the intended experiment. It would not
error. It would produce a full set of plausible-looking sequences and metrics for a
question nobody asked.

So the binder is identified by evidence rather than by position: whichever chain
matches the known target sequence IS the target, and the other one is the binder.
A length tie-break is deliberately not offered - the whole point is not to guess.

Usage:
    python3 normalize_pdb_chains.py --target <target.pdb> --batch <dir>  [--out <dir>]
    python3 normalize_pdb_chains.py --target <target.pdb> in.pdb out.pdb
"""
from __future__ import annotations

import argparse
import pathlib
import sys

THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V",
}


def read_chains(path: pathlib.Path) -> dict[str, list[str]]:
    """chain id -> its ATOM lines, in file order."""
    chains: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith(("ATOM", "HETATM")) and len(line) > 21:
            chains.setdefault(line[21], []).append(line)
    return chains


def chain_sequence(lines: list[str]) -> str:
    """One letter per residue, from the CA atoms, in order."""
    return "".join(THREE_TO_ONE.get(l[17:20].strip(), "X")
                   for l in lines if l[12:16].strip() == "CA")


def identity(a: str, b: str) -> float:
    """Fraction of identical positions over the shorter sequence, ungapped.

    Ungapped is enough here and more honest than a local alignment would be: the
    target chain in a design complex is the same construct, same length, same order
    as the target file. Anything that needs an alignment to look like the target is
    not the target, and should fail the threshold rather than be rescued by one.
    """
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    return sum(1 for i in range(n) if a[i] == b[i]) / n


def normalize(src: pathlib.Path, dst: pathlib.Path, target_seq: str,
              min_identity: float = 0.90) -> dict:
    chains = read_chains(src)
    if len(chains) != 2:
        raise ValueError(f"{src.name}: expected 2 chains, found {sorted(chains)}")

    scored = {cid: identity(chain_sequence(lines), target_seq)
              for cid, lines in chains.items()}
    target_cid = max(scored, key=scored.get)
    binder_cid = next(c for c in chains if c != target_cid)

    if scored[target_cid] < min_identity:
        raise ValueError(
            f"{src.name}: no chain matches the target (best {scored[target_cid]:.2f} "
            f"< {min_identity}). Chains: "
            + ", ".join(f"{c}={len(chain_sequence(l))}res/{scored[c]:.2f}"
                        for c, l in chains.items())
            + ". Refusing to guess which one is the binder.")
    if scored[binder_cid] >= min_identity:
        raise ValueError(
            f"{src.name}: BOTH chains match the target "
            f"({scored[target_cid]:.2f}, {scored[binder_cid]:.2f}) - this looks like a "
            f"homodimer target, and which copy the binder sits on cannot be read off "
            f"the structure. Same class of problem as AlphaDesign on VEGFA.")

    out, serial = [], 0
    for new_id, src_cid in (("A", binder_cid), ("B", target_cid)):
        for line in chains[src_cid]:
            serial += 1
            out.append(f"{line[:6]}{serial:>5}{line[11:21]}{new_id}{line[22:]}")
        out.append("TER")
    out.append("END")

    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out) + "\n")

    return {"binder_chain_was": binder_cid, "target_chain_was": target_cid,
            "binder_res": len(chain_sequence(chains[binder_cid])),
            "target_res": len(chain_sequence(chains[target_cid])),
            "target_identity": scored[target_cid], "atoms": serial}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="the target construct pdb")
    ap.add_argument("--batch", help="directory of result_*.pdb / *.pdb to convert")
    ap.add_argument("--out", help="output directory for --batch (default <batch>/pdb)")
    ap.add_argument("--min-identity", type=float, default=0.90)
    ap.add_argument("inp", nargs="?")
    ap.add_argument("outp", nargs="?")
    args = ap.parse_args()

    target_path = pathlib.Path(args.target)
    tchains = read_chains(target_path)
    if len(tchains) != 1:
        print(f"note: target {target_path.name} has chains {sorted(tchains)}; "
              f"using the longest")
    target_seq = max((chain_sequence(l) for l in tchains.values()), key=len)
    print(f"target: {target_path.name}, {len(target_seq)} residues")

    if args.batch:
        root = pathlib.Path(args.batch)
        srcs = sorted(p for p in root.glob("*.pdb")
                      if not p.name.startswith("current"))
        if not srcs:
            print(f"no *.pdb under {root}")
            return 1
        outdir = pathlib.Path(args.out) if args.out else root / "pdb"
        bad = 0
        for src in srcs:
            try:
                info = normalize(src, outdir / src.name, target_seq, args.min_identity)
                print(f"  {src.name}: binder was chain {info['binder_chain_was']} "
                      f"({info['binder_res']} res) -> A, target was "
                      f"{info['target_chain_was']} ({info['target_res']} res, "
                      f"id {info['target_identity']:.2f}) -> B")
            except Exception as exc:                      # noqa: BLE001
                print(f"  {src.name}: FAILED - {exc}")
                bad += 1
        print(f"\n{len(srcs) - bad}/{len(srcs)} normalised -> {outdir}")
        return 1 if bad else 0

    if not (args.inp and args.outp):
        ap.error("give <in.pdb> <out.pdb>, or --batch <dir>")
    info = normalize(pathlib.Path(args.inp), pathlib.Path(args.outp),
                     target_seq, args.min_identity)
    print(f"  binder was chain {info['binder_chain_was']} -> A, "
          f"target was {info['target_chain_was']} -> B, {info['atoms']} atoms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
