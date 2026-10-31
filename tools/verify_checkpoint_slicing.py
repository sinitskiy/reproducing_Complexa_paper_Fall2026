#!/usr/bin/env python3
"""Answer the open question in docs/COMPUTE_ACCOUNTING.md section 4.

That section says BindCraft "has no native way to checkpoint on GPU-seconds, but writes
trajectory_stats.csv incrementally, so slicing on timestamps should work. **Unverified.**
To be confirmed against a real trajectory_stats.csv before the first scored run, not after
- if the file lacks usable timestamps, BindCraft produces one endpoint and no curve."

The files exist on Explorer at
results/<target>/bindcraft/bindcraft_runs/<target>/trajectory_stats.csv. This reads them.

usage: python verify_checkpoint_slicing.py <dir with <target>_trajectory_stats.csv>
"""
import csv, re, sys
from pathlib import Path

# spend.txt, pulled 2026-10-30
SPEND = {"TrkA": (11108575, 10201), "IFNAR2": (11108584, 10201), "VEGFA": (11108590, 10201)}
FRACTIONS = [(1, 16), (1, 8), (1, 4), (1, 2), (1, 1)]
DUR = re.compile(r"(\d+)\s*hours?,\s*(\d+)\s*minutes?,\s*(\d+)\s*seconds?")


def seconds(s):
    m = DUR.search(s or "")
    if not m:
        return None
    h, mi, se = (int(x) for x in m.groups())
    return h * 3600 + mi * 60 + se


def main(d):
    d = Path(d)
    print("Does trajectory_stats.csv carry a usable per-trajectory cost?\n")
    for target, (job, b_max) in SPEND.items():
        rows = list(csv.DictReader(open(d / f"{target}_trajectory_stats.csv", encoding="utf-8")))
        secs = [seconds(r.get("TrajectoryTime", "")) for r in rows]
        bad = [i for i, s in enumerate(secs) if s is None]
        total = sum(s for s in secs if s is not None)

        print(f"=== {target}  (slurm {job}, B_max {b_max} s) ===")
        print(f"  trajectories           {len(rows)}")
        print(f"  TrajectoryTime parsed  {len(rows) - len(bad)}/{len(rows)}"
              + (f"   UNPARSEABLE rows: {bad}" if bad else ""))
        if bad:
            print("  -> slicing is NOT possible on this file\n")
            continue
        print(f"  per trajectory         {min(secs)}-{max(secs)} s "
              f"(median {sorted(secs)[len(secs)//2]} s)")
        print(f"  summed                 {total} s = {total/3600:.4f} h, "
              f"{100*total/b_max:.1f}% of the job's {b_max} s")

        # the slice itself: how many trajectories fall inside each section 2.4 checkpoint
        cum, out = 0.0, []
        marks = [(f"{n}/{dd}", b_max * n / dd) for n, dd in FRACTIONS]
        running = []
        for s in secs:
            cum += s
            running.append(cum)
        for label, budget in marks:
            k = sum(1 for c in running if c <= budget)
            out.append(f"{label}={k}")
        print(f"  section 2.4 checkpoints  {'  '.join(out)}  (trajectories, not successes)")
        print()

    print("The column is a duration, not a wall-clock stamp, so the axis is a cumulative sum")
    print("in trajectory order. That is enough for section 2.4: it asks for a design list at")
    print("fractions of B_max, and the cumulative sum places every trajectory on that axis.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
