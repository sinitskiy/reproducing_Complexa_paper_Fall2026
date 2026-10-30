#!/usr/bin/env python3
"""Build curves, clustering stats and tables from fetched production jobs.

usage: build_results.py JOB [JOB ...]       (pair jobs, e.g. tr_indep tr_beam ...; run ledger.py first so results/ledger.csv is current)
Needs: results/seq_rows.csv (analyze_core.py over the same jobs) and the success PDBs (fetch_pdbs.py).

Definitions (R7: all derived):
  cumulative GPU-h at a chunk's completion = (chunk 'done' epoch - sacct Start epoch) x 1 GPU / 3600     [measured timestamps]
  unique successes at that point = connected components (cluster.py) among the successful sequences of chunks completed so far,
        recomputed on the prefix subset using the same pairwise scores.
  Points are at ACTUAL chunk completion instants (batch-granular: every candidate in a chunk completes together).
"""
import os
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')
import csv, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import cluster  # noqa: E402

WS = Path("/Users/gustave/hw6-run/workspace")
RES = WS / "results"


def utc_epoch(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()


def load_jobs(jobs):
    defs = {}
    for line in (WS / "state" / "jobs_defined.jsonl").read_text().splitlines():
        d = json.loads(line)
        if d["job"] in jobs:
            defs[d["job"]] = d
    ledger = {r["name"]: r for r in csv.DictReader(open(RES / "ledger.csv"))}
    info = {}
    for j in jobs:
        if j not in defs:
            raise SystemExit(f"job {j} not in jobs_defined.jsonl")
        if j not in ledger:
            raise SystemExit(f"job {j} not in ledger.csv (run ledger.py)")
        lg = ledger[j]
        if lg["start"] in ("Unknown", ""):
            raise SystemExit(f"job {j} has not started: {lg['state']}")
        partial = lg["end"] in ("Unknown", "")
        sp = defs[j]["spec"][0]
        stg = [l.rstrip("\n").split("\t") for l in (RES / j / "chunks" / j / "stages.tsv").read_text().splitlines() if l.strip()]
        done = {c: float(t) for c, s, k, t in stg if s == "done"}
        if partial:
            print(f"WARNING: {j} is still {lg['state']}: using its last completed chunk as the end (partial data)", file=sys.stderr)
        info[j] = dict(method=sp["method"], target=sp["target"], allowance=sp["allowance_gpu_h"], lengths=sp["lengths"],
                       start=utc_epoch(lg["start"]), end=(max(done.values()) if partial else utc_epoch(lg["end"])), elapsed_s=int(lg["elapsed_s"]),
                       state=lg["state"], job_id=lg["job_id"], done=done)
    return info


_COORDS = None


def _init_worker(coords):
    global _COORDS
    _COORDS = coords


def _row(i):
    return i, [(j,) + cluster.similarity_fast(_COORDS[i], _COORDS[j]) for j in range(i + 1, len(_COORDS))]


def pair_matrix(items, workers=7):
    """Pairwise structural similarity of all items (every pair scored by gapless-threading TM; parallel over rows)."""
    import multiprocessing as mp
    n = len(items)
    S = np.zeros((n, n)); T = np.zeros((n, n), dtype=int)
    coords = [cluster.binder_ca(it["path"], it["seq"])[1] for it in items]
    if n < 40:
        for i in range(n):
            for j in range(i + 1, n):
                s, tried = cluster.similarity_fast(coords[i], coords[j])
                S[i, j] = S[j, i] = s; T[i, j] = T[j, i] = tried
        return S, T
    with mp.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=(coords,)) as pool:
        for i, res in pool.imap_unordered(_row, range(n - 1), chunksize=1):
            for j, s, tried in res:
                S[i, j] = S[j, i] = s; T[i, j] = T[j, i] = tried
    return S, T


def components(idx, S, T):
    parent = {i: i for i in idx}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a in idx:
        for b in idx:
            if a < b and T[a, b] > 0 and S[a, b] >= cluster.TM_MERGE:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
    return len({find(i) for i in idx})


