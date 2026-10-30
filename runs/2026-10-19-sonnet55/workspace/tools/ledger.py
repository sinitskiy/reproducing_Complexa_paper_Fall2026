#!/usr/bin/env python3
"""GPU-hour ledger from scheduler records, in COMPLETION order (S7, S11).

Reads job ids from the connector's jobs.jsonl, asks sacct for every one, SAVES sacct's stdout to
state/sacct_all_<utc>.txt, and writes results/ledger.csv. GPU-h = ElapsedRaw[s] x ngpu / 3600.
A job that has not ended has no End: it is listed as unfinished and charged its Elapsed so far (never skipped).
usage: ledger.py
"""
import csv, json, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, "/Users/gustave/hw6-run/agenticAI_with_GPUs/compute")
import connector  # noqa: E402

WS = Path("/Users/gustave/hw6-run/workspace")
JOBS = Path("/Users/gustave/hw6-run/agenticAI_with_GPUs/compute/jobs.jsonl")


def ngpu_from_tres(req: str) -> int:
    for f in req.split(","):
        if f.startswith("gres/gpu=") or f.startswith("gres/gpu:"):
            return int(f.split("=", 1)[1])
    return 0


def main() -> int:
    recs = [json.loads(l) for l in JOBS.read_text().splitlines() if l.strip()]
    ids = [r["job_id"] for r in recs]
    labels = {r["job_id"]: r.get("label", "") for r in recs}
    be = connector.load_runner(None)
    be.connect()
    fmt = "JobID,JobName%30,State,Start,End,Elapsed,ElapsedRaw,ReqTRES%80"
    proc = be._run(f"TZ=UTC sacct -j {','.join(ids)} --format={fmt} -P", check=True, timeout=300, action="cost")  # TZ=UTC so Start/End match the UTC stage timestamps in the jobs
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw = WS / "state" / f"sacct_all_{stamp}.txt"
    raw.write_text(proc.stdout, encoding="utf-8")
    lines = proc.stdout.strip().splitlines()
    head = lines[0].split("|")
    rows = []
    for l in lines[1:]:
        d = dict(zip(head, l.split("|")))
        if "." in d["JobID"]:
            continue
        if not d["ElapsedRaw"]:
            raise SystemExit(f"missing ElapsedRaw for {d['JobID']}: hard error (S12)")
        ng = ngpu_from_tres(d["ReqTRES"])
        el = int(d["ElapsedRaw"])
        rows.append({"job_id": d["JobID"], "name": d["JobName"], "state": d["State"], "start": d["Start"], "end": d["End"],
                     "elapsed_s": el, "ngpu": ng, "gpu_hours": el * ng / 3600.0, "label": labels.get(d["JobID"], "")})
    # completion order; unfinished (End Unknown) sort last
    rows.sort(key=lambda r: (r["end"] in ("Unknown", ""), r["end"]))
    cum = 0.0
    out = WS / "results" / "ledger.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["order", "job_id", "name", "state", "start", "end", "elapsed_s", "ngpu", "gpu_hours", "cumulative_gpu_hours", "label"])
        for i, r in enumerate(rows, 1):
            cum += r["gpu_hours"]
            w.writerow([i, r["job_id"], r["name"], r["state"], r["start"], r["end"], r["elapsed_s"], r["ngpu"],
                        f"{r['gpu_hours']:.6f}", f"{cum:.6f}", r["label"]])
            print(f"{i:>3} {r['job_id']:>10} {r['state']:<10} {r['elapsed_s']:>6}s x {r['ngpu']} GPU / 3600 = {r['gpu_hours']:.4f} GPU-h  cum={cum:.4f}  {r['name']}")
    print(f"\nTOTAL {cum:.4f} GPU-h over {len(rows)} jobs (sacct saved: {raw.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
