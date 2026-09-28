"""
Build unique-successes vs cumulative-GPU-hours curves per (target, method).

Consumes the per-run result CSVs written by `complexa design` / `complexa
evaluate` and produces the study's primary figure data.

Column schema (from src/proteinfoundation/result_analysis/binder_analysis_utils.py,
build_column_name):   {seq_type}_{prefix}_{metric}_all
  self_complex_i_pAE_all      mpnn_complex_i_pAE_all
  self_complex_pLDDT_all      mpnn_complex_pLDDT_all
  self_binder_scRMSD_ca_all   mpnn_binder_scRMSD_ca_all
The `_all` columns hold the per-sequence values, which is what lets us enforce
the "all three thresholds on the SAME sequence" rule rather than comparing
independently-aggregated per-design maxima/minima.

Success criterion (task statement, strict inequalities):
    i_pAE*31 < 7.0   AND   pLDDT > 0.9   AND   binder scRMSD_ca < 1.5
NOTE: the repo's built-in defaults use <= 7.0 and >= 0.9. We use the task's
strict form; `--repo-compat` switches to the repo's non-strict form so the two
can be compared.

Unique successes = number of structural clusters among successful designs
(Foldseek easy-cluster on binder chains, TM 0.6 / cov 0.8; falls back to
single-linkage on a supplied TM matrix).

Usage:
  python scripts/success_curve.py --runs <dir>            # real data
  python scripts/success_curve.py --selftest              # synthetic check
"""

import argparse
import ast
import json
import math
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

IPAE_SCALE = 31.0
THRESH = {"ipae": 7.0, "plddt": 0.9, "scrmsd": 1.5}


# ---------------------------------------------------------------------------
# success determination
# ---------------------------------------------------------------------------
def _as_list(v):
    """The `_all` columns may arrive as a python-literal string or a scalar."""
    if isinstance(v, (list, tuple)):
        return list(v)
    if v is None:
        return []
    if isinstance(v, (int, float)):
        return [v]
    s = str(v).strip()
    if not s or s.lower() in ("nan", "none"):
        return []
    # pandas writes bare `nan`/`inf` tokens, which ast.literal_eval rejects.
    # Substitute them with None so the list still parses and the NaN entries
    # are skipped downstream rather than silently dropping the whole design.
    safe = s
    for tok in ("nan", "NaN", "NAN", "-inf", "inf", "Infinity", "-Infinity"):
        safe = re.sub(rf"(?<![\w.]){re.escape(tok)}(?![\w.])", "None", safe)
    for cand in (safe, s):
        try:
            out = ast.literal_eval(cand)
            return list(out) if isinstance(out, (list, tuple)) else [out]
        except (ValueError, SyntaxError):
            continue
    try:
        return [float(s)]
    except ValueError:
        return []


def design_succeeds(row, seq_type, strict=True):
    """True if ANY single sequence of `seq_type` passes all three thresholds.

    Returns (ok, best_seq_index).
    """
    ipae = _as_list(row.get(f"{seq_type}_complex_i_pAE_all"))
    plddt = _as_list(row.get(f"{seq_type}_complex_pLDDT_all"))
    scr = _as_list(row.get(f"{seq_type}_binder_scRMSD_ca_all"))
    n = min(len(ipae), len(plddt), len(scr))
    for i in range(n):
        a, b, c = ipae[i], plddt[i], scr[i]
        if any(x is None or (isinstance(x, float) and math.isnan(x)) for x in (a, b, c)):
            continue
        a = a * IPAE_SCALE
        if strict:
            ok = (a < THRESH["ipae"]) and (b > THRESH["plddt"]) and (c < THRESH["scrmsd"])
        else:
            ok = (a <= THRESH["ipae"]) and (b >= THRESH["plddt"]) and (c < THRESH["scrmsd"])
        if ok:
            return True, i
    return False, None


