#!/usr/bin/env python3
"""Chunk-bootstrap of 'candidates with >=1 successful sequence per GPU-hour' per (target, method, category).

usage: bootstrap.py JOB [JOB ...]   -> results/bootstrap_rates.csv and printed table
 * unit = one chunk (one pinned length, one seed). cost = chunk duration in s from stages.tsv (done epoch minus previous done epoch;
   the first chunk also contains the job's attestation/start-up, as in the ledger).  rate = sum(successful candidates) / (sum(cost) / 3600).
 * 95% interval = 2.5th and 97.5th percentile of B=4000 resamples of chunks with replacement (seeded). It reflects chunk-to-chunk
   variation (length, seed) within one run; it does NOT capture variation of a repeat of the whole experiment, and chunks of one method share
   a method-level setup, so it is an optimistic interval.
"""
import csv, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
RES = Path("/Users/gustave/hw6-run/workspace/results")
B = 4000          # source: chosen by me, no external source
SEED = 7          # source: chosen by me, no external source

def main(jobs):
    rows = list(csv.DictReader(open(RES / "seq_rows.csv")))
    ok = defaultdict(lambda: defaultdict(set))
    for r in rows:
        if r["job"] in jobs and r["success"] == "True":
            ok[(r["target"], r["method"], r["category"])][r["chunk"]].add(r["candidate"])
    meta = {}
    for r in rows:
        if r["job"] in jobs:
            meta[(r["target"], r["method"])] = r["job"]
    rng = np.random.default_rng(SEED)
    out = []
    for (t, m), job in sorted(meta.items()):
        stg = [l.rstrip("\n").split("\t") for l in (RES / job / "chunks" / job / "stages.tsv").read_text().splitlines() if l.strip()]
        first = float(stg[0][3]); done = sorted((float(e), c) for c, s, k, e in stg if s == "done")
        prev, dur = first, {}
        for e, c in done:
            dur[c] = e - prev; prev = e
        chunks = [c for _, c in done]
        for cat in ("native", "mpnn"):
            succ = np.array([len(ok[(t, m, cat)].get(c, ())) for c in chunks], float)
            cost = np.array([dur[c] for c in chunks], float)
            rate = succ.sum() / (cost.sum() / 3600.0)
            bs = []
            for _ in range(B):
                ix = rng.integers(0, len(chunks), len(chunks))
                bs.append(succ[ix].sum() / (cost[ix].sum() / 3600.0))
            lo, hi = np.percentile(bs, [2.5, 97.5])
            out.append(dict(target=t, method=m, category=cat, chunks=len(chunks), successful_candidates=int(succ.sum()), chunk_cost_h=cost.sum() / 3600.0,
                            rate_per_gpu_h=rate, ci_lo=lo, ci_hi=hi))
    with (RES / "bootstrap_rates.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    for t in ["TrkA", "IFNAR2", "VEGFA"]:
        for cat in ("native", "mpnn"):
            print(f"{t} {cat}: successful candidates per GPU-h [95% chunk-bootstrap]")
            for r in [x for x in out if x["target"] == t and x["category"] == cat]:
                print(f"   {r['method']:12s} {r['rate_per_gpu_h']:7.1f}  [{r['ci_lo']:6.1f}, {r['ci_hi']:6.1f}]  ({r['successful_candidates']} successful candidates / {r['chunk_cost_h']:.2f} GPU-h over {r['chunks']} chunks)")

if __name__ == "__main__":
    main(set(sys.argv[1:]))
