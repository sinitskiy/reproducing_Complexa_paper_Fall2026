#!/usr/bin/env python3
"""Assemble results/*.csv (JobLedger.to_csv output, one file per real run) into the
success-vs-compute report AGENTS.md asks for.

This is real, runnable code -- it just has nothing to read yet, since no GPU run has happened
(see NOTES_DEVIATIONS.md). Once orchestration/run_experiment.py has actually been run on GPU
hardware and its ledgers written to results/, this script turns those logs into per
(target, method) success-vs-compute curves and a markdown summary table.
"""
from __future__ import annotations

import csv
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))  # allow running this file directly, not just via `python -m`

from evaluation.compute_tracking import JobRecord, success_curve  # noqa: E402

RESULTS_DIR = HERE.parent / "results"


def load_records(results_dir: pathlib.Path) -> list[JobRecord]:
    records = []
    for csv_path in sorted(results_dir.glob("*.csv")):
        with open(csv_path, newline="") as f:
            for row in csv.DictReader(f):
                records.append(JobRecord(
                    target=row["target"], method=row["method"],
                    gpu_hours=float(row["gpu_hours"]), timestamp=float(row["timestamp"]),
                    unique_success_found=row["unique_success_found"] == "True",
                ))
    return records


def render_markdown(records: list[JobRecord]) -> str:
    if not records:
        return (
            "# Success-vs-compute report\n\n"
            "**PENDING GPU EXECUTION** -- no job records found in `results/`. "
            "No numbers are fabricated here; run the pipeline on GPU hardware first "
            "(see the top-level README's \"Running this for real\" section), "
            "then re-run this script.\n"
        )

    targets = sorted({r.target for r in records})
    methods = sorted({r.method for r in records})

    lines = ["# Success-vs-compute report", ""]
    for target in targets:
        lines.append(f"## {target}")
        lines.append("")
        lines.append("| Method | Final unique successes | Cumulative GPU-hours | Curve (hours -> successes) |")
        lines.append("|---|---|---|---|")
        for method in methods:
            method_records = [r for r in records if r.target == target and r.method == method]
            if not method_records:
                continue
            curve = success_curve(method_records)
            final_hours, final_successes = curve[-1]
            curve_str = "; ".join(f"{h:.2f}h->{s}" for h, s in curve)
            lines.append(f"| {method} | {final_successes} | {final_hours:.2f} | {curve_str} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    records = load_records(RESULTS_DIR)
    report = render_markdown(records)
    out_path = HERE / "REPORT.md"
    out_path.write_text(report)
    print(f"wrote {out_path.relative_to(HERE.parent)} ({len(records)} job records loaded)")


if __name__ == "__main__":
    main()
