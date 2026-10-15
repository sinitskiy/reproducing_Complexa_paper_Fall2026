#!/usr/bin/env python3
"""Flatten BoltzDesign1's deeply nested output into short, readable paths for the repo.

    python3 flatten_results.py TrkA IFNAR2 VEGFA        # one or more targets
    python3 flatten_results.py --all                    # every target with results

Two reasons this exists.

  1. boltz writes paths like
       designs/design_01/protein_TrkA_0/results_final/boltz_results_TrkA_results_itr1_length59/
       predictions/TrkA_results_itr1_length59/TrkA_results_itr1_length59_model_0.cif
     about 180 characters. Added to a local prefix that exceeds Windows' 260-character
     limit, and tar silently drops the files on extraction - which it did, once.
  2. Those auto-generated names tell a reader nothing. `complex.cif` and `apo.cif` say
     which is which.

Animation GIFs and loss PNGs are deliberately not copied. On TrkA they were 140 of the
152 MB, and they are visualisation rather than evidence: R8 asks for the files a count
rests on - structures, confidences, metrics - and that part is 3 MB.

Generalised from a TrkA-only version on 2026-10-15, when IFNAR2 and VEGFA finally had
results of their own. The original had both paths hardcoded.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("/scratch") / pathlib.Path.home().name / "complexa_week5"

# Original -> flat name. The cif/json/npz files have identical names under
# results_final and results_final_apo and are told apart only by the parent directory.
PICK = [("results_final", "*_model_0.cif", "complex.cif"),
        ("results_final", "confidence_*.json", "complex_confidence.json"),
        ("results_final", "pae_*.npz", "complex_pae.npz"),
        ("results_final", "plddt_*.npz", "complex_plddt.npz"),
        ("results_final_apo", "*_model_0.cif", "apo.cif"),
        ("results_final_apo", "confidence_*.json", "apo_confidence.json"),
        ("results_final_apo", "pae_*.npz", "apo_pae.npz")]


def flatten(target: str) -> int:
    src = ROOT / "results" / target / "boltzdesign1"
    dst = ROOT / "push_staging" / target / "boltzdesign1"
    if not (src / "designs").is_dir():
        print(f"  {target}: no designs/ under {src} - nothing to flatten")
        return 0

    # Remove only what THIS script creates. An earlier version did
    # `shutil.rmtree(dst)` unconditionally, and on 2026-10-15 that destroyed TrkA's
    # entire scoring output - 16 + 128 scorefile rows, 128 threaded structures, the
    # clustering summary and the archived CPU run - because 30_score_designs.sbatch
    # writes pdb/ and scored/ into this same directory when it prefers the staged
    # short-path copy. Two scripts disagreed about who owns the directory, and the
    # one that deletes won.
    #
    # Cost: 45 minutes of GPU to re-score. The generation output under results/ was
    # untouched, so nothing was unrecoverable - but that was luck, not design.
    OURS = {"metrics_all_designs.csv", "provenance.json", "spend.txt"}
    if dst.exists():
        kept = []
        for child in sorted(dst.iterdir()):
            if child.name.startswith("design_") or child.name in OURS                     or child.name.startswith("sacct_"):
                shutil.rmtree(child) if child.is_dir() else child.unlink()
            else:
                kept.append(child.name)
        if kept:
            print(f"  {target}: keeping {len(kept)} item(s) this script did not create: "
                  f"{', '.join(kept)}")
    dst.mkdir(parents=True, exist_ok=True)

    # spend.txt and sacct_*.txt are re-copied below, which is why they are in OURS
    for name in ("spend.txt",):
        if (src / name).is_file():
            shutil.copy2(src / name, dst / name)
    for f in src.glob("sacct_*.txt"):
        shutil.copy2(f, dst / f.name)

    manifest, merged, short = [], [], []
    designs = sorted(src.glob("designs/design_*"))
    for d in designs:
        out = dst / d.name
        out.mkdir()
        entry = {"design": d.name}

        for sub, pattern, newname in PICK:
            hits = sorted(d.glob(f"*/{sub}/**/{pattern}"))
            if hits:
                shutil.copy2(hits[0], out / newname)
                entry.setdefault("sources", {})[newname] = str(hits[0].relative_to(src))

        for fname, pattern in (("config.yaml", "*/results_final/config.yaml"),
                               ("rmsd_results.csv", "*/results_final/rmsd_results.csv")):
            hits = sorted(d.glob(pattern))
            if hits:
                shutil.copy2(hits[0], out / fname)

        rm = out / "rmsd_results.csv"
        if rm.is_file():
            with rm.open(encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    row["design"] = d.name
                    merged.append(row)
                    entry["length"] = row.get("length")
                    entry["complex_plddt"] = row.get("complex_plddt")

        # A design missing its complex is worth naming, not counting. An empty or absent
        # complex.cif downstream looks exactly like a design that was never made.
        n = len(list(out.iterdir()))
        c = out / "complex.cif"
        if not c.is_file() or c.stat().st_size == 0:
            short.append(d.name)
            print(f"  {target}/{d.name}: {n} files  COMPLEX MISSING OR EMPTY")
        else:
            print(f"  {target}/{d.name}: {n} files")
        manifest.append(entry)

    if merged:
        cols = ["design"] + [c for c in merged[0] if c != "design"]
        with (dst / "metrics_all_designs.csv").open("w", encoding="utf-8",
                                                    newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore",
                               lineterminator="\n")
            w.writeheader()
            w.writerows(merged)
        print(f"  {target}: metrics_all_designs.csv, {len(merged)} rows")

    with (dst / "provenance.json").open("w", encoding="utf-8", newline="") as fh:
        json.dump({"target": target,
                   "source_dir": str(src),
                   "designs_found": len(designs),
                   "designs_missing_complex": short,
                   "note": "animation GIFs and loss PNGs intentionally not copied; on "
                           "TrkA they were 140 of 152 MB and are visualisation, not "
                           "evidence",
                   "designs": manifest}, fh, indent=2)
        fh.write("\n")

    total = sum(f.stat().st_size for f in dst.rglob("*") if f.is_file())
    n = sum(1 for f in dst.rglob("*") if f.is_file())
    print(f"  {target}: {len(designs)} designs, {n} files, {total/1048576:.2f} MB "
          f"-> {dst}")
    if short:
        print(f"  {target}: {len(short)} design(s) with no usable complex: "
              f"{', '.join(short)}")
    return 1 if short else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--all", action="store_true",
                    help="every directory under results/ that has boltzdesign1/designs")
    args = ap.parse_args()

    targets = args.targets
    if args.all:
        targets = sorted(p.parent.parent.name
                         for p in (ROOT / "results").glob("*/boltzdesign1/designs"))
        print(f"  --all found: {', '.join(targets) or '(none)'}")
    if not targets:
        ap.error("name at least one target, or pass --all")

    rc = 0
    for t in targets:
        rc |= flatten(t)
        print()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