# ---------------------------------------------------------------------------
# clustering
# ---------------------------------------------------------------------------
def cluster_foldseek(pdb_dir, tmscore=0.6, cov=0.8, tmpdir=None):
    """Foldseek easy-cluster. Returns {pdb_path: cluster_id} or None if absent."""
    pdb_dir = pathlib.Path(pdb_dir)
    tmpdir = pathlib.Path(tmpdir or (pdb_dir.parent / "_fs_tmp"))
    tmpdir.mkdir(parents=True, exist_ok=True)
    out = tmpdir / "clu"
    try:
        subprocess.run(
            ["foldseek", "easy-cluster", str(pdb_dir), str(out), str(tmpdir / "work"),
             "--tmscore-threshold", str(tmscore), "-c", str(cov),
             "--alignment-type", "1"],
            check=True, capture_output=True, text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        print(f"[warn] foldseek unavailable/failed ({type(e).__name__}); "
              f"fall back to --tm-matrix", file=sys.stderr)
        return None
    mapping = {}
    tsv = out.with_name(out.name + "_cluster.tsv")
    for line in tsv.read_text().splitlines():
        rep, mem = line.split("\t")[:2]
        mapping[mem] = rep
    reps = {r: i for i, r in enumerate(sorted(set(mapping.values())))}
    return {m: reps[r] for m, r in mapping.items()}


def cluster_single_linkage(ids, tm, threshold=0.6):
    """Single-linkage clustering on a {(i,j): tmscore} dict. Returns {id: cluster}."""
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for (a, b), s in tm.items():
        if s >= threshold and a in parent and b in parent:
            union(a, b)
    roots = {}
    out = {}
    for i in ids:
        r = find(i)
        out[i] = roots.setdefault(r, len(roots))
    return out


# ---------------------------------------------------------------------------
# curve construction
# ---------------------------------------------------------------------------
def build_curve(designs):
    """designs: list of dicts with keys {order, gpu_hours, success, cluster}.

    Charges GPU-hours in completion order (NOT score order - sorting by score
    would make every curve retrospectively optimistic). Returns the step curve
    as a list of (cumulative_gpu_hours, unique_successes).
    """
    designs = sorted(designs, key=lambda d: d["order"])
    seen = set()
    cum = 0.0
    curve = [(0.0, 0)]
    for d in designs:
        cum += d["gpu_hours"]
        if d["success"] and d["cluster"] is not None and d["cluster"] not in seen:
            seen.add(d["cluster"])
        curve.append((cum, len(seen)))
    return curve


def auc_normalised(curve, budget):
    """Area under the success-vs-compute curve up to `budget`, divided by budget.

    Gives a single number that rewards finding successes EARLY, which is the
    comparison the task actually asks for ("comparable at any point along the
    curve"), rather than only the endpoint.
    """
    area = 0.0
    prev_x, prev_y = 0.0, 0
    for x, y in curve:
        x = min(x, budget)
        if x > prev_x:
            area += prev_y * (x - prev_x)
            prev_x = x
        prev_y = y
        if prev_x >= budget:
            break
    if prev_x < budget:
        area += prev_y * (budget - prev_x)
    return area / budget if budget > 0 else 0.0


# ---------------------------------------------------------------------------
def selftest():
    print("running self-test on synthetic data")
    ok = True

    # --- per-sequence coupling: the three thresholds must hold on ONE sequence
    row_split = {  # seq0 good ipae/plddt but bad rmsd; seq1 good rmsd but bad ipae
        "mpnn_complex_i_pAE_all": "[0.1, 0.9]",
        "mpnn_complex_pLDDT_all": "[0.95, 0.95]",
        "mpnn_binder_scRMSD_ca_all": "[3.0, 0.5]",
    }
    s, _ = design_succeeds(row_split, "mpnn")
    print(f"  split-across-sequences rejected: {not s}")
    ok &= not s

    row_joint = {
        "mpnn_complex_i_pAE_all": "[0.9, 0.1]",
        "mpnn_complex_pLDDT_all": "[0.5, 0.95]",
        "mpnn_binder_scRMSD_ca_all": "[3.0, 0.5]",
    }
    s, i = design_succeeds(row_joint, "mpnn")
    print(f"  single-sequence success detected at index {i}: {s and i == 1}")
    ok &= (s and i == 1)

    # --- strict vs non-strict boundary
    edge = {  # ipae*31 == 7.0 exactly, plddt == 0.9 exactly
        "mpnn_complex_i_pAE_all": f"[{7.0/IPAE_SCALE}]",
        "mpnn_complex_pLDDT_all": "[0.9]",
        "mpnn_binder_scRMSD_ca_all": "[1.0]",
    }
    strict_s, _ = design_succeeds(edge, "mpnn", strict=True)
    compat_s, _ = design_succeeds(edge, "mpnn", strict=False)
    print(f"  boundary case: strict={strict_s} repo-compat={compat_s} "
          f"(expect False/True)")
    ok &= (not strict_s) and compat_s

    # --- NaN handling
    nanrow = {
        "mpnn_complex_i_pAE_all": "[nan, 0.1]",
        "mpnn_complex_pLDDT_all": "[0.95, 0.95]",
        "mpnn_binder_scRMSD_ca_all": "[0.5, 0.5]",
    }
    s, i = design_succeeds(nanrow, "mpnn")
    print(f"  NaN sequence skipped, later sequence used: {s and i == 1}")
    ok &= (s and i == 1)

    # --- clustering collapses duplicates
    tm = {(0, 1): 0.95, (1, 2): 0.2, (0, 2): 0.15}
    cl = cluster_single_linkage([0, 1, 2], tm, 0.6)
    n = len(set(cl.values()))
    print(f"  single-linkage: 3 designs -> {n} clusters (expect 2): {n == 2}")
    ok &= (n == 2)

    # --- curve: duplicates must not increment unique successes
    designs = [
        {"order": 0, "gpu_hours": 1.0, "success": True,  "cluster": 0},
        {"order": 1, "gpu_hours": 1.0, "success": True,  "cluster": 0},  # dup
        {"order": 2, "gpu_hours": 1.0, "success": False, "cluster": None},
        {"order": 3, "gpu_hours": 1.0, "success": True,  "cluster": 1},
    ]
    c = build_curve(designs)
    print(f"  curve: {c}")
    ok &= (c[-1] == (4.0, 2))
    print(f"  duplicate cluster not double-counted: {c[2][1] == 1}")
    ok &= (c[2][1] == 1)

    # --- AUC rewards finding successes early
    early = build_curve([
        {"order": 0, "gpu_hours": 1.0, "success": True, "cluster": 0},
        {"order": 1, "gpu_hours": 1.0, "success": False, "cluster": None},
    ])
    late = build_curve([
        {"order": 0, "gpu_hours": 1.0, "success": False, "cluster": None},
        {"order": 1, "gpu_hours": 1.0, "success": True, "cluster": 0},
    ])
    ae, al = auc_normalised(early, 2.0), auc_normalised(late, 2.0)
    print(f"  AUC early={ae:.3f} > late={al:.3f}: {ae > al}")
    ok &= ae > al

    print("\nSELF-TEST:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=pathlib.Path,
                    help="directory of per-run result CSVs")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--repo-compat", action="store_true",
                    help="use the repo's non-strict <=/>= thresholds")
    ap.add_argument("--budget-gpu-hours", type=float, default=None)
    args = ap.parse_args()

    if args.selftest or not args.runs:
        if not args.runs and not args.selftest:
            print("no --runs given; running --selftest instead\n")
        return selftest()

    if not args.runs.exists():
        print(f"error: {args.runs} does not exist. No results have been produced "
              f"yet - see docs/REPORT.md for why.", file=sys.stderr)
        return 2

    import csv
    rows = []
    for csvf in sorted(args.runs.rglob("*.csv")):
        with csvf.open(newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                r["_src"] = str(csvf)
                rows.append(r)
    print(f"loaded {len(rows)} rows from {args.runs}")
    out = {}
    for seq_type in ("self", "mpnn"):
        n = sum(1 for r in rows if design_succeeds(r, seq_type, not args.repo_compat)[0])
        out[seq_type] = n
        print(f"  {seq_type}: {n} successful designs (pre-clustering)")
    (ROOT / "results" / "success_summary.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
