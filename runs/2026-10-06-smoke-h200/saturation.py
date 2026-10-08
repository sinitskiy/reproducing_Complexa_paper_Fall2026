"""Does more inference-time compute buy more UNIQUE successes, or does the curve flatten?

Q2 in the 12-question grid. Read the cumulative curve per cell at quarter points of that
cell's own GPU-hour spend.
"""
import csv, io, sys
from collections import defaultdict

rows = list(csv.DictReader(io.open(sys.argv[1], encoding="utf-8")))

cells = defaultdict(list)
for r in rows:
    k = (r["target"], r["method"][:1] + " " + r["method"][2:28], r["category"])
    cells[k].append((float(r["gpu_hours_at_point"]), int(r["cum_unique_successes"])))

print("%-8s %-28s %-5s | %-32s | %s" % ("target", "method", "cat",
                                        "unique at 25/50/75/100% of spend", "last quarter's share"))
tot_q4 = tot_all = 0
for k in sorted(cells):
    pts = sorted(cells[k])
    g0, g1 = pts[0][0], pts[-1][0]
    span = g1 - g0 or 1e-9
    q = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        cut = g0 + span * frac
        u = max([u for g, u in pts if g <= cut] or [0])
        q.append(u)
    share = (q[3] - q[2]) / q[3] if q[3] else 0.0
    tot_q4 += q[3] - q[2]
    tot_all += q[3]
    print("%-8s %-28s %-5s | %4d %4d %4d %4d %17s| %5.0f%%"
          % (k[0], k[1], k[2], q[0], q[1], q[2], q[3], "", share * 100))

print("\nAcross all 30 cells: %d of %d unique successes (%.0f%%) arrived in the final quarter "
      "of each cell's own compute." % (tot_q4, tot_all, 100 * tot_q4 / tot_all))
print("A flat curve would put roughly 0%% there; a linear one roughly 25%%.")
