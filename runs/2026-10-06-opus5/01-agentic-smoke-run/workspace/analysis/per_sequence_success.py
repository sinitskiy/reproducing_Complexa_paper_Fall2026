#!/usr/bin/env python3
"""Apply the brief's success rule per SEQUENCE, not per metric.

The repo's `{seq}_complex_i_pAE` / `_pLDDT` / `binder_scRMSD` columns are
per-candidate bests taken metric by metric (EVALUATION_METRICS.md: "Best
interface PAE", "Best overall pLDDT"), so a candidate can show a passing value
in all three columns without any single sequence passing all three. The brief
forbids that reading ("Not the best value of each metric taken from different
sequences"), so this script recomputes from the per-sequence `_all` columns.

Usage:  python per_sequence_success.py <job_log> [--out <dir>] [--run <run_name>]
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from parse_results import IPAE_MAX, IPAE_SCALE, PLDDT_MIN, SCRMSD_MAX, extract_csvs


def as_list(cell) -> list[float]:
    if isinstance(cell, list):
        return cell
    if isinstance(cell, str):
        try:
            v = ast.literal_eval(cell)
        except (ValueError, SyntaxError):
            return []
        return list(v) if isinstance(v, (list, tuple)) else [v]
    if pd.isna(cell):
        return []
    return [float(cell)]


def per_sequence_table(df: pd.DataFrame, seq: str) -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        ipae = as_list(r.get(f"{seq}_complex_i_pAE_all"))
        plddt = as_list(r.get(f"{seq}_complex_pLDDT_all"))
        scr = as_list(r.get(f"{seq}_binder_scRMSD_all"))
        n = min(len(ipae), len(plddt), len(scr))
        for k in range(n):
            raw = ipae[k] * IPAE_SCALE
            rows.append({
                "candidate": int(r["id_gen"]),
                "binder_len": int(r["L"]),
                "seq_type": seq,
                "seq_idx": k,
                "ipAE_raw": round(raw, 3),
                "ipAE_stored": ipae[k],
                "pLDDT_0to1": plddt[k],
                "scRMSD_A": round(scr[k], 3),
                "pass_ipAE": raw < IPAE_MAX,
                "pass_pLDDT": plddt[k] > PLDDT_MIN,
                "pass_scRMSD": scr[k] < SCRMSD_MAX,
            })
    out = pd.DataFrame(rows)
    if len(out):
        out["SUCCESS"] = out[["pass_ipAE", "pass_pLDDT", "pass_scRMSD"]].all(axis=1)
    return out


def main(argv: list[str]) -> int:
    log = Path(argv[0])
    outdir = Path(argv[argv.index("--out") + 1]) if "--out" in argv else log.parent
    csvs = extract_csvs(log.read_text(encoding="utf-8", errors="replace"))
    run = argv[argv.index("--run") + 1] if "--run" in argv else "main_bon"
    key = [k for k in csvs
           if k.endswith(f"{run}/binder_results_search_binder_local_pipeline_0.csv")]
    if not key:
        print(f"no {run} binder_results CSV in this log; CSVs present:")
        for k in csvs:
            print("   ", k)
        return 1
    df = csvs[key[0]]
    print(f"candidates: {len(df)}   binder lengths: {sorted(df['L'].tolist())}")

    frames = []
    for seq in ("self", "mpnn"):
        tab = per_sequence_table(df, seq)
        frames.append(tab)
        print(f"\n=== {seq}: {len(tab)} folded sequences over {tab['candidate'].nunique()} candidates ===")
        with pd.option_context("display.width", 220, "display.max_rows", 200):
            print(tab.to_string(index=False))
        ns = int(tab["SUCCESS"].sum())
        print(f"  per-sequence successes: {ns} / {len(tab)}")
        print(f"  candidates with >=1 successful sequence: "
              f"{tab.loc[tab['SUCCESS'], 'candidate'].nunique()} / {tab['candidate'].nunique()}")
        # what the repo's metric-wise-best columns would have claimed
        best = pd.DataFrame({
            "candidate": df["id_gen"],
            "ipAE_raw_best": df[f"{seq}_complex_i_pAE"] * IPAE_SCALE,
            "pLDDT_best": df[f"{seq}_complex_pLDDT"],
            "scRMSD_best": df[f"{seq}_binder_scRMSD"],
        })
        best["claimed_success"] = ((best.ipAE_raw_best < IPAE_MAX)
                                   & (best.pLDDT_best > PLDDT_MIN)
                                   & (best.scRMSD_best < SCRMSD_MAX))
        print(f"  for contrast, metric-wise-best columns would claim: "
              f"{int(best['claimed_success'].sum())} / {len(best)} candidates")

    allseq = pd.concat(frames, ignore_index=True)
    outdir.mkdir(parents=True, exist_ok=True)
    p = outdir / "per_sequence_metrics.csv"
    allseq.to_csv(p, index=False)
    print(f"\nwrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
