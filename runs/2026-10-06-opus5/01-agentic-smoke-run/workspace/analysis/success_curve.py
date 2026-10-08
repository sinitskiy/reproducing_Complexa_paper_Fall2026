#!/usr/bin/env python3
"""Unique successes as a running function of cumulative GPU-hours, completion order.

Cumulative GPU-hours at a success = (GPU-hours charged by every job that finished
before this job) + (seconds from this job's Slurm Start to that fold's file mtime)/3600.
The first term comes from `connector.py ledger`; the second from the `%T@` mtimes the
job script prints and from `sacct Start`. Both are recorded, not estimated.

Completion order, not score order: a fold is charged at the moment it was written.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"

# --- recorded job facts -----------------------------------------------------
# prior_cumul_gpu_h: cumulative GPU-hours from `connector.py ledger` for every run that
#                    finished BEFORE this job (ledger sorts by end time).
JOBS = [
    {"id": "10876658", "label": "N=8",  "log": RESULTS / "main" / "cx-gpu-main_10876658.out",
     "start": "2026-10-06T16:29:47-04:00",   # source: sacct -j 10876658 --format=Start
     "elapsed_s": 644,                        # source: sacct Elapsed 00:10:44
     "prior_cumul_gpu_h": 0.3919,             # source: connector.py ledger
     "run": "main_bon"},
    {"id": "10877338", "label": "N=32", "log": RESULTS / "main32" / "cx-gpu-main32_10877338.out",
     "start": "2026-10-06T16:59:52-04:00",   # source: sacct -j 10877338 --format=Start
     "elapsed_s": 2310,                       # source: sacct Elapsed 00:38:30
     "prior_cumul_gpu_h": 0.5708,             # source: connector.py ledger
     "run": "main_bon32"},
]

# Successful (candidate-dir, sequence-file) pairs and their cluster id, from
# per_sequence_success.py + cluster_successes.py. Cluster ids are the POOLED ones.
SUCCESSES = {
    "mpnn": [
        # (job id, folded-pdb basename, pooled cluster id)
        ("10876658", "job_0_n_153_id_0_bon_orig4_r0_mpnn_seq_2_model1.pdb", "M-a"),
        ("10876658", "job_0_n_153_id_0_bon_orig4_r0_mpnn_seq_4_model1.pdb", "M-a"),
        ("10876658", "job_0_n_153_id_0_bon_orig4_r0_mpnn_seq_5_model1.pdb", "M-a"),
        ("10876658", "job_0_n_153_id_0_bon_orig4_r0_mpnn_seq_6_model1.pdb", "M-a"),
        ("10876658", "job_0_n_153_id_0_bon_orig4_r0_mpnn_seq_7_model1.pdb", "M-a"),
        ("10876658", "job_0_n_174_id_0_bon_orig2_r0_mpnn_seq_4_model1.pdb", "M-b"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_0_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_2_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_3_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_4_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_5_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_6_model1.pdb", "M-c"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_mpnn_seq_7_model1.pdb", "M-c"),
        ("10877338", "job_0_n_169_id_0_bon_orig7_r0_mpnn_seq_1_model1.pdb", "M-d"),
        ("10877338", "job_0_n_169_id_0_bon_orig7_r0_mpnn_seq_2_model1.pdb", "M-d"),
        ("10877338", "job_0_n_157_id_0_bon_orig14_r0_mpnn_seq_6_model1.pdb", "M-e"),
        ("10877338", "job_0_n_174_id_0_bon_orig2_r0_mpnn_seq_6_model1.pdb", "M-f"),
    ],
    "self": [
        ("10877338", "job_0_n_153_id_0_bon_orig4_r0_self_seq_8_model1.pdb", "S-a"),
        ("10877338", "job_0_n_159_id_0_bon_orig13_r0_self_seq_8_model1.pdb", "S-b"),
        ("10877338", "job_0_n_182_id_0_bon_orig13_r0_self_seq_8_model1.pdb", "S-c"),
    ],
}

MTIME = re.compile(r"^(\d{10})\.(\d+)\s+(\d+)\s+(/scratch\S+)$")


def fold_mtimes(log: Path, run: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = MTIME.match(line)
        if not m:
            continue
        path = m.group(4)
        if f"_{run}/" in path and "/AF2/" in path and path.endswith("_model1.pdb"):
            out[path.rsplit("/", 1)[1]] = float(m.group(1) + "." + m.group(2)[:6])
    return out


def main() -> int:
    starts = {j["id"]: dt.datetime.fromisoformat(j["start"]).timestamp() for j in JOBS}
    priors = {j["id"]: j["prior_cumul_gpu_h"] for j in JOBS}
    mt: dict[str, float] = {}
    for j in JOBS:
        for name, ts in fold_mtimes(j["log"], j["run"]).items():
            mt[(j["id"], name)] = ts

    for cat, rows in SUCCESSES.items():
        print(f"\n================ category: {cat} ================")
        pts = []
        for jid, name, cl in rows:
            ts = mt.get((jid, name))
            if ts is None:
                print(f"  ! no mtime recorded for {jid}/{name}")
                continue
            off = ts - starts[jid]
            pts.append((priors[jid] + off / 3600.0, jid, name, cl, off))
        pts.sort()   # completion order == increasing cumulative GPU-hours
        seen: set[str] = set()
        print(f"{'cumul GPU-h':>12}  {'job':>9}  {'+s into job':>11}  {'cluster':>7}  "
              f"{'unique':>6}  arithmetic")
        for cum, jid, name, cl, off in pts:
            new = cl not in seen
            seen.add(cl)
            print(f"{cum:12.4f}  {jid:>9}  {off:11.1f}  {cl:>7}  {len(seen):6d}  "
                  f"{priors[jid]:.4f} + {off:.1f} s / 3600 = {cum:.4f}")
        print(f"  final unique successes ({cat}): {len(seen)} "
              f"from {len(pts)} successful sequences")
    # end-of-run totals
    last = JOBS[-1]
    total = last["prior_cumul_gpu_h"] + last["elapsed_s"] / 3600.0
    print(f"\ntotal GPU-hours charged after the last job: "
          f"{last['prior_cumul_gpu_h']:.4f} + {last['elapsed_s']} s / 3600 = {total:.4f} GPU-h")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
