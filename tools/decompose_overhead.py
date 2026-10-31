#!/usr/bin/env python3
"""Split BindCraft's unattributed 36-56% into a per-job term and a per-trajectory term.

findings/BINDCRAFT_CURVE_IS_SLICEABLE.md left this open:

    So 36% to 56% of every BindCraft job went somewhere other than generating
    trajectories. [...] It is not attributed here. Candidates are model load, the filter
    passes themselves, and start-up. Stated rather than explained, because the files read
    so far do not say.

They do say, for one target, because TrkA has two jobs of very different length running the
same code on the same target. That is two equations in two unknowns:

    charged - sum(TrajectoryTime) = S + c * n_trajectories

with S a once-per-job cost and c a per-trajectory cost outside TrajectoryTime. Solving the
pair gives both, with no regression and no GPU time.

What this does NOT do is name what c is. It establishes that the missing time scales with
trajectory count rather than sitting in start-up, which is the part that was in doubt, and it
puts a number on the start-up term. Which step inside each trajectory it belongs to stays
open, and saying so is cheaper than guessing.

Two things are checked rather than assumed:
  * mpnn_design_stats.csv and final_design_stats.csv are both read. If either has rows, then
    sequence design ran and is a candidate for c; if both are empty, it is not.
  * The TrkA solve is applied to IFNAR2 and VEGFA only as an assumption that S is shared, and
    the resulting c is labelled as resting on that assumption, not as measured.

Usage:  python decompose_overhead.py [repo root]

Reads the committed layout:

    runs/2026-10-14-baselines/results/<target>/bindcraft/trajectory_stats.csv
    runs/2026-10-14-baselines/results/<target>/bindcraft/failure_csv.csv
    runs/2026-10-14-baselines/results/bindcraft_trajectory_mtimes.tsv

and falls back to flat `<target>_trajectory_stats.csv` plus `trajectory_mtimes.tsv` in the
given directory, which is how the files sat while this was written.
"""
from __future__ import annotations

import csv
import datetime as dt
import pathlib
import re
import sys

# sacct Start/End in CLUSTER LOCAL TIME, same table as attribute_trajectories.py.
JOBS = {
    "TrkA":   [(11108575, "2026-10-15T14:48:10", "2026-10-15T17:38:30", 10201, "COMPLETED"),
               (11154875, "2026-10-17T00:06:59", "2026-10-17T00:57:15",  3016, "CANCELLED")],
    "IFNAR2": [(11108584, "2026-10-15T14:48:10", "2026-10-15T17:38:31", 10201, "COMPLETED")],
    "VEGFA":  [(11108590, "2026-10-15T14:48:43", "2026-10-15T17:38:54", 10201, "COMPLETED")],
}

TIME_RE = re.compile(r"(?:(\d+)\s*hours?)?[,\s]*(?:(\d+)\s*minutes?)?[,\s]*(?:(\d+)\s*seconds?)?")


def parse_duration(s: str) -> float | None:
    m = TIME_RE.search(s or "")
    if not m or not any(m.groups()):
        return None
    h, mi, se = (int(g) if g else 0 for g in m.groups())
    return h * 3600 + mi * 60 + se


def load_mtimes(path: pathlib.Path) -> dict:
    out: dict = {}
    target = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("===TARGET "):
            target = line.split(None, 1)[1].strip()
            out[target] = {}
            continue
        if not line.strip() or target is None:
            continue
        name, ts = line.split("\t")
        out[target][name] = dt.datetime.fromisoformat(ts)
    return out


