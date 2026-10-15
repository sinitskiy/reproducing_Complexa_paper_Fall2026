#!/usr/bin/env python3
"""Relabel target chains so the designed binder always sorts first.

    python3 19_relabel_target_chains.py --check       # report, change nothing
    python3 19_relabel_target_chains.py --apply

Login node, no GPU. Writes relabelled copies of structures and rewrites the
BoltzDesign1 target configs that need them.

---------------------------------------------------------------------- the problem

BoltzDesign1 fails on IFNAR2 and succeeds on TrkA, and the only difference that
survives every other check is which letter the target chain has:

    TrkA    target=X  binder=A   ->  16 designs, scored
    IFNAR2  target=A  binder=B   ->  IndexError, dead in 62 s

    IndexError: index 42333 is out of bounds for axis 0 with size 42333
    boltz/src/boltz/data/feature/featurizer.py:342, construct_paired_msa
      res_type = msa[chain_id].residues[res_start + res_idx][0]

42333 is exactly 411 MSA sequences x 103 residues, so the index lands one past the end
of the array. The mechanism is not established - `msa` is a dict keyed by chain
(featurizer.py:177), not an order-sensitive list, so the obvious "the list is in the
wrong order" explanation is ruled out - and establishing it would mean instrumenting
upstream on GPU time to understand a bug we would route around regardless.

What IS established is an experiment. IFNAR2's structure was copied with chain A
renamed to X (coordinates byte-identical, verified by diffing the coordinate columns),
the config's pdb_target_ids/constraint_target set to X and binder_id to A, and nothing
else changed. It produced a 119-residue binder in eleven minutes. Same sequence, same
MSA, same hotspot residue numbers, same coordinates - different chain letter, different
outcome.

------------------------------------------------------------------- why relabelling

The first fix that came to mind was to make generate_target_configs.py hand the binder
an earlier letter. That cannot work:

    def pick_binder_chain(target_chains):
        for letter in string.ascii_uppercase:
            if letter not in target_chains:
                return letter

It already returns the first free letter. When the target occupies A there is no letter
before A to give the binder, so the binder necessarily sorts second. The target chains
are the thing that has to move.

So: any target whose chains would sort at or before the binder's gets a relabelled copy
of its structure, with chains mapped to the end of the alphabet, and a config pointing
at that copy. Coordinates are untouched - only column 22 of each ATOM/HETATM/TER line
changes - and the original files stay where they are.

--------------------------------------------------------------------- what it touches

Only BoltzDesign1's configs. BindCraft carries the chain inside its hotspot tokens and
AlphaDesign is not run on the affected targets for an unrelated reason (Finding 2), so
neither is affected, and relabelling their inputs would change what their hotspot
strings mean.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("/scratch") / (pathlib.Path.home().name) / "complexa_week5"
CONFIGS = ROOT / "baselines" / "boltzdesign1" / "target_configs"
# Late letters, so a relabelled target can never collide with a binder at A and the
# mapping is readable in a file name.
LATE = "XYZWVUTSRQ"


def chains_in(path: pathlib.Path) -> list[str]:
    seen = []
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith(("ATOM", "HETATM")) and len(line) > 21:
            c = line[21]
            if c not in seen:
                seen.append(c)
    return seen


def relabel(src: pathlib.Path, dst: pathlib.Path, mapping: dict) -> int:
    out, n = [], 0
    for line in src.read_text(errors="replace").splitlines():
        if line.startswith(("ATOM", "HETATM", "TER")) and len(line) > 21 \
                and line[21] in mapping:
            out.append(line[:21] + mapping[line[21]] + line[22:])
            n += 1
        else:
            out.append(line)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out) + "\n")
    return n


def coords_identical(a: pathlib.Path, b: pathlib.Path) -> bool:
    """Columns 31-54 are x/y/z. Relabelling must not touch a single one of them."""
    def cols(p):
        return [l[30:54] for l in p.read_text(errors="replace").splitlines()
                if l.startswith("ATOM")]
    return cols(a) == cols(b)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    if not CONFIGS.is_dir():
        print(f"FATAL: {CONFIGS} not found")
        return 2

    todo, fine = [], []
    for cfg_path in sorted(CONFIGS.glob("*.json")):
        if cfg_path.stem.endswith("chainX"):          # an earlier manual experiment
            continue
        cfg = json.loads(cfg_path.read_text())
        binder = cfg.get("binder_id", "")
        targets = [c for c in cfg.get("pdb_target_ids", "").split(",") if c]
        if not binder or not targets:
            continue
        if all(t > binder for t in targets):
            fine.append((cfg_path.stem, binder, targets))
        else:
            todo.append((cfg_path, cfg, binder, targets))

    print(f"  {len(fine)} target(s) already sort binder-first:")
    for name, b, ts in fine:
        print(f"    {name:16s} binder={b}  target={','.join(ts)}")
    print(f"  {len(todo)} target(s) need relabelling:")
    for cfg_path, cfg, b, ts in todo:
        print(f"    {cfg_path.stem:16s} binder={b}  target={','.join(ts)}"
              f"   <- target sorts at or before the binder")

    if not todo:
        print("\n  nothing to do.")
        return 0
    if args.check:
        print("\n  --check: nothing written.")
        return 0

    rc = 0
    for cfg_path, cfg, binder, targets in todo:
        name = cfg_path.stem
        src = pathlib.Path(cfg["pdb_path"])
        if not src.is_file():
            print(f"\n  {name}: FATAL, {src} missing")
            rc = 1
            continue

        present = chains_in(src)
        missing = [t for t in targets if t not in present]
        if missing:
            print(f"\n  {name}: FATAL, config names chains {missing} that the "
                  f"structure does not have (it has {present})")
            rc = 1
            continue

        mapping = {}
        for k, t in enumerate(targets):
            if k >= len(LATE):
                print(f"\n  {name}: FATAL, more target chains than late letters")
                rc = 1
                break
            mapping[t] = LATE[k]
        if len(mapping) != len(targets):
            continue

        dst = src.with_name(f"{src.stem}_relabelled{src.suffix}")
        n = relabel(src, dst, mapping)
        if not coords_identical(src, dst):
            print(f"\n  {name}: FATAL, coordinates changed during relabelling - "
                  f"refusing to use {dst}")
            dst.unlink(missing_ok=True)
            rc = 1
            continue

        new_targets = [mapping[t] for t in targets]
        old_constraint = cfg.get("constraint_target", "")
        cfg["pdb_path"] = str(dst)
        cfg["pdb_target_ids"] = ",".join(new_targets)
        cfg["binder_id"] = "A"
        if old_constraint in mapping:
            cfg["constraint_target"] = mapping[old_constraint]

        backup = cfg_path.with_suffix(".json.orig")
        if not backup.exists():
            shutil.copy2(cfg_path, backup)
        cfg_path.write_text(json.dumps(cfg, indent=4) + "\n", encoding="utf-8")

        print(f"\n  {name}:")
        print(f"    structure  {src.name} -> {dst.name}  ({n} lines relabelled, "
              f"coordinates identical)")
        print(f"    chains     {','.join(targets)} -> {','.join(new_targets)}")
        print(f"    binder_id  {binder} -> A")
        if old_constraint in mapping:
            print(f"    constraint {old_constraint} -> {mapping[old_constraint]}")
        print(f"    config backed up to {backup.name}")

    if rc == 0:
        print("\n  Carry this with any affected target's numbers: the structure is the")
        print("  bundled construct with its chain identifiers renamed and coordinates")
        print("  untouched, because BoltzDesign1 fails when a target chain sorts before")
        print("  the binder. Originals and .orig configs are kept beside the copies.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