def main(jobs):
    info = load_jobs(jobs)
    rows = [r for r in csv.DictReader(open(RES / "seq_rows.csv")) if r["job"] in jobs]
    by = defaultdict(list)
    for r in rows:
        by[(r["target"], r["method"], r["category"])].append(r)
    curves, stats_rows, pair_rows = [], [], []
    for (target, method, cat), rs in sorted(by.items()):
        job = rs[0]["job"]
        inf = info[job]
        succ = [r for r in rs if r["success"] == "True"]
        items = [dict(id=f"{r['chunk']}|{r['candidate']}|{r['seq_index']}", path=str(RES / "pdbs" / r["complex_pdb"].lstrip("./")),
                      seq=r["sequence"], chunk=r["chunk"]) for r in succ]
        if len(items) >= 2:
            cdir = RES / "cluster_cache"; cdir.mkdir(exist_ok=True)
            cf = cdir / f"{target}_{method}_{cat}.npz"
            ids = np.array([it["id"] for it in items])
            if cf.exists() and np.array_equal(np.load(cf, allow_pickle=True)["ids"], ids):
                z = np.load(cf, allow_pickle=True); S, T = z["S"], z["T"]          # same members, same method constants -> same scores
            else:
                S, T = pair_matrix(items)
                np.savez(cf, ids=ids, S=S, T=T, tm_merge=cluster.TM_MERGE, min_overlap=cluster.MIN_OVERLAP_FRAC)
        else:
            S = np.zeros((len(items), len(items))); T = np.zeros((len(items), len(items)), dtype=int)
        n = len(items)
        iu = np.triu_indices(n, 1)
        st = dict(target=target, method=method, category=cat, successes_sequences=n,
                  exercised=n >= 2, pairs=len(iu[0]), compared_structurally=int((T[iu] > 0).sum()) if n >= 2 else 0,
                  uncomparable=int((T[iu] == 0).sum()) if n >= 2 else 0, merges=int(((T[iu] > 0) & (S[iu] >= cluster.TM_MERGE)).sum()) if n >= 2 else 0,
                  clusters=(components(list(range(n)), S, T) if n >= 2 else None))
        stats_rows.append(st)
        # curve over chunks in completion order
        chunks = sorted({r["chunk"] for r in rs}, key=lambda c: inf["done"][c])
        cand_seen = set()
        for c in chunks:
            for r in rs:
                if r["chunk"] == c:
                    cand_seen.add((r["chunk"], r["candidate"]))
            upto = [i for i, it in enumerate(items) if inf["done"][it["chunk"]] <= inf["done"][c]]
            uniq = components(upto, S, T) if len(upto) >= 2 else len(upto)
            curves.append(dict(target=target, method=method, category=cat, job=job, chunk=c, done_epoch=inf["done"][c],
                               cum_gpu_h=(inf["done"][c] - inf["start"]) / 3600.0, cum_candidates=len(cand_seen),
                               cum_success_sequences=len(upto), unique_successes=uniq))
    with (RES / "curves.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(curves[0].keys())); w.writeheader(); w.writerows(curves)
    with (RES / "cluster_stats.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(stats_rows[0].keys())); w.writeheader(); w.writerows(stats_rows)
    for j, inf in info.items():
        chunks = sorted(inf["done"], key=lambda c: inf["done"][c])
        ncand = len({(r["chunk"], r["candidate"]) for r in rows if r["job"] == j})
        pair_rows.append(dict(job=j, job_id=inf["job_id"], target=inf["target"], method=inf["method"], allowance_gpu_h=inf["allowance"],
                              elapsed_s=inf["elapsed_s"], spent_gpu_h=inf["elapsed_s"] / 3600.0, state=inf["state"], chunks=len(chunks),
                              candidates=ncand))
    with (RES / "matched_budget.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pair_rows[0].keys())); w.writeheader(); w.writerows(pair_rows)
    print(f"wrote curves.csv ({len(curves)} points), cluster_stats.csv ({len(stats_rows)} groups), matched_budget.csv ({len(pair_rows)} pairs)")
    for st in stats_rows:
        print(st)
    for p in pair_rows:
        print(f"{p['job']:10s} {p['state']:10s} {p['elapsed_s']}s x 1 GPU / 3600 = {p['spent_gpu_h']:.4f} GPU-h of {p['allowance_gpu_h']} allowance; chunks={p['chunks']} candidates={p['candidates']}")


if __name__ == "__main__":
    main(sys.argv[1:])
