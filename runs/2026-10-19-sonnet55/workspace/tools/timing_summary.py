#!/usr/bin/env python3
"""Measured timing (H200, fp32 with TF32 matmuls allowed) from the repo's own timer files and logs, over fetched production jobs.

usage: timing_summary.py JOB [JOB ...]  -> results/timing_summary.csv + printed table + reward-event spacing
 * generation_time, evaluation_time, nsamples: inference/*_<chunk>/timing_*.csv (written by the repo's generate.py / evaluate.py).
   nsamples = number of final samples emitted by the generation step (= candidates evaluated).
 * in-loop reward: spacing between consecutive `AF2RewardModel score results` log lines in logs/generate_*_<chunk>_Y*.log.
   Spacings < 3 s are bursts of rewards at an already-compiled binder length; they are reported separately from larger gaps.
"""
import csv, re, statistics as st, sys
from datetime import datetime
from pathlib import Path
RES = Path("/Users/gustave/hw6-run/workspace/results")
PAT = re.compile(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3})\]\[proteinfoundation\.rewards\.alphafold2_reward\]\[INFO\] - AF2RewardModel score results")

def main(jobs):
    rows, spac = [], {}
    for job in jobs:
        for g in sorted((RES / job).glob("Proteina-Complexa/inference/*/timing_*.csv")):
            chunk = g.parent.name.split("_" + {"tr": "33_TrkA", "ir": "04_IFNAR2", "vg": "36_VEGFA"}[job[:2]] + "_")[1]
            tr = list(csv.DictReader(g.open()))[-1]
            if "generation_time" not in tr:
                continue
            n = int(tr["nsamples"])
            rows.append(dict(job=job, chunk=chunk, nsamples=n, generation_s=float(tr["generation_time"]), evaluation_s=float(tr["evaluation_time"] or "nan"),
                             gen_s_per_sample=float(tr["generation_time"]) / n, eval_s_per_cand=float(tr["evaluation_time"]) / n))
        ts = []
        for lg in sorted((RES / job).glob("Proteina-Complexa/logs/generate_*.log")):
            prev = None
            for line in lg.read_text(errors="replace").splitlines():
                m = PAT.search(line)
                if m:
                    t = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S,%f").timestamp()
                    if prev is not None:
                        ts.append(t - prev)
                    prev = t
        spac[job] = ts
    with (RES / "timing_summary.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{'job':10s} {'chunks':>6s} {'med gen_s/sample':>16s} {'med eval_s/cand':>15s} | reward events: {'bursts<3s':>9s} {'median burst s':>14s} {'gaps>=3s':>8s}")
    for job in jobs:
        r = [x for x in rows if x["job"] == job]
        s = spac[job]
        b = [x for x in s if x < 3.0]
        print(f"{job:10s} {len(r):6d} {st.median(x['gen_s_per_sample'] for x in r):16.2f} {st.median(x['eval_s_per_cand'] for x in r):15.2f} | {'':>20s}{len(b):9d} {(st.median(b) if b else float('nan')):14.2f} {len(s)-len(b):8d}")

if __name__ == "__main__":
    main(sys.argv[1:])
