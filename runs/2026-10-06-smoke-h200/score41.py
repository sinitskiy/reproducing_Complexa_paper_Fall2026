"""Aggregate Venkat's 2026-10-07 curve into the per-cell figures 4.1 needs."""
import csv, io, sys
from collections import defaultdict

p = sys.argv[1]
rows = list(csv.DictReader(io.open(p, encoding="utf-8")))

# final cumulative unique successes and GPU-hours per (target, method, category)
last = {}
gpu = defaultdict(float)
for r in rows:
    k = (r["target"], r["tier"], r["method"], r["category"])
    g = float(r["gpu_hours_at_point"])
    u = int(r["cum_unique_successes"])
    if k not in last or g >= last[k][0]:
        last[k] = (g, u)
    gpu[k] = max(gpu[k], g)

print("rows: %d" % len(rows))
print("\n%-8s %-7s %-26s %-5s %8s %8s" % ("target", "tier", "method", "cat", "GPU-h", "unique"))
order = sorted(last, key=lambda k: (k[0], k[3], k[2]))
for k in order:
    g, u = last[k]
    print("%-8s %-7s %-26s %-5s %8.3f %8d" % (k[0], k[1], k[2], k[3], g, u))

# per method, pooled over targets, self category -- the arm under test
print("\n--- pooled over the three targets ---")
for cat in ("self", "mpnn"):
    agg = defaultdict(lambda: [0.0, 0])
    for k, (g, u) in last.items():
        if k[3] != cat:
            continue
        agg[k[2]][0] += g
        agg[k[2]][1] += u
    print("\ncategory = %s" % cat)
    for m in sorted(agg):
        g, u = agg[m]
        print("  %-26s %7.2f GPU-h  %4d unique  %6.2f unique/GPU-h"
              % (m, g, u, (u / g if g else 0)))
