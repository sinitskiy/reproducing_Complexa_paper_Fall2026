#!/usr/bin/env python3
"""Turn whatever the baseline runs left on disk into the per-target merge tables.

Run this on the cluster, after 20_run_baseline.sbatch has finished for one or more
(tool, target) pairs. It reads each run's spend ledger and inventories its output
directory, then fills the baseline rows that extract_week4_complexa_arm.py left
pending.

Deliberately conservative about what it claims:

  * It reports **raw designs produced**, not unique successes. Collapsing duplicates
    needs TM-align and the rule registered in CLUSTERING_PREREGISTRATION.md, which is
    a separate step; a raw count reported as a unique count is exactly the error the
    week-4 analysis caught (beam search: 295 raw, 9 unique).
  * It does not score anything. Scoring goes through the same AF2 pipeline the
    Complexa runs used, and until a held-out evaluator exists those numbers cannot be
    ranked against the search arm anyway - see ENDPOINT_SCOPE_RULING.md.
  * A run that stopped at B_max is recorded as `hit_B_max`, not as a failure. Under
    section 2.4 a partial design list at a known budget is a valid curve point.

Usage, on the cluster:
    python3 collect_baseline_results.py --root /scratch/$USER/complexa_week5 --out-dir .
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

TOOLS = ["bindcraft", "boltzdesign1", "alphadesign"]
TARGETS = ["TrkA", "IFNAR2", "VEGFA"]

# What each tool leaves behind that is worth counting. Globs, because none of the
# three documents its output layout and the only honest approach is to look.
ARTIFACTS = {
    "bindcraft": [
        ("trajectory_stats.csv", "**/trajectory_stats.csv"),
        ("final_designs_csv", "**/final_design_stats.csv"),
        ("accepted_pdb", "**/Accepted/**/*.pdb"),
        ("trajectory_pdb", "**/Trajectory/**/*.pdb"),
        ("any_pdb", "**/*.pdb"),
    ],
    "boltzdesign1": [
        ("results_csv", "**/*.csv"),
        ("any_pdb", "**/*.pdb"),
        ("any_cif", "**/*.cif"),
    ],
    "alphadesign": [
        ("results_csv", "**/*.csv"),
        ("any_pdb", "**/*.pdb"),
        ("fasta", "**/*.fasta"),
    ],
}


def read_ledger(path: pathlib.Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            out[parts[0]] = parts[1].strip()
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="the complexa_week5 directory")
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()

    root = pathlib.Path(args.root)
    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    print(f"{'target':<9} {'tool':<13} {'status':<14} {'gpu_h':>7}  artifacts")
    print("-" * 78)
    for target in TARGETS:
        for tool in TOOLS:
            run_dir = root / "results" / target / tool
            ledger = read_ledger(run_dir / "spend.txt")
            if not run_dir.is_dir():
                print(f"{target:<9} {tool:<13} {'not run':<14} {'-':>7}")
                rows.append({"target": target, "tool": tool, "status": "not_run"})
                continue

            counts = {}
            for label, pattern in ARTIFACTS[tool]:
                n = sum(1 for _ in run_dir.glob(pattern))
                if n:
                    counts[label] = n
            summary = ", ".join(f"{k}={v}" for k, v in counts.items()) or "(nothing on disk)"
            status = ledger.get("status", "unknown")
            gpu_h = ledger.get("gpu_hours", "-")
            print(f"{target:<9} {tool:<13} {status:<14} {gpu_h:>7}  {summary}")

            rows.append({
                "target": target, "tool": tool, "status": status,
                "gpu_seconds": ledger.get("gpu_seconds", ""),
                "gpu_hours": gpu_h,
                "b_max_seconds": ledger.get("b_max_seconds", ""),
                "fraction_of_bmax": ledger.get("fraction_of_bmax", ""),
                "gpu": ledger.get("gpu", ""), "driver": ledger.get("driver", ""),
                "slurm_job_id": ledger.get("slurm_job_id", ""),
                "raw_designs": max(counts.values()) if counts else 0,
                "artifacts": summary,
            })

    # ---- machine-readable summary ------------------------------------------
    path = out / "baseline_runs.csv"
    fields = ["target", "tool", "status", "gpu_seconds", "gpu_hours", "b_max_seconds",
              "fraction_of_bmax", "gpu", "driver", "slurm_job_id", "raw_designs",
              "artifacts"]
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"\n-> {path}")

    # ---- the comparability check section 2.5 actually asks for ---------------
    gpus = {r.get("gpu", "") for r in rows if r.get("gpu")}
    drivers = {r.get("driver", "") for r in rows if r.get("driver")}
    print("\nSection 2.5 comparability:")
    print(f"  distinct GPU models across runs : {gpus or '(none recorded yet)'}")
    print(f"  distinct drivers across runs    : {drivers or '(none recorded yet)'}")
    if len(gpus) > 1 or len(drivers) > 1:
        print("  **These runs are NOT comparable.** Section 2.5 requires the same SKU and")
        print("  driver for every arm. Report them separately rather than pooling.")
    elif gpus:
        print("  single SKU and driver - comparable, and comparable with week 4 if it")
        print("  matches the H200 the 2026-10-07 run used.")

    done = [r for r in rows if r["status"] not in ("not_run", "unknown")]
    print(f"\n{len(done)}/{len(rows)} (tool, target) pairs have a ledger.")
    print("\nNext, and NOT done by this script:")
    print("  1. Fold each design set through the shared AF2 pipeline for ipAE / pLDDT / scRMSD.")
    print("  2. Collapse duplicates with TM-align at the rule registered in")
    print("     CLUSTERING_PREREGISTRATION.md, and archive what R8 requires.")
    print("  3. Only then write a unique-success count, labelled AF2-in-loop for")
    print("     BindCraft and AlphaDesign, with Q1/Q4/Q7/Q8/Q11/Q12 still marked open.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
