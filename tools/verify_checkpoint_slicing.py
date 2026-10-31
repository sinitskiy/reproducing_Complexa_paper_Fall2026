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

# spend.txt, pulled 2026-10-30. TrkA also has a second job, 11154875; this file only checks
# that TrajectoryTime parses, so it does not need the job split. The per-job attribution and
# the section 2.4 checkpoints are in attribute_trajectories.py, which does.
SPEND = {"TrkA": (11108575, 10201), "IFNAR2": (11108584, 10201), "VEGFA": (11108590, 10201)}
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
        print(f"  summed                 {total} s = {total/3600:.4f} h "
              f"(across every job that wrote into this directory, so do NOT divide this by "
              f"one job's {b_max} s -- see attribute_trajectories.py)")
        print()

    print("The column is a duration, not a wall-clock stamp, so the axis is a cumulative sum")
    print("in trajectory order. That is enough for section 2.4: it asks for a design list at")
    print("fractions of B_max, and the cumulative sum places every trajectory on that axis.")
    print()
    print("Run attribute_trajectories.py for the checkpoints themselves. It assigns each")
    print("trajectory to the job that wrote it first, which matters on TrkA, where the")
    print("directory holds the output of two jobs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
