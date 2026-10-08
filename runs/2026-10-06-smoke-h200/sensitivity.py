"""How much could a different clustering threshold move each cell?

The run clustered at TM-score >= 0.5, single linkage. Two other rules exist in this repo
(TM >= 0.6; 1 A Kabsch leader clustering). The cluster membership table and the structures are
both absent from the repo, so the counts cannot be recomputed. What CAN be bounded is headroom:
a stricter threshold merges less, so unique counts can only rise, and they cannot rise above the
raw successful-sequence count. Compression ratio = raw / unique is therefore the slack in a cell.
"""
import csv, io, sys
from collections import defaultdict

summ, curve = sys.argv[1], sys.argv[2]

raw = {}
for r in csv.DictReader(io.open(summ, encoding="utf-8")):
    tgt = r["task"].split("_", 1)[1]
    m = r["run_name"]
    raw[(tgt, m, r["category"])] = int(r["successes_strict"])

uniq, gpu = {}, {}
for r in csv.DictReader(io.open(curve, encoding="utf-8")):
    k = (r["target"], r["run_name"], r["category"])
    g, u = float(r["gpu_hours_at_point"]), int(r["cum_unique_successes"])
    if k not in uniq or g >= gpu.get(k, -1):
        uniq[k], gpu[k] = u, g

METHOD = {"indep": "1 independent", "beam": "2 beam", "fk": "3 steered(FK)",
          "mcts": "4 tree(MCTS)", "refine": "5 refinement"}


def mname(run):
    for key, lab in METHOD.items():
        if key in run:
            return lab
    return run


print("%-7s %-15s %-5s %6s %7s %8s" % ("target", "method", "cat", "raw", "unique", "raw/uniq"))
agg = defaultdict(lambda: [0, 0])
for k in sorted(uniq, key=lambda k: (k[0], k[2], mname(k[1]))):
    if k not in raw:
        continue
    rw, un = raw[k], uniq[k]
    ratio = (rw / un) if un else float("inf")
    print("%-7s %-15s %-5s %6d %7d %8s"
          % (k[0], mname(k[1]), k[2], rw, un, ("%.1fx" % ratio) if un else "n/a"))
    agg[(mname(k[1]), k[2])][0] += rw
    agg[(mname(k[1]), k[2])][1] += un

print("\n--- pooled over the three targets: how redundant is each method? ---")
print("%-15s %-5s %6s %7s %8s" % ("method", "cat", "raw", "unique", "raw/uniq"))
for k in sorted(agg):
    rw, un = agg[k]
    print("%-15s %-5s %6d %7d %8s" % (k[0], k[1], rw, un, ("%.1fx" % (rw / un)) if un else "n/a"))
