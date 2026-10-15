#!/usr/bin/env python3
"""Repoint every baseline target config at a real structures directory.

All 57 configs (19 targets x 3 tools) in
`runs/2026-09-29-sonnet5-xhigh-v2/baselines/*/target_configs/` carry an absolute
path under `/Users/toniyaduraj/re do capstone/`, which is a laptop that is not the
cluster. Nothing else in those configs is wrong: the chain IDs, hotspot residues,
binder length ranges and per-tool flags were all derived from `targets/targets.yaml`
and verified against each tool's real schema in week 3. Only the directory prefix
is stale.

So this rewrites exactly one field per file and leaves everything else byte-identical.
The basename is preserved and checked against the structures directory, so a config
can only ever be pointed at a file that is actually there.

The three tools name the field differently:

    bindcraft     starting_pdb
    boltzdesign1  pdb_path
    alphadesign   pdb

Rerunning each tool's own `generate_target_configs.py` on the cluster achieves the
same result, because that script resolves paths relative to itself. This exists
because it needs no PyYAML, touches one field, and prints a diff you can read.

Usage:
    python fix_target_config_paths.py --structures-root /scratch/$USER/complexa/targets/structures/proteina_complexa_bundled
    python fix_target_config_paths.py --structures-root ... --baselines-root ... --dry-run
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

PATH_FIELD = {
    "bindcraft": "starting_pdb",
    "boltzdesign1": "pdb_path",
    "alphadesign": "pdb",
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--structures-root", required=True,
                    help="absolute path of the directory holding the bundled .pdb files")
    ap.add_argument("--baselines-root", default=".",
                    help="directory containing bindcraft/ boltzdesign1/ alphadesign/")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would change, write nothing")
    args = ap.parse_args()

    structures = pathlib.Path(args.structures_root)
    baselines = pathlib.Path(args.baselines_root)

    # Only trust the directory listing if we can actually see it. On the cluster we
    # can; when preparing the patch off-cluster, fall back to the committed manifest
    # so the basename check still happens rather than being silently skipped.
    if structures.is_dir():
        present = {p.name for p in structures.iterdir() if p.suffix in {".pdb", ".cif"}}
        source = f"directory listing of {structures}"
    else:
        manifest = baselines / "upstream" / "bundled_structures.txt"
        if not manifest.is_file():
            print(f"FATAL: {structures} is not a directory and {manifest} is missing, "
                  "so the basename check cannot run. Refusing to rewrite blind.")
            return 2
        present = set(manifest.read_text(encoding="utf-8").split())
        source = f"committed manifest {manifest.name} ({structures} not visible here)"
    print(f"Structure names checked against: {source}")
    print(f"  {len(present)} structure files known\n")

    changed = unchanged = 0
    problems: list[str] = []

    for tool, field in PATH_FIELD.items():
        config_dir = baselines / "upstream" / tool / "target_configs"
        if not config_dir.is_dir():
            config_dir = baselines / tool / "target_configs"
        if not config_dir.is_dir():
            problems.append(f"{tool}: no target_configs directory under {baselines}")
            continue

        configs = sorted(config_dir.glob("*.json"))
        print(f"=== {tool}  ({field})  {len(configs)} configs ===")
        for path in configs:
            raw = path.read_text(encoding="utf-8")
            cfg = json.loads(raw)
            if field not in cfg:
                problems.append(f"{tool}/{path.name}: no '{field}' field")
                continue

            old = str(cfg[field])
            basename = old.replace("\\", "/").rsplit("/", 1)[-1]
            if basename not in present:
                problems.append(
                    f"{tool}/{path.name}: references {basename}, which is not among "
                    "the known structure files")
                continue

            new = str(structures / basename).replace("\\", "/")
            if new == old:
                unchanged += 1
                continue

            cfg[field] = new
            changed += 1
            if not args.dry_run:
                # Match the upstream generator's formatting so the diff stays to one line.
                # open() rather than Path.write_text(newline=...): the newline kwarg
                # only exists from Python 3.10, and Explorer's system python3 is older.
                with path.open("w", encoding="utf-8", newline="") as fh:
                    fh.write(json.dumps(cfg, indent=4) + "\n")
            print(f"  {path.stem:<18} {basename}")

    print(f"\n{'Would rewrite' if args.dry_run else 'Rewrote'} {changed} configs; "
          f"{unchanged} already correct.")

    if problems:
        print(f"\n{len(problems)} problems — nothing above was wrong, but these need a look:")
        for p in problems:
            print(f"  - {p}")
        return 1

    if not args.dry_run and changed:
        # Read back and confirm every path now resolves to a known basename.
        bad = []
        for tool, field in PATH_FIELD.items():
            for d in [baselines / "upstream" / tool / "target_configs",
                      baselines / tool / "target_configs"]:
                if not d.is_dir():
                    continue
                for path in sorted(d.glob("*.json")):
                    cfg = json.loads(path.read_text(encoding="utf-8"))
                    value = str(cfg.get(field, ""))
                    if not value.startswith(str(structures).replace("\\", "/")):
                        bad.append(f"{tool}/{path.name}: {value}")
                    elif value.rsplit("/", 1)[-1] not in present:
                        bad.append(f"{tool}/{path.name}: unknown basename")
                break
        print(f"Read-back check: {'all paths correct' if not bad else f'{len(bad)} still wrong'}")
        for b in bad:
            print(f"  - {b}")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
