#!/usr/bin/env python3
"""Markdown tables for RUN_REPORT.md, written to results/tables/*.md. Run after analyze_core, build_results and ledger.

Per-candidate table convention (stated in the report): one row per candidate per category. For the ProteinMPNN category a candidate has up to 8
sequences; the row shows the values of ONE sequence on which all three numbers were measured together: the passing sequence with the lowest
interface pAE if any sequence passes, otherwise the sequence with the lowest interface pAE. Every sequence's numbers are in results/seq_rows.csv.
"""
import math
import sys
from pathlib import Path
import pandas as pd

RES = Path("/Users/gustave/hw6-run/workspace/results")
OUT = RES / "tables"
OUT.mkdir(exist_ok=True)
TIER = {"TrkA": "easy", "IFNAR2": "medium", "VEGFA": "hard"}
LABEL = {"independent": "1 independent sampling", "beam": "2 beam search", "fk": "3 steered resampling (fk-steering)",
         "mcts": "4 tree search (mcts)", "refine": "5 model-seeded refinement, repo-internal variant"}
METHODS = ["independent", "beam", "fk", "mcts", "refine"]


def md(df, floatfmt="{:.3f}"):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(floatfmt.format(v) if isinstance(v, float) and not math.isnan(v) else ("" if (isinstance(v, float) and math.isnan(v)) else str(v)))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(targets):
    seq = pd.read_csv(RES / "seq_rows.csv")
    seq = seq[seq["target"].isin(targets)]
    for c in ["success", "pass_ipAE", "pass_pLDDT", "pass_scRMSD", "on_threshold"]:
        seq[c] = seq[c].astype(str).eq("True")
    curves = pd.read_csv(RES / "curves.csv")
    mb = pd.read_csv(RES / "matched_budget.csv")
    cs = pd.read_csv(RES / "cluster_stats.csv")

    # 1 matched budget
    t = mb.copy()
    t["method"] = t["method"].map(LABEL)
    t["arithmetic"] = t.apply(lambda r: f"{int(r['elapsed_s'])} s x 1 GPU / 3600 = {r['spent_gpu_h']:.4f} GPU-h", axis=1)
    t["unused_GPU-h"] = t["allowance_gpu_h"] - t["spent_gpu_h"]
    (OUT / "matched_budget.md").write_text(md(t[["target", "method", "job", "job_id", "state", "allowance_gpu_h", "arithmetic", "unused_GPU-h", "chunks", "candidates"]]))

    # 2 curve tables (completion order)
    for tg in targets:
        for cat in ["native", "mpnn"]:
            c = curves[(curves["target"] == tg) & (curves["category"] == cat)].copy()
            c = c.sort_values(["method", "cum_gpu_h"])
            c["method"] = c["method"].map(LABEL)
            c = c.rename(columns={"cum_gpu_h": "cumulative_GPU-h", "unique_successes": "unique_successes", "cum_success_sequences": "success_sequences_so_far", "cum_candidates": "candidates_so_far"})
            (OUT / f"curve_{tg}_{cat}.md").write_text(md(c[["method", "chunk", "cumulative_GPU-h", "candidates_so_far", "success_sequences_so_far", "unique_successes"]], "{:.4f}"))

    # 3 cluster stats
    c = cs[cs["target"].isin(targets)].copy()
    c["method"] = c["method"].map(LABEL)
    c["clusters"] = c.apply(lambda r: "clustering not exercised (fewer than 2 successes)" if not r["exercised"] else int(r["clusters"]), axis=1)
    (OUT / "cluster_stats.md").write_text(md(c[["target", "method", "category", "successes_sequences", "pairs", "compared_structurally", "uncomparable", "merges", "clusters"]]))

    # 4 metric ranges and pass rates (the thresholds must discriminate)
    rows = []
    for (tg, cat), g in seq.groupby(["target", "category"]):
        rows.append(dict(target=tg, category=cat, sequences=len(g), pLDDT_min=g.pLDDT.min(), pLDDT_max=g.pLDDT.max(), ipAE_A_min=g.ipAE_A.min(), ipAE_A_max=g.ipAE_A.max(),
                         scRMSD_min=g.scRMSD.min(), scRMSD_max=g.scRMSD.max(), pass_ipAE=g.pass_ipAE.mean(), pass_pLDDT=g.pass_pLDDT.mean(), pass_scRMSD=g.pass_scRMSD.mean(),
                         pass_all=g.success.mean()))
    (OUT / "metric_ranges.md").write_text(md(pd.DataFrame(rows), "{:.3f}"))

    # 5 ties on thresholds
    tie = seq[seq["on_threshold"]].copy()
    tie["repo_convention_success"] = (tie.ipAE_A <= 7.0) & (tie.pLDDT >= 0.9) & (tie.scRMSD < 1.5)
    tie["method"] = tie["method"].map(LABEL)
    cols = ["target", "method", "category", "chunk", "candidate", "seq_index", "pLDDT", "ipAE_A", "scRMSD", "success", "repo_convention_success"]
    (OUT / "threshold_ties.md").write_text(md(tie[cols], "{:.4f}") if len(tie) else "none\n")

    # 6 per-candidate tables
    for (tg, m, cat), g in seq.groupby(["target", "method", "category"]):
        rows = []
        for (chunk, cand), h in g.groupby(["chunk", "candidate"]):
            ok = h[h.success]
            b = (ok if len(ok) else h).sort_values("ipAE_A").iloc[0]
            rows.append(dict(candidate_id=cand, chunk=chunk, binder_len=int(b.binder_len), seqs=len(h), seqs_passing=int(h.success.sum()),
                             shown_seq=int(b.seq_index), ipAE_A=b.ipAE_A, pLDDT=b.pLDDT, scRMSD_A=b.scRMSD, success=bool(b.success)))
        pd.DataFrame(rows).to_csv(OUT / f"candidates_{tg}_{m}_{cat}.csv", index=False)
    # one markdown file per target holding all candidate tables
    for tg in targets:
        parts = []
        for m in METHODS:
            for cat in ["native", "mpnn"]:
                f = OUT / f"candidates_{tg}_{m}_{cat}.csv"
                if f.exists():
                    d = pd.read_csv(f)
                    parts.append(f"#### {tg} ({TIER[tg]}) - {LABEL[m]} - {'native (self) sequence' if cat == 'native' else 'ProteinMPNN redesign'}  ({len(d)} candidates)\n\n" + md(d, "{:.3f}"))
        (OUT / f"candidates_{tg}.md").write_text("\n".join(parts))

    # 7 ledger (completion order, all jobs incl. CPU-only and failed) with arithmetic
    lg = pd.read_csv(RES / "ledger.csv")
    lg["arithmetic"] = lg.apply(lambda r: f"{int(r['elapsed_s'])} s x {int(r['ngpu'])} GPU / 3600 = {r['gpu_hours']:.4f}", axis=1)
    lg["cumulative_GPU-h"] = lg["cumulative_gpu_hours"]
    lg["what"] = lg["label"].fillna("")
    (OUT / "ledger.md").write_text(md(lg[["order", "job_id", "name", "state", "end", "arithmetic", "cumulative_GPU-h", "what"]], "{:.4f}"))

    # 8 seeds and lengths
    import json
    ln = json.load(open(RES.parent / "state" / "lengths.json"))
    jd = [json.loads(l) for l in open(RES.parent / "state" / "jobs_defined.jsonl") if l.strip()]
    rows = []
    for d in jd:
        if d["mode"] != "pair":
            continue
        sp = d["spec"][0]
        rows.append(dict(job=d["job"], target=sp["target"], method=LABEL[sp["method"]], repeats_per_chunk=sp["nsamples_per_chunk"],
                         seed0=sp["seed0"], seed_of_chunk_k="seed0 + k", allowance_GPU_h=sp["allowance_gpu_h"]))
    (OUT / "seeds_and_chunks.md").write_text(md(pd.DataFrame(rows), "{:.1f}"))
    lens = pd.DataFrame([dict(target=t, tier=TIER[t], lengths_in_chunk_order=", ".join(map(str, v)), table_range=f"{ln['ranges'][t][0]}-{ln['ranges'][t][1]}") for t, v in ln["lengths"].items()])
    (OUT / "lengths.md").write_text(md(lens))
    print("wrote tables to", OUT, [p.name for p in sorted(OUT.glob("*.md"))])


if __name__ == "__main__":
    main(sys.argv[1:] or ["TrkA"])
