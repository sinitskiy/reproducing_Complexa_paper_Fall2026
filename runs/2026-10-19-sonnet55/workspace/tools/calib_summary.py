#!/usr/bin/env python3
"""Per-stage cost and peak-VRAM summary for a fetched job (measured, H200, fp32 with TF32 allowed).

usage: calib_summary.py JOB
For each chunk: stage wall seconds (stages.tsv epochs, UTC), the repo's own timer (timing_*.csv), startup overhead =
stage wall - repo timer, candidates produced, and peak GPU memory.used inside each stage window from telemetry.csv.
Telemetry timestamps are node-local; the UTC offset is inferred by aligning the first sample with the first stage epoch
(whole hours only) and printed, not assumed.
"""
import csv, sys
from datetime import datetime, timezone
from pathlib import Path

WS = Path("/Users/gustave/hw6-run/workspace")


def main(job):
    jd = WS / "results" / job
    stg = [l.rstrip("\n").split("\t") for l in (jd / "chunks" / job / "stages.tsv").read_text().splitlines() if l.strip()]
    stg = [(c, s, k, float(t)) for c, s, k, t in stg]
    t0 = stg[0][3]
    tel = []
    with (jd / "chunks" / job / "telemetry.csv").open() as fh:
        rd = csv.reader(fh)
        next(rd)
        for r in rd:
            if len(r) < 6 or not r[0].strip():
                continue
            tel.append((datetime.strptime(r[0].strip(), "%Y/%m/%d %H:%M:%S.%f"), float(r[4]), float(r[3])))
    first_local = tel[0][0].replace(tzinfo=timezone.utc).timestamp()
    off_h = round((first_local - t0) / 3600.0)
    print(f"telemetry local->UTC offset inferred = {off_h:+d} h (first sample vs first stage epoch, delta={first_local - t0 - off_h*3600:.1f}s)")
    tele = [(d.replace(tzinfo=timezone.utc).timestamp() - off_h * 3600, mem, util) for d, mem, util in tel]

    def peak(a, b):
        w = [m for t, m, u in tele if a <= t <= b]
        return (max(w) if w else float("nan"), len(w))

    chunks = []
    for c, s, k, t in stg:
        if c not in chunks and c != "JOB":
            chunks.append(c)
    print(f"{'chunk':<11}{'stage':<10}{'wall_s':>8}{'repo_s':>9}{'ovhd_s':>8}{'peakMiB':>9}{'n_samp':>7}  note")
    for c in chunks:
        ev = {(s, k): t for cc, s, k, t in stg if cc == c}
        ig = list(Path(jd / "Proteina-Complexa" / "inference").glob(f"*_{c}"))
        ie = list(Path(jd / "Proteina-Complexa" / "evaluation_results").glob(f"*_{c}"))
        gt = nsamp = et = None
        if ig and list(ig[0].glob("timing_*.csv")):
            row = list(csv.DictReader(list(ig[0].glob("timing_*.csv"))[0].open()))[-1]
            # generate-only runs write `total_time` (no generation_time/evaluation_time columns)
            gt, nsamp = float(row.get("generation_time") or row["total_time"]), int(row["nsamples"])
        if ie and list(ie[0].glob("timing_*.csv")):
            rows = list(csv.DictReader(list(ie[0].glob("timing_*.csv"))[0].open()))
            et = float(rows[-1].get("evaluation_time_s") or rows[-1].get("evaluation_time") or "nan") if rows else None
        ncand = None
        res = list(Path(jd / "Proteina-Complexa" / "evaluation_results").glob(f"*_{c}/binder_results_*.csv"))
        if res:
            ncand = sum(1 for _ in csv.DictReader(res[0].open()))
        if ("generate", "start") in ev:
            w = ev[("generate", "end")] - ev[("generate", "start")]
            pk, n = peak(ev[("generate", "start")], ev[("generate", "end")])
            print(f"{c:<11}{'generate':<10}{w:8.1f}{(gt if gt is not None else float('nan')):9.1f}{(w - gt) if gt is not None else float('nan'):8.1f}{pk:9.0f}{(nsamp or 0):7d}  samples requested (batch elements)")
        if ("evaluate", "start") in ev:
            w = ev[("evaluate", "end")] - ev[("evaluate", "start")]
            pk, n = peak(ev[("evaluate", "start")], ev[("evaluate", "end")])
            print(f"{c:<11}{'evaluate':<10}{w:8.1f}{(et if et is not None else float('nan')):9.1f}{(w - et) if et is not None else float('nan'):8.1f}{pk:9.0f}{(ncand or 0):7d}  candidates evaluated")
    print(f"\ntotal stage window = {stg[-1][3] - t0:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1])
