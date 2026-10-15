#!/usr/bin/env python3
"""Convert BoltzDesign1's output mmCIF to PDB, binder first, for the AF2 evaluator.

`dl_binder_design`'s `af2_initial_guess/predict.py` takes a directory of PDB files and
expects the binder to be the first chain, so this writes the binder first and renames it
to A, then every other chain after it as B, C, D... regardless of what the source called
them.

Any number of target chains, not two. VEGFA is a homodimer and its complexes come out as
three chains - binder plus two identical copies of the target - and an earlier version
of this script silently kept only the first of them. That produced a well-formed PDB of
the binder and half the target, which folds and scores without complaint and describes a
complex the generator never built.

Written against the real field list in a Boltz `_atom_site` loop, read from a produced
file on 2026-10-14 rather than assumed:

    0 group_PDB  1 id  2 type_symbol  3 label_atom_id  4 label_alt_id
    5 label_comp_id  6 label_seq_id  7 auth_seq_id  8 pdbx_PDB_ins_code
    9 label_asym_id  10 Cartn_x  11 Cartn_y  12 Cartn_z  13 occupancy
    14 label_entity_id  15 auth_asym_id  16 auth_comp_id  17 B_iso_or_equiv
    18 pdbx_PDB_model_num

Fields are looked up by name, not by position, so a changed column order is caught
rather than silently mis-parsed.

No gemmi or biopython: this runs before the evaluator environment exists, and the
conversion is a fixed-width reformat of one table.

Usage:
    python3 cif_to_pdb.py <in.cif> <out.pdb> [--binder-chain A] [--target-chain B]
    python3 cif_to_pdb.py --batch <results_dir>      # both layouts, see main()
"""
from __future__ import annotations

import argparse
import pathlib
import sys

NEEDED = ["group_PDB", "label_atom_id", "label_comp_id", "label_seq_id",
          "label_asym_id", "Cartn_x", "Cartn_y", "Cartn_z", "occupancy",
          "B_iso_or_equiv", "type_symbol"]


def parse_atom_site(text: str):
    """Yield one dict per atom row of the _atom_site loop."""
    lines = text.splitlines()
    header_idx = [i for i, l in enumerate(lines) if l.startswith("_atom_site.")]
    if not header_idx:
        raise ValueError("no _atom_site loop found")
    fields = [lines[i].strip().split(".", 1)[1] for i in header_idx]
    missing = [f for f in NEEDED if f not in fields]
    if missing:
        raise ValueError(f"_atom_site is missing {missing}; column layout changed")
    idx = {f: fields.index(f) for f in fields}

    for line in lines[header_idx[-1] + 1:]:
        if not line.strip() or line.startswith(("#", "loop_", "_")):
            break
        parts = line.split()
        if len(parts) < len(fields):
            continue
        yield {f: parts[i] for f, i in idx.items()}


