#!/usr/bin/env python3
"""
check_silent_zeros.py — subtasks7 §2.3, Type 1 error detection

Catches the exact failure shape documented twice in findings/ERROR_REGISTER.md:
  1.1 BindCraft: explorer_board.sh / 30_score_designs.sbatch globbed two directory
      levels too shallow, so 95 real trajectory structures were reported as zero
      for two days. (That bug lived on /scratch, raw job output -- not reproducible
      from this repo, since only curated summaries are committed here.)
  1.2 pair_summary.csv: 5 of 15 (target, method) pairs marked status=no_results /
      n_candidates=0, while curves/*.csv shows real unique_successes data for
      some of those same pairs.

Cross-check source: curves/{self,mpnn}/successes_vs_gpuh_<target>.csv, keyed by
(target, method_key). This repo does not commit raw per-job output directories
(they live on /scratch per findings/ERROR_REGISTER.md 5.3), so a filesystem
cross-check against raw artifacts is not possible from a checkout of this repo
alone -- only the curves-vs-pair_summary cross-check is. This script says so
explicitly rather than silently finding nothing and reporting "no errors".

Usage:
    python3 check_silent_zeros.py <run_dir>

Exit code 0 = no mismatches found. Exit code 1 = at least one mismatch found.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys


def load_pair_summary(run_dir: pathlib.Path) -> list[dict]:
    path = run_dir / "pair_summary.csv"
    if not path.is_file():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


def load_curve_claims(run_dir: pathlib.Path) -> dict[tuple[str, str], int]:
    """
    Read unique-success counts from curves/<category>/successes_vs_gpuh_<target>.csv,
    keyed by (target, method_key). Takes the MAX unique_successes seen for that pair
    across all rows (the curve is cumulative over GPU-hours, so the max is the
    pair's final reported count), and across both self/ and mpnn/ categories.
    """
    claims: dict[tuple[str, str], int] = {}
    curves_dir = run_dir / "curves"
    if not curves_dir.is_dir():
        return claims

    csv_paths = sorted(curves_dir.glob("*/successes_vs_gpuh_*.csv"))
    for csv_path in csv_paths:
        with csv_path.open() as f:
            reader = csv.DictReader(f)
            for row in reader:
                target = row.get("target", "").strip()
                method = row.get("method_key", "").strip()
                if not target or not method:
                    continue
                try:
                    val = int(float(row.get("unique_successes", "0")))
                except (ValueError, TypeError):
                    continue
                key = (target, method)
                claims[key] = max(claims.get(key, 0), val)
    return claims


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    run_dir = pathlib.Path(sys.argv[1]).resolve()
    if not run_dir.is_dir():
        print(f"FATAL: {run_dir} is not a directory")
        return 2

    print(f"=== Type 1 silent-zero check: {run_dir} ===\n")

    pair_rows = load_pair_summary(run_dir)
    curve_claims = load_curve_claims(run_dir)

    if not pair_rows:
        print("No pair_summary.csv found -- nothing to cross-check against curves/.")
        return 0

    has_curves = (run_dir / "curves").is_dir()
    print(f"pair_summary.csv rows: {len(pair_rows)}")
    print(f"curves/ present: {has_curves}, (target,method) pairs with curve data: {len(curve_claims)}")
    print("Note: raw per-job output directories are not committed to this repo")
    print("(they live on /scratch per findings/ERROR_REGISTER.md 5.3), so this")
    print("check can only cross-reference pair_summary.csv against curves/*.csv,")
    print("not against raw filesystem artifacts.\n")

    flagged = []
    for row in pair_rows:
        target = row.get("target", "").strip()
        method = row.get("method", "").strip()
        status = row.get("status", "").strip()
        try:
            n_candidates = int(float(row.get("n_candidates", "0") or "0"))
        except ValueError:
            n_candidates = 0

        claims_zero = (status == "no_results") or (n_candidates == 0)
        if not claims_zero:
            continue

        curve_val = curve_claims.get((target, method))
        if curve_val is not None and curve_val > 0:
            flagged.append({
                "target": target,
                "method": method,
                "pair_summary_says": f"status={status!r}, n_candidates={n_candidates}",
                "contradicted_by": f"curves/*.csv shows unique_successes={curve_val} for this (target, method) pair",
            })

    if not flagged:
        print("No contradictions found between pair_summary.csv and curves/*.csv.")
        print("(This does not rule out errors in raw per-job output on /scratch,")
        print(" which this check cannot see from a repo checkout alone.)")
        return 0

    print(f"FLAGGED: {len(flagged)} pair(s) where pair_summary.csv claims no results,")
    print("but curves/*.csv shows real data for the same pair:\n")
    for f in flagged:
        print(f"  target={f['target']!r} method={f['method']!r}")
        print(f"    pair_summary.csv: {f['pair_summary_says']}")
        print(f"    curves/*.csv:     {f['contradicted_by']}")
        print()

    out_path = run_dir / "SILENT_ZERO_CHECK.json"
    out_path.write_text(json.dumps(flagged, indent=2))
    print(f"Written to {out_path}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
