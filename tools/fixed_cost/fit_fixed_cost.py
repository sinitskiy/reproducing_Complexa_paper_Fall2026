#!/usr/bin/env python3
"""Fit wall_s(REP) = F + m*REP from 40_fixed_cost.sbatch's fixed_cost.tsv.

F is the per-invocation fixed cost (checkpoint load + JAX compile + process start)
that findings/CAN_AMORTIZE_PER_PAIR_COST.md asks for. m is the marginal cost per
candidate. Least squares on phase 1; phases 2 and 3 are reported separately as the
noise floor and the JAX-cache control case.

usage: python fit_fixed_cost.py fixed_cost.tsv
"""
import csv, statistics, sys
from collections import defaultdict


def fit(points):
    """Least-squares slope and intercept of y = a + b*x. Returns (a, b) or None."""
    n = len(points)
    if n < 2:
        return None
    sx = sum(x for x, _ in points)
    sy = sum(y for _, y in points)
    sxx = sum(x * x for x, _ in points)
    sxy = sum(x * y for x, y in points)
    den = n * sxx - sx * sx
    if den == 0:                      # every x identical: F and m stay confounded
        return None
    b = (n * sxy - sx * sy) / den
    a = (sy - b * sx) / n
    return a, b


def main(path):
    rows = [r for r in csv.DictReader(open(path), delimiter="\t") if r["rc"] == "0"]
    if not rows:
        print("no successful rows in", path)
        return 1
    by = defaultdict(list)
    for r in rows:
        by[r["phase"]].append((int(r["rep"]), float(r["wall_s"])))

    print(f"{len(rows)} successful invocations in {path}\n")

    p1 = sorted(by.get("p1", []))
    if p1:
        print("phase 1  REP sweep, no JAX cache")
        for rep, w in p1:
            print(f"    rep={rep:3d}  wall={w:7.0f} s   ({w/rep:6.1f} s/candidate)")
        res = fit(p1)
        if res is None:
            print("    cannot fit: fewer than two distinct REP values survived")
        else:
            F, m = res
            print(f"\n    F = {F:.0f} s per invocation      (checkpoint load + JAX compile + process start)")
            print(f"    m = {m:.1f} s per candidate")
            if m > 0:
                print(f"    break-even: a chunk must hold {F/m:.0f} candidates for fixed cost to be half the wall time")
            print("\n    residuals (observed - model):")
            for rep, w in p1:
                print(f"      rep={rep:3d}  {w - (F + m*rep):+7.0f} s")
        print()

    for ph, label in (("p2", "phase 2  REP=1 repeats, no JAX cache"),
                      ("p3", "phase 3  REP=1 repeats, JAX_COMPILATION_CACHE_DIR set")):
        pts = by.get(ph, [])
        if not pts:
            print(f"{label}: no rows (budget stop, or the phase failed)")
            continue
        ws = [w for _, w in pts]
        med = statistics.median(ws)
        rng = f"{min(ws):.0f}-{max(ws):.0f}" if len(ws) > 1 else f"{ws[0]:.0f}"
        print(f"{label}: n={len(ws)}  median={med:.0f} s  range={rng} s")

    a, b = [by.get(p, []) for p in ("p2", "p3")]
    if a and b:
        ma, mb = statistics.median([w for _, w in a]), statistics.median([w for _, w in b])
        d = ma - mb
        word = "saves" if d > 0 else "costs"
        print(f"\nJAX cache effect at REP=1: {ma:.0f} s -> {mb:.0f} s  "
              f"(cache {word} {abs(d):.0f} s, {abs(100*d/ma):.1f}% of the uncached invocation)")
        print("This is the control case. A difference near zero means either the cache is not")
        print("being used or there is little compile time to cache; the phase-1 F says which.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "fixed_cost.tsv"))
