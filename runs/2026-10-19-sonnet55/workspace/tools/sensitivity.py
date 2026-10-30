#!/usr/bin/env python3
"""Sensitivity of unique-success counts to the merge threshold, from results/cluster_cache/*.npz (no recomputation of structures).
usage: sensitivity.py TARGET COMMON_GPUH     -> prints unique successes per method/category at COMMON_GPUH for TM thresholds 0.4..0.8
Counts at COMMON_GPUH use only chunks whose completion GPU-h (results/curves.csv) is <= COMMON_GPUH; clusters are recomputed on that subset.
"""
import csv, sys
from pathlib import Path
import numpy as np
RES = Path("/Users/gustave/hw6-run/workspace/results")
THRS = [0.4, 0.5, 0.6, 0.7, 0.8]      # source: chosen by me, no external source (0.5 is the primary threshold used in the report)

def comps(idx, S, T, thr):
    parent = {i: i for i in idx}
    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a in idx:
        for b in idx:
            if a < b and T[a, b] > 0 and S[a, b] >= thr:
                ra, rb = f(a), f(b)
                if ra != rb: parent[ra] = rb
    return len({f(i) for i in idx})

def main(target, common):
    gp = {}
    for r in csv.DictReader(open(RES / "curves.csv")):
        gp[r["chunk"]] = float(r["cum_gpu_h"])
    print(f"{target} at {common} GPU-h; unique successes by TM merge threshold {THRS}")
    for m in ["independent", "beam", "fk", "mcts", "refine"]:
        for cat in ["native", "mpnn"]:
            f = RES / "cluster_cache" / f"{target}_{m}_{cat}.npz"
            if not f.exists():
                print(f"  {m:12s} {cat:7s} (no cache: fewer than 2 successes)"); continue
            z = np.load(f, allow_pickle=True)
            ids, S, T = z["ids"], z["S"], z["T"]
            idx = [i for i, s in enumerate(ids) if gp[s.split("|")[0]] <= common]
            print(f"  {m:12s} {cat:7s} " + "  ".join(f"{thr}:{comps(idx, S, T, thr):3d}" for thr in THRS) + f"   (successful sequences used: {len(idx)})")

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))
