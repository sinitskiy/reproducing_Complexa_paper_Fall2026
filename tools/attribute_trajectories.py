#!/usr/bin/env python3
"""Attribute each BindCraft trajectory to the slurm job that wrote it, then recompute
what fraction of each job went to trajectory generation.

Why this is needed: BINDCRAFT_RAN_AND_WAS_FILTERED.md records that BindCraft was restarted
on TrkA. The Trajectory/ directory therefore holds output from more than one job, and
summing TrajectoryTime over the whole directory and dividing by one job's budget mixes
two denominators -- the double-count trap docs/COMPUTE_ACCOUNTING.md opens with.

Job windows are sacct Start/End in CLUSTER LOCAL TIME (EDT, UTC-4). The STAGE_TS lines in
the job logs are UTC. File mtimes are local. Mixing the two shifts everything by 4 hours
and makes a single-job run look like a multi-job one; that is checked below rather than
assumed.

usage: python attribute_trajectories.py <dir>
"""
import csv, re, sys
from datetime import datetime
from pathlib import Path

# sacct Start/End, local time, pulled 2026-10-30.  (job, start, end, charged_s, state)
JOBS = {
    "TrkA":   [(11108575, "2026-10-15T14:48:10", "2026-10-15T17:38:30", 10201, "COMPLETED"),
               (11154875, "2026-10-17T00:06:59", "2026-10-17T00:57:15",  3016, "CANCELLED")],
    "IFNAR2": [(11108584, "2026-10-15T14:48:10", "2026-10-15T17:38:31", 10201, "COMPLETED")],
    "VEGFA":  [(11108590, "2026-10-15T14:48:43", "2026-10-15T17:38:54", 10201, "COMPLETED")],
}
DUR = re.compile(r"(\d+)\s*hours?,\s*(\d+)\s*minutes?,\s*(\d+)\s*seconds?")
T = "%Y-%m-%dT%H:%M:%S"


def seconds(s):
    m = DUR.search(s or "")
    return None if not m else int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])


def main(d):
    d = Path(d)
    mt, cur = {}, None
    for line in (d / "trajectory_mtimes.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("===TARGET "):
            cur = line.split()[1]; continue
        if "\t" in line and cur:
            name, stamp = line.split("\t")
            mt[(cur, name)] = datetime.strptime(stamp, T)

    for target, jobs in JOBS.items():
        rows = list(csv.DictReader(open(d / f"{target}_trajectory_stats.csv", encoding="utf-8")))
        print(f"=== {target}: {len(rows)} trajectories ===")
        unassigned = []
        for job, s, e, charged, state in jobs:
            s, e = datetime.strptime(s, T), datetime.strptime(e, T)
            mine = [r for r in rows
                    if (target, r["Design"]) in mt and s <= mt[(target, r["Design"])] <= e]
            tot = sum(seconds(r["TrajectoryTime"]) or 0 for r in mine)
            print(f"  job {job} {state:10s} charged {charged:6d} s -> {len(mine):3d} trajectories, "
                  f"{tot:6d} s of generation = {100*tot/charged:5.1f}%")
        seen = set()
        for job, s, e, _, _ in jobs:
            s, e = datetime.strptime(s, T), datetime.strptime(e, T)
            seen |= {r["Design"] for r in rows
                     if (target, r["Design"]) in mt and s <= mt[(target, r["Design"])] <= e}
        unassigned = [r["Design"] for r in rows if r["Design"] not in seen]
        if unassigned:
            print(f"  UNASSIGNED to any known job: {len(unassigned)} -> {unassigned[:5]}")
        charged_all = sum(j[3] for j in jobs)
        tot_all = sum(seconds(r["TrajectoryTime"]) or 0 for r in rows)
        print(f"  all jobs: {charged_all} s charged, {tot_all} s generating "
              f"= {100*tot_all/charged_all:.1f}%")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