def to_pdb(cif_path: pathlib.Path, pdb_path: pathlib.Path,
           binder_chain: str, target_chain: str) -> dict:
    rows = list(parse_atom_site(cif_path.read_text(encoding="utf-8")))
    if not rows:
        raise ValueError(f"{cif_path}: no atom rows")

    chains = {}
    for r in rows:
        chains.setdefault(r["label_asym_id"], []).append(r)
    if binder_chain not in chains:
        raise ValueError(f"{cif_path}: no binder chain {binder_chain}; "
                         f"found {sorted(chains)}")

    # EVERY chain that is not the binder is a target chain, however many there are.
    #
    # The first version took exactly two, binder_chain and target_chain, and dropped
    # anything else WITHOUT SAYING SO. VEGFA's first BoltzDesign1 design is three
    # chains - A 118 res (binder), B and C 94 res each and byte-identical, because
    # VEGFA is a homodimer - so that version would have written a PDB containing the
    # binder and half the target, folded it, scored it, and produced correct-looking
    # ipAE for a complex that is not the one the generator built. The interface in
    # question spans the dimer.
    #
    # Targets keep their file order and are lettered B, C, D... after the binder's A.
    others = [c for c in chains if c != binder_chain]
    if target_chain in others:                       # keep the named one first
        others = [target_chain] + [c for c in others if c != target_chain]
    if not others:
        raise ValueError(f"{cif_path}: only one chain ({binder_chain}); nothing to bind")

    out, serial = [], 0
    # Binder first and relabelled A, targets after it. predict.py keys "binder" off
    # chain order, so getting this wrong silently scores the wrong chain.
    letters = "BCDEFGHIJKLMNOPQRSTUVWXYZ"
    plan = [("A", binder_chain)] + [(letters[k], c) for k, c in enumerate(others)]
    for new_id, src in plan:
        for r in chains[src]:
            serial += 1
            name = r["label_atom_id"].strip('"')
            # PDB atom-name column is quirky: one-letter elements are indented by one.
            atom = f" {name:<3}" if len(name) < 4 else name
            out.append(
                "ATOM  {serial:>5} {atom:<4}{alt:1}{res:>3} {ch:1}{seq:>4}{icode:1}   "
                "{x:>8.3f}{y:>8.3f}{z:>8.3f}{occ:>6.2f}{b:>6.2f}          {el:>2}".format(
                    serial=serial, atom=atom, alt=" ", res=r["label_comp_id"][:3],
                    ch=new_id, seq=int(r["label_seq_id"]), icode=" ",
                    x=float(r["Cartn_x"]), y=float(r["Cartn_y"]), z=float(r["Cartn_z"]),
                    occ=float(r["occupancy"]), b=float(r["B_iso_or_equiv"]),
                    el=r["type_symbol"]))
        out.append("TER")
    out.append("END")

    pdb_path.parent.mkdir(parents=True, exist_ok=True)
    with pdb_path.open("w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out) + "\n")

    return {"binder_residues": len({r["label_seq_id"] for r in chains[binder_chain]}),
            "target_residues": sum(len({r["label_seq_id"] for r in chains[c]})
                                   for c in others),
            "target_chains": len(others),
            "atoms": serial}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("inp", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--batch", help="results dir holding design_*/complex.cif")
    ap.add_argument("--binder-chain", default="A")
    ap.add_argument("--target-chain", default="B")
    # Added 2026-10-15. With --batch the output used to land in
    # <batch>/pdb unconditionally, which put gigabytes of converted
    # structures inside push_staging/ - the directory flatten_results.py owns
    # and prunes. Two scripts writing one directory is how 45 minutes of GPU
    # got deleted. --out lets the caller keep them apart; the default is the
    # old path, so nothing that does not pass it changes.
    # --out-dir, NOT --out: there is already a positional `out`, and two actions
    # sharing a dest is silently destructive. argparse processes the nargs="?"
    # positional even when no positional was given, and writing its default None
    # overwrites whatever --out had put there. Measured 2026-10-15: score_TrkA_bd
    # passed --out and the converter wrote to the default path anyway, with no error
    # and a cheerful "16/16 converted" naming the wrong directory. The sbatch's own
    # "[ -d $PDBDIR ] || exit 20" is what caught it.
    ap.add_argument("--out-dir", dest="outdir",
                    help="where to write pdb/ (default: <batch>/pdb)")
    args = ap.parse_args()

    if args.batch:
        root = pathlib.Path(args.batch)
        # Two layouts, because the designs exist in two places on this cluster and
        # neither is wrong. flatten_results.py writes design_NN/complex.cif with short
        # names (BoltzDesign1's own paths run ~180 characters and get silently dropped
        # when a tarball is unpacked on Windows). The raw tree is what the run actually
        # produced. Preferring the flat copy and falling back keeps scoring working
        # whether or not anyone has staged a push.
        #
        # results_final is the HOLO complex. results_final_apo is the binder predicted
        # alone, which is BoltzDesign1's own self-consistency check and has no interface
        # - scoring it would produce an ipAE for a complex that does not exist. pathlib
        # matches whole path components, so "results_final" does not match
        # "results_final_apo", and that is load-bearing rather than incidental.
        designs = sorted(root.glob("design_*/complex.cif"))
        layout = "flattened (design_NN/complex.cif)"
        if not designs:
            designs = sorted(root.glob("designs/design_*/*/results_final/**/*_model_0.cif"))
            layout = "raw boltz tree (designs/design_NN/.../results_final/)"
        if not designs:
            print(f"no designs under {root}. Looked for:")
            print("  design_*/complex.cif")
            print("  designs/design_*/*/results_final/**/*_model_0.cif")
            return 1
        print(f"layout: {layout}, {len(designs)} designs")
        outdir = pathlib.Path(args.outdir) if args.outdir else root / "pdb"
        outdir.mkdir(parents=True, exist_ok=True)
        print(f"output: {outdir}")
        bad = 0
        for cif in designs:
            # In the flat layout the design name is the parent; in the raw tree the
            # parent is a boltz-generated prediction directory, so walk up to the
            # design_NN component instead of trusting depth.
            name = next((q.name for q in cif.parents if q.name.startswith("design_")),
                        cif.parent.name)
            try:
                info = to_pdb(cif, outdir / f"{name}.pdb",
                              args.binder_chain, args.target_chain)
                extra = (f" across {info['target_chains']} chains"
                         if info["target_chains"] > 1 else "")
                print(f"  {name}: binder {info['binder_residues']} res, "
                      f"target {info['target_residues']} res{extra}, "
                      f"{info['atoms']} atoms")
            except Exception as exc:                      # noqa: BLE001
                print(f"  {name}: FAILED - {exc}")
                bad += 1
        print(f"\n{len(designs) - bad}/{len(designs)} converted -> {outdir}")
        return 1 if bad else 0

    if not (args.inp and args.out):
        ap.error("give <in.cif> <out.pdb>, or --batch <dir>")
    info = to_pdb(pathlib.Path(args.inp), pathlib.Path(args.out),
                  args.binder_chain, args.target_chain)
    print(f"  binder {info['binder_residues']} res, target {info['target_residues']} res "
          f"across {info['target_chains']} chain(s), {info['atoms']} atoms -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
