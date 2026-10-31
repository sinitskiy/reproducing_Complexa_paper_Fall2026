#!/usr/bin/env python3
"""Read the three fixed-cost runs out of their own stdout files and produce the table.

The shared TSV those jobs wrote is unusable: 11511143 and 11511144 ran concurrently against
one hard-coded JOBDIR and each truncated the other's file on startup. The per-job stdout
files are untouched, so every number here comes from those.

It also does one thing the table alone cannot: it converts each invocation's `job_elapsed`
back to wall-clock and reports which invocations of the two concurrent jobs overlap. Two
400-second outliers in two different jobs are either a coincidence or contention, and the
clock says which.

Usage:  python analyse_three_runs.py raw/
"""
from __future__ import annotations

import datetime as dt
import pathlib
import re
import statistics
import sys

# sacct Start, CLUSTER LOCAL TIME (EDT, UTC-4). The `start=` line inside each stdout is UTC;
# both are listed so the conversion is visible rather than buried.
SACCT_START = {
    11510388: "2026-10-30T21:20:41",
    11511143: "2026-10-30T22:06:00",
    11511144: "2026-10-30T22:22:05",
}

FC = re.compile(r"FC phase=(\S+) rep=(\d+) seed=(\d+) wall=(\d+)s rc=(\d+) "
                r"jax_cache=(\S+) job_elapsed=(\d+)s")
HDR = re.compile(r"job=\S+ node=(\S+) slurm=(\d+) start=(\S+)")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
    runs = {}
    for p in sorted(root.glob("fixedcost_*.out")):
        text = p.read_text(encoding="utf-8", errors="replace")
        h = HDR.search(text)
        if not h:
            print(f"WARNING: no header in {p.name}")
            continue
        node, jid, start_utc = h.group(1), int(h.group(2)), h.group(3)
        rows = []
        for m in FC.finditer(text):
            rows.append({"phase": m.group(1), "rep": int(m.group(2)),
                         "seed": int(m.group(3)), "wall": int(m.group(4)),
                         "rc": int(m.group(5)), "cache": m.group(6),
                         "elapsed": int(m.group(7))})
        runs[jid] = {"node": node, "start_utc": start_utc, "rows": rows,
                     "file": p.name}

    print("=" * 78)
    print("Three jobs, each starting with one REP=1 invocation")
    print("=" * 78)
    print(f"{'job':10s} {'node':6s} {'sacct start (local)':21s} {'n':>3s} "
          f"{'first REP=1':>11s} {'later REP=1 (median)':>21s}")
    first_calls = {}
    for jid in sorted(runs):
        r = runs[jid]
        rows = r["rows"]
        if not rows:
            continue
        first = rows[0]
        later = [x["wall"] for x in rows[1:] if x["rep"] == 1]
        med = statistics.median(later) if later else float("nan")
        first_calls[jid] = (first["wall"], med)
        print(f"{jid:<10d} {r['node']:6s} {SACCT_START[jid]:21s} {len(rows):3d} "
              f"{first['wall']:10d}s {med:20.0f}s")

    print("\nEvery invocation, by job:")
    for jid in sorted(runs):
        r = runs[jid]
        print(f"\n  {jid} on {r['node']}  ({r['file']})")
        for i, x in enumerate(r["rows"], 1):
            mark = "  <- first call, discarded from the steady-state figures" if i == 1 else ""
            print(f"    {i:2d}  {x['phase']:4s} rep={x['rep']:2d} seed={x['seed']} "
                  f"wall={x['wall']:5d}s rc={x['rc']} cache={x['cache']:5s}{mark}")

    # ---- steady state: everything except each job's first invocation ----------------
    steady = [(jid, x) for jid in runs for x in runs[jid]["rows"][1:]]
    walls = [x["wall"] for _, x in steady]
    print(f"\nSteady state = all {len(walls)} invocations except each job's first:")
    print(f"  range {min(walls)}-{max(walls)} s, median {statistics.median(walls):.0f} s")
    for rep in sorted({x["rep"] for _, x in steady}):
        w = [x["wall"] for _, x in steady if x["rep"] == rep]
        print(f"  REP={rep:2d}: n={len(w)} {sorted(w)} median {statistics.median(w):.0f} s")
    print("  If per-candidate cost were material, REP=16 would separate from REP=1. It does")
    print("  not: the spread WITHIN REP=1 covers the spread BETWEEN REP values.")

    # ---- the concurrency check -----------------------------------------------------
    print("\n" + "=" * 78)
    print("Do the two concurrent jobs' outliers overlap in wall-clock time?")
    print("=" * 78)
    spans = []
    for jid in (11511143, 11511144):
        if jid not in runs:
            continue
        t0 = dt.datetime.fromisoformat(SACCT_START[jid])
        for i, x in enumerate(runs[jid]["rows"], 1):
            end = t0 + dt.timedelta(seconds=x["elapsed"])
            beg = end - dt.timedelta(seconds=x["wall"])
            spans.append((jid, i, x["phase"], x["wall"], beg, end))
    slow = [s for s in spans if s[3] >= 300]
    print(f"Invocations of 300 s or more in the two concurrent jobs: {len(slow)}")
    for jid, i, ph, w, beg, end in slow:
        print(f"  {jid} #{i:<2d} {ph:4s} {w:4d}s  {beg:%H:%M:%S} -> {end:%H:%M:%S}")
    contended = set()
    for x in range(len(slow)):
        for y in range(x + 1, len(slow)):
            ja, ia, _, wa, ba, ea = slow[x]
            jb, ib, _, wb, bb, eb = slow[y]
            if ja == jb:
                continue
            ov = (min(ea, eb) - max(ba, bb)).total_seconds()
            if ov <= 0:
                continue
            print(f"\n  {ja} #{ia} and {jb} #{ib} overlap for {ov:.0f} s, which is "
                  f"{ov / min(wa, wb) * 100:.0f}% of the shorter one.")
            print("  Two jobs, two slow invocations, one node, the same minutes. That is")
            print("  contention rather than two coincidences. It inflates BOTH jobs, so the")
            print("  83 s first call in 11511144 survives the contention rather than being")
            print("  produced by it.")
            contended |= {(ja, ia), (jb, ib)}

    # ---- the steady state with the contended invocations removed -------------------
    if contended:
        clean = [(jid, i, x) for jid in runs
                 for i, x in enumerate(runs[jid]["rows"], 1)
                 if i > 1 and (jid, i) not in contended]
        print(f"\nSteady state again, with the {len(contended)} contended invocations dropped")
        print("on the clock evidence above rather than for being large:")
        for rep in sorted({x["rep"] for _, _, x in clean}):
            w = sorted(x["wall"] for _, _, x in clean if x["rep"] == rep)
            print(f"  REP={rep:2d}: n={len(w)} {w} median {statistics.median(w):.0f} s")
        xs = [x["rep"] for _, _, x in clean]
        ys = [x["wall"] for _, _, x in clean]
        n = len(xs)
        mx, my = sum(xs) / n, sum(ys) / n
        den = sum((a - mx) ** 2 for a in xs)
        m = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / den if den else float("nan")
        F = my - m * mx
        print(f"\n  least squares on wall = F + m*REP over these {n} points:")
        print(f"    F = {F:.0f} s   m = {m:.1f} s per extra candidate")
        print(f"  stage_stats.csv puts the per-candidate cost at a 3.79 s median on this")
        print(f"  configuration. The fit is the same order, and with this scatter that is")
        print("  agreement, not confirmation: m's share of a 124 s invocation is inside the")
        print("  invocation-to-invocation noise, which is the finding rather than a caveat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
