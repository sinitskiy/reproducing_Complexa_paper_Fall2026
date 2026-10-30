#!/usr/bin/env python3
"""Per-sequence success evaluation (PROJECT.md §Evaluation pipeline, steps 3-4) from fetched binder_results CSVs.

usage: analyze_core.py JOB [JOB ...]     (reads results/JOB/, writes results/seq_rows.csv and prints scale diagnostics)

Rules implemented (each with its source):
  * A candidate is identified by the on-disk stem of its `pdb_path` (e.g. job_0_n_177_id_0_single_orig1), NEVER by row
    position or `id_gen` (the dry run's positional index did not match disk ids).             source: PROJECT.md §Report
  * One row per SEQUENCE. Native category = `self_*`, redesign category = `mpnn_*` (8 sequences). Kept separate always. source: PROJECT.md §Evaluation step 1
  * Success needs, on the SAME sequence index k:  ipAE_A < 7  AND  pLDDT > 0.9  AND  binder_scRMSD < 1.5   (all strict).
        thresholds: PROJECT.md §Evaluation step 4.  Strictness: PROJECT.md ("`>` is strict").
  * ipAE_A = stored i_pAE x 31. Factor verified in repo: community_models/colabdesign/af/loss.py `get_pae(outputs) / 31.0`,
        and repo rule `ipae * 31 <= 7` (refolded_structure_utils.py:131).
  * pLDDT: if the observed max is > 1.5 the column is 0-100 and is divided by 100; otherwise it is already 0-1. Reported.
  * Any value exactly on a threshold is flagged (`on_threshold`), and the convention applied is strict.
"""
import ast, csv, json, math, sys
from pathlib import Path

WS = Path("/Users/gustave/hw6-run/workspace")
IPAE_FACTOR = 31.0     # source: repo community_models/colabdesign/af/loss.py (get_pae / 31.0); repo analyze default scale 31.0
IPAE_MAX = 7.0         # source: PROJECT.md §Evaluation step 4
PLDDT_MIN = 0.9        # source: PROJECT.md §Evaluation step 4
SCRMSD_MAX = 1.5       # source: PROJECT.md §Evaluation step 4


def parse_list(cell: str) -> list:
    v = ast.literal_eval(cell)
    if not isinstance(v, (list, tuple)):
        raise ValueError(f"expected a list column, got {cell[:60]!r}")
    return list(v)


def chunk_of(dirname: str, chunk_names: list) -> str:
    hits = [c for c in chunk_names if dirname.endswith("_" + c)]
    if len(hits) != 1:
        raise SystemExit(f"cannot attribute {dirname} to exactly one chunk among {chunk_names}: {hits}")
    return hits[0]


def load_meta():
    """chunk -> (job, method, target, mode, seed) from state/jobs_defined.jsonl"""
    meta = {}
    for line in (WS / "state" / "jobs_defined.jsonl").read_text().splitlines():
        d = json.loads(line)
        if d["mode"] == "calib":
            for s in d["spec"]:
                meta[s["chunk"]] = dict(job=d["job"], method=s["method"], target=s["target"], mode=s["mode"], seed=s["seed"])
        else:
            s = d["spec"][0]
            meta[("pair", d["job"])] = dict(job=d["job"], method=s["method"], target=s["target"], mode="full", seed0=s["seed0"])
    return meta