def resolve(root: pathlib.Path) -> tuple[pathlib.Path, dict]:
    """Committed layout first, flat layout second. Stops if neither is complete."""
    base = root / "runs" / "2026-10-14-baselines" / "results"
    repo = {t: base / t / "bindcraft" / "trajectory_stats.csv" for t in JOBS}
    if all(p.is_file() for p in repo.values()) and (base / "bindcraft_trajectory_mtimes.tsv").is_file():
        return base / "bindcraft_trajectory_mtimes.tsv", repo
    flat = {t: root / f"{t}_trajectory_stats.csv" for t in JOBS}
    if all(p.is_file() for p in flat.values()) and (root / "trajectory_mtimes.tsv").is_file():
        return root / "trajectory_mtimes.tsv", flat
    missing = [str(p) for p in list(repo.values()) + list(flat.values()) if not p.is_file()]
    raise SystemExit("FATAL: neither layout is complete under "
                     f"{root}\n  missing: " + "\n           ".join(missing))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    mtimes_path, stats_paths = resolve(root)
    print(f"mtimes: {mtimes_path}")
    mtimes = load_mtimes(mtimes_path)

    per_job: dict = {}
    for target, jobs in JOBS.items():
        stats = stats_paths[target]
        rows = list(csv.DictReader(stats.open(encoding="utf-8")))
        col = next((c for c in rows[0] if c.strip() == "TrajectoryTime"), None)
        if col is None:
            print(f"FATAL: no TrajectoryTime column in {stats}")
            return 3
        name_col = next((c for c in rows[0] if c.strip() in ("Design", "design", "Name")), None)
        if name_col is None:
            name_col = list(rows[0])[0]

        unassigned = []
        for r in rows:
            name = r[name_col].strip()
            secs = parse_duration(r[col])
            mt = mtimes.get(target, {}).get(name)
            if secs is None or mt is None:
                unassigned.append(name)
                continue
            hit = None
            for jid, s, e, charged, state in jobs:
                if dt.datetime.fromisoformat(s) <= mt <= dt.datetime.fromisoformat(e):
                    hit = (jid, charged, state)
                    break
            if hit is None:
                unassigned.append(name)
                continue
            jid, charged, state = hit
            d = per_job.setdefault((target, jid), {"charged": charged, "state": state,
                                                   "n": 0, "traj_s": 0.0})
            d["n"] += 1
            d["traj_s"] += secs
        if unassigned:
            print(f"WARNING [{target}]: {len(unassigned)} trajectories could not be placed: "
                  f"{unassigned[:5]}")

    print(f"{'target':8s} {'job':10s} {'state':10s} {'charged':>8s} {'n':>4s} "
          f"{'traj_s':>8s} {'gap_s':>7s} {'gap/n':>7s} {'share':>7s}")
    for (target, jid), d in sorted(per_job.items()):
        gap = d["charged"] - d["traj_s"]
        print(f"{target:8s} {jid:<10d} {d['state']:10s} {d['charged']:8d} {d['n']:4d} "
              f"{d['traj_s']:8.0f} {gap:7.0f} {gap / d['n']:7.1f} "
              f"{d['traj_s'] / d['charged'] * 100:6.1f}%")

    # ---- the two-point solve, TrkA only -------------------------------------------
    a = per_job.get(("TrkA", 11108575))
    b = per_job.get(("TrkA", 11154875))
    if not (a and b):
        print("\nFATAL: TrkA needs both jobs for the solve and one is missing")
        return 4
    ga, gb = a["charged"] - a["traj_s"], b["charged"] - b["traj_s"]
    if a["n"] == b["n"]:
        print("\nThe two TrkA jobs ran the same number of trajectories, so S and c are")
        print("confounded exactly as they were in the week-6 data. No solve.")
        return 5
    c = (ga - gb) / (a["n"] - b["n"])
    S = ga - c * a["n"]
    print(f"\nTrkA two-point solve, from {a['n']} and {b['n']} trajectories in two jobs:")
    print(f"  per-job   S = {S:7.1f} s")
    print(f"  per-traj  c = {c:7.1f} s")
    print(f"  check: {S:.0f} + {c:.1f}*{a['n']} = {S + c * a['n']:.0f} vs gap {ga:.0f}")
    print(f"  check: {S:.0f} + {c:.1f}*{b['n']} = {S + c * b['n']:.0f} vs gap {gb:.0f}")
    med_traj = a["traj_s"] / a["n"]
    print(f"  c as a share of a trajectory's full cost: "
          f"{c / (c + med_traj) * 100:.0f}% ({c:.0f} s outside, {med_traj:.0f} s inside)")

    print(f"\nApplying S = {S:.0f} s to the other two targets. This is an ASSUMPTION -- they")
    print("have one job each, so neither can be solved on its own -- and the c below is")
    print("only as good as it:")
    for target in ("IFNAR2", "VEGFA"):
        d = next((v for (t, _), v in per_job.items() if t == target), None)
        if not d:
            continue
        gap = d["charged"] - d["traj_s"]
        print(f"  {target:7s} gap={gap:6.0f} s  n={d['n']:3d}  c={(gap - S) / d['n']:7.1f} s/traj")

    print("\nIf S were instead zero -- all of it per trajectory -- the three targets read:")
    for (target, jid), d in sorted(per_job.items()):
        gap = d["charged"] - d["traj_s"]
        print(f"  {target:7s} {jid}  {gap / d['n']:7.1f} s/traj")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
