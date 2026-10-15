#!/usr/bin/env python3
"""Lift week 4's Complexa curves for TrkA, IFNAR2 and VEGFA into a merge table.

Subtasks 1.1-1.3 say the five search curves for these three targets already exist,
so only the three baselines need running on them. This turns that sentence into
files: one per-target table with the Complexa arm filled in and the baseline rows
empty, plus the checkpoint grid the protocol's success-vs-budget curve needs.

Reading it off `curve_points_corrected.csv` rather than recomputing is deliberate:
that is the file week 4's own numbers were read from, so the comparison inherits the
same quantity. Note what that implies - the clustering that produced
`cum_unique_successes` cannot be re-derived from this repository, because neither
the cluster membership table nor any structure was archived. Subtask 2.2 (R8) is
why that changes from week 5 on; until then these counts are upper bounds under the
rule registered in CLUSTERING_PREREGISTRATION.md, not exact values.

Inputs (from runs/2026-10-07-opus5/01-agentic-full-run/workspace/analysis/):
    curve_points_corrected.csv   per-sequence curve points, GPU-hours on the x-axis
    per_sequence_metrics.csv     raw ipAE / pLDDT / scRMSD per scored sequence

Usage:
    python extract_week4_complexa_arm.py --input-dir <dir with the two csvs> --out-dir .
"""
from __future__ import annotations

import argparse
import collections
import csv
import pathlib
import sys

TARGETS = {"33_TrkA": "TrkA", "04_IFNAR2": "IFNAR2", "36_VEGFA": "VEGFA"}
BASELINES = ["bindcraft", "boltzdesign1", "alphadesign"]
# Section 2.4: the design list is checkpointed at pre-registered fractions of B_max.
FRACTIONS = [1 / 16, 1 / 8, 1 / 4, 1 / 2, 1.0]


def read_curve(path: pathlib.Path):
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["task"] in TARGETS:
                rows.append(row)
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()

    src = pathlib.Path(args.input_dir)
    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    curve_path = src / "curve_points_corrected.csv"
    if not curve_path.is_file():
        print(f"FATAL: {curve_path} not found")
        return 2
    rows = read_curve(curve_path)
    print(f"{curve_path.name}: {len(rows):,} rows for the three targets")

    # Final unique-success count per (target, category, method): the curve is
    # cumulative, so the last point at the largest x is the total.
    final: dict[tuple[str, str, str], tuple[float, int]] = {}
    spend: dict[tuple[str, str, str], float] = {}
    for row in rows:
        key = (TARGETS[row["task"]], row["category"], row["method"])
        x = float(row["gpu_hours_at_point"])
        n = int(row["cum_unique_successes"])
        if key not in final or x > final[key][0]:
            final[key] = (x, n)
        spend[key] = max(spend.get(key, 0.0), x)

    categories = sorted({r["category"] for r in rows})
    methods = sorted({r["method"] for r in rows})
    print(f"  categories: {categories}")
    print(f"  methods:    {methods}\n")

    # ---- per-target merge tables -------------------------------------------
    for target in TARGETS.values():
        path = out / f"{target}_arms.csv"
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["target", "arm", "family", "category", "in_loop_predictor",
                        "unique_successes", "gpu_hours_measured", "source"])
            for category in categories:
                for method in methods:
                    key = (target, category, method)
                    if key not in final:
                        continue
                    x, n = final[key]
                    w.writerow([target, method, "search", category,
                                "AF2 (same as evaluator)", n, f"{x:.4f}",
                                "week-4 run 2026-10-07, curve_points_corrected.csv"])
                # Baseline rows, deliberately empty. The in_loop column is the whole
                # point of ENDPOINT_SCOPE_RULING.md: two of the three baselines
                # optimise against the predictor we evaluate with, so these rows can
                # be reported but not ranked against the search rows until a held-out
                # evaluator exists.
                for tool, in_loop in [("bindcraft", "AF2-Multimer (same as evaluator)"),
                                      ("boltzdesign1", "Boltz (independent of evaluator)"),
                                      ("alphadesign", "AF2-class (same as evaluator)")]:
                    w.writerow([target, tool, "hallucination", category, in_loop,
                                "", "", "PENDING subtask 1.1-1.3"])
        filled = sum(1 for k in final if k[0] == target)
        print(f"  {path.name}: {filled} search rows filled, "
              f"{len(categories) * len(BASELINES)} baseline rows pending")

    # ---- checkpoint grid ----------------------------------------------------
    grid = out / "checkpoint_grid.csv"
    b_max_hours = max(spend.values()) if spend else 0.0
    with grid.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["fraction", "gpu_hours", "gpu_seconds", "note"])
        for frac in FRACTIONS:
            h = b_max_hours * frac
            w.writerow([f"{frac:.4f}", f"{h:.4f}", int(round(h * 3600)),
                        "derived from week-4 max measured spend, NOT a registered B_max"])
    print(f"\n  {grid.name}: 5 checkpoints against B_max = {b_max_hours:.4f} measured GPU-h")

    # ---- what the search arm actually spent ---------------------------------
    print("\n=== measured spend per target (max over method x category) ===")
    per_target = collections.defaultdict(float)
    for (target, _cat, _m), x in spend.items():
        per_target[target] = max(per_target[target], x)
    for target, x in sorted(per_target.items()):
        print(f"  {target:<8} {x:7.4f} GPU-h")

    print("\n=== final unique successes, search arm, week 4 ===")
    print(f"  {'method':<28} " + "  ".join(f"{t:>8}" for t in TARGETS.values()))
    for category in categories:
        print(f"  -- category: {category}")
        for method in methods:
            cells = []
            for target in TARGETS.values():
                key = (target, category, method)
                cells.append(f"{final[key][1]:>8}" if key in final else f"{'-':>8}")
            print(f"  {method:<28} " + "  ".join(cells))

    print("\nBaseline columns stay empty until 1.1-1.3 run. When they are filled, the")
    print("report must state that BindCraft and AlphaDesign were scored with their own")
    print("in-loop predictor, and that Q1, Q4, Q7, Q8, Q11 and Q12 remain open until a")
    print("held-out evaluator exists. See ENDPOINT_SCOPE_RULING.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