def main(jobs):
    meta = load_meta()
    rows, scale = [], {"plddt": [], "ipae_stored": [], "scrmsd": []}
    for job in jobs:
        jd = WS / "results" / job
        chunk_dirs = sorted(p.name for p in (jd / "chunks" / job).iterdir() if p.is_dir()) if (jd / "chunks" / job).exists() else []
        for csvp in sorted(jd.glob("Proteina-Complexa/evaluation_results/*/binder_results_*.csv")):
            dirname = csvp.parent.name
            chunk = chunk_of(dirname, chunk_dirs)
            m = meta.get(chunk) or meta.get(("pair", job))
            if m is None:
                raise SystemExit(f"no metadata for chunk {chunk} (job {job})")
            seed = m.get("seed") if "seed" in m else m["seed0"] + int(chunk.rsplit("_c", 1)[1])
            for r in csv.DictReader(csvp.open()):
                cid = Path(r["pdb_path"]).stem                     # on-disk candidate identity
                for cat, pre in (("native", "self"), ("mpnn", "mpnn")):
                    pl = parse_list(r[f"{pre}_complex_pLDDT_all"])
                    ip = parse_list(r[f"{pre}_complex_i_pAE_all"])
                    sc = parse_list(r[f"{pre}_binder_scRMSD_all"])
                    seqs = parse_list(r[f"{pre}_sequence_all"]) if f"{pre}_sequence_all" in r else [None] * len(pl)
                    pdbs = parse_list(r[f"{pre}_complex_pdb_path_all"])
                    if not (len(pl) == len(ip) == len(sc) == len(seqs) == len(pdbs) > 0):
                        raise SystemExit(f"{cid} {cat}: per-sequence lists differ in length "
                                         f"{len(pl)},{len(ip)},{len(sc)},{len(seqs)},{len(pdbs)}")
                    for k in range(len(pl)):
                        for name, v in (("pLDDT", pl[k]), ("i_pAE", ip[k]), ("scRMSD", sc[k])):
                            if v is None or (isinstance(v, float) and math.isnan(v)):
                                raise SystemExit(f"NaN/None {name} for {cid} {cat} seq {k}: hard error (S10/S12)")
                        scale["plddt"].append(pl[k]); scale["ipae_stored"].append(ip[k]); scale["scrmsd"].append(sc[k])
                        rows.append(dict(job=job, chunk=chunk, method=m["method"], target=m["target"], seed=seed,
                                         candidate=cid, binder_len=int(r["L"]), category=cat, seq_index=k,
                                         pLDDT_raw=pl[k], ipAE_stored=ip[k], scRMSD=sc[k], sequence=seqs[k],
                                         complex_pdb=pdbs[k]))
    if not rows:
        raise SystemExit("no rows loaded")
    plddt_max = max(scale["plddt"])
    plddt_div = 100.0 if plddt_max > 1.5 else 1.0
    for r in rows:
        r["pLDDT"] = r["pLDDT_raw"] / plddt_div
        r["ipAE_A"] = r["ipAE_stored"] * IPAE_FACTOR
        c1, c2, c3 = r["ipAE_A"] < IPAE_MAX, r["pLDDT"] > PLDDT_MIN, r["scRMSD"] < SCRMSD_MAX
        r["pass_ipAE"], r["pass_pLDDT"], r["pass_scRMSD"] = c1, c2, c3
        r["success"] = bool(c1 and c2 and c3)                      # same sequence, all three (strict)
        r["on_threshold"] = (math.isclose(r["ipAE_A"], IPAE_MAX, abs_tol=1e-9) or math.isclose(r["pLDDT"], PLDDT_MIN, abs_tol=1e-9)
                             or math.isclose(r["scRMSD"], SCRMSD_MAX, abs_tol=1e-9))
    out = WS / "results" / "seq_rows.csv"
    fields = ["job", "chunk", "method", "target", "seed", "candidate", "binder_len", "category", "seq_index", "pLDDT_raw", "pLDDT",
              "ipAE_stored", "ipAE_A", "scRMSD", "pass_ipAE", "pass_pLDDT", "pass_scRMSD", "success", "on_threshold", "sequence", "complex_pdb"]
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    n_succ = sum(r["success"] for r in rows)
    print(f"sequence rows: {len(rows)}  candidates: {len({(r['chunk'], r['candidate']) for r in rows})}  successes (sequence-level): {n_succ}")
    print(f"pLDDT observed raw min/max = {min(scale['plddt'])}/{plddt_max}  -> divisor applied: {plddt_div} (0-1 scale if 1.0)")
    print(f"i_pAE stored min/max = {min(scale['ipae_stored']):.4f}/{max(scale['ipae_stored']):.4f}  -> x{IPAE_FACTOR} = "
          f"{min(scale['ipae_stored'])*IPAE_FACTOR:.2f}/{max(scale['ipae_stored'])*IPAE_FACTOR:.2f} A")
    print(f"binder scRMSD min/max = {min(scale['scrmsd']):.3f}/{max(scale['scrmsd']):.3f} A")
    print(f"sequences exactly on a threshold: {sum(r['on_threshold'] for r in rows)}")
    for r in rows:
        pass
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
