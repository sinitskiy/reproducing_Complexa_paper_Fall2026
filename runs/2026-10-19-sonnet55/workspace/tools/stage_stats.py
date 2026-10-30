#!/usr/bin/env python3
"""Per-method, per-target measured stage wall time and peak GPU memory over all production chunks (H200, fp32 with TF32 allowed).

usage: stage_stats.py JOB [JOB ...]  -> results/stage_stats.csv and a printed table
 * wall time of `generate` and `evaluate` stages: stages.tsv epochs (UTC, recorded by the job script).
 * peak memory: max nvidia-smi memory.used inside each stage window (telemetry.csv, node-local time; UTC offset inferred per job by
   aligning the first sample with the first stage epoch, whole hours only).
 * candidates per chunk: rows in binder_results CSV. s/candidate = stage wall / candidates (stage wall includes ~30-40 s of process start-up).
"""
import csv, sys
from datetime import datetime, timezone
from pathlib import Path
RES = Path("/Users/gustave/hw6-run/workspace/results")

def main(jobs):
    out = []
    for job in jobs:
        jd = RES / job
        stg = [l.rstrip("\n").split("\t") for l in (jd / "chunks" / job / "stages.tsv").read_text().splitlines() if l.strip()]
        t0 = float(stg[0][3])
        tel = []
        with (jd / "chunks" / job / "telemetry.csv").open() as fh:
            rd = csv.reader(fh); next(rd)
            for r in rd:
                if len(r) >= 6 and r[0].strip():
                    tel.append((datetime.strptime(r[0].strip(), "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=timezone.utc).timestamp(), float(r[4]), float(r[3])))
        off = round((tel[0][0] - t0) / 3600.0) * 3600.0
        tel = [(t - off, m, u) for t, m, u in tel]
        ev = {(c, s, k): float(t) for c, s, k, t in stg}
        chunks = sorted({c for c, s, k, t in stg if c != "JOB"})
        for c in chunks:
            ncand = 0
            f = list(jd.glob(f"Proteina-Complexa/evaluation_results/*_{c}/binder_results_*.csv"))
            if f:
                ncand = sum(1 for _ in csv.DictReader(f[0].open()))
            for stage in ("generate", "evaluate"):
                a, b = ev.get((c, stage, "start")), ev.get((c, stage, "end"))
                if a is None or b is None:
                    continue
                win = [(m, u) for t, m, u in tel if a <= t <= b]
                out.append(dict(job=job, chunk=c, stage=stage, wall_s=b - a, candidates=ncand, peak_mib=max(m for m, u in win), mean_util=sum(u for m, u in win) / len(win)))
    with (RES / "stage_stats.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    import statistics as st
    print(f"{'job':10s} {'stage':9s} {'chunks':>6s} {'median wall s':>13s} {'median cand':>11s} {'median s/cand':>13s} {'peak MiB (max)':>14s} {'mean GPU util %':>15s}")
    for job in jobs:
        for stage in ("generate", "evaluate"):
            r = [x for x in out if x["job"] == job and x["stage"] == stage]
            if not r: continue
            spc = [x["wall_s"] / x["candidates"] for x in r if x["candidates"]]
            print(f"{job:10s} {stage:9s} {len(r):6d} {st.median(x['wall_s'] for x in r):13.0f} {st.median(x['candidates'] for x in r):11.0f} {(st.median(spc) if spc else float('nan')):13.1f} {max(x['peak_mib'] for x in r):14.0f} {st.mean(x['mean_util'] for x in r):15.1f}")

if __name__ == "__main__":
    main(sys.argv[1:])
