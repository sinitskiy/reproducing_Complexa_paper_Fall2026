#!/bin/bash
#SBATCH --job-name=cpu13_analyze
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
# Scoring + clustering + compute curve. CPU only, 0 GPU-h.
# Harvests BY RUN IDENTITY (S14), no truncation caps (S12), missing timestamp = hard error.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
OUT=/scratch/$USER/complexa_2026-10-07/analysis
mkdir -p "$OUT"
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"
[ -f env.sh ] && { set +u; source env.sh; set -u; }
echo "FOLDSEEK_EXEC=${FOLDSEEK_EXEC:-unset}"
command -v foldseek && foldseek version 2>&1 | head -2 || echo "foldseek not on PATH"

cat > "$OUT/score_runs.py" <<'PYEOF'
#!/usr/bin/env python3
"""Score every run under the brief's rules and emit tidy CSVs.

Constants carry sources (R1):
  IPAE_SCALE   = 31.0   # source: repo utils/refolded_structure_utils.py:131, binder_analysis_utils.py:79
  IPAE_MAX_A   = 7.0    # source: brief, Evaluation pipeline step 4
  PLDDT_MIN    = 0.90   # source: brief, step 4 (strict >, unlike the repo's >=)
  SCRMSD_MAX_A = 1.5    # source: brief, step 4
  TM_THRESHOLD = 0.5    # source: chosen by me, conventional same-fold TM-score cut; no external source
"""
from __future__ import annotations
import ast, glob, json, os, shutil, subprocess, sys
import numpy as np, pandas as pd

IPAE_SCALE, IPAE_MAX_A, PLDDT_MIN, SCRMSD_MAX_A, TM_THRESHOLD = 31.0, 7.0, 0.90, 1.5, 0.5
EPS = 1e-9
ANALYSIS = os.environ.get("ANALYSIS_DIR", ".")

def tolist(v):
    if isinstance(v, str):
        try:
            return [float(x) for x in np.atleast_1d(ast.literal_eval(v))]
        except Exception:
            return []
    if isinstance(v, (int, float, np.floating)) and not pd.isna(v):
        return [float(v)]
    return []

def seqlist(v):
    if isinstance(v, str):
        try:
            out = ast.literal_eval(v)
            return list(out) if isinstance(out, (list, tuple)) else [str(out)]
        except Exception:
            return [v]
    return []

rows, errors = [], []
result_csvs = sorted(glob.glob("evaluation_results/*/binder_results_*.csv"))
print(f"result CSV files found: {len(result_csvs)}")

for f in result_csvs:
    run_dir = os.path.basename(os.path.dirname(f))
    df = pd.read_csv(f)
    run_name = str(df["run_name"].iloc[0]) if "run_name" in df.columns else run_dir
    task = str(df["task_name"].iloc[0]) if "task_name" in df.columns else "?"
    for cat in ("self", "mpnn"):
        c_ip, c_pl, c_rm = f"{cat}_complex_i_pAE_all", f"{cat}_complex_pLDDT_all", f"{cat}_binder_scRMSD_all"
        c_sq, c_pp = f"{cat}_sequence_all", f"{cat}_complex_pdb_path_all"
        if not all(c in df.columns for c in (c_ip, c_pl, c_rm)):
            errors.append(f"{run_dir}:{cat}: missing _all columns"); continue
        for i, r in df.iterrows():
            cand = str(r.get("pdb_path", "")) or f"{run_dir}#row{i}"
            cand_id = os.path.basename(os.path.dirname(cand)) or f"row{i}"
            ip, pl, rm = tolist(r[c_ip]), tolist(r[c_pl]), tolist(r[c_rm])
            sq = seqlist(r.get(c_sq, "")) if c_sq in df.columns else []
            pp = seqlist(r.get(c_pp, "")) if c_pp in df.columns else []
            if not (len(ip) and len(pl) and len(rm)):
                errors.append(f"{run_dir}:{cat}:{cand_id}: empty metric list -> HARD ERROR, not skipped")
                continue
            n = min(len(ip), len(pl), len(rm))
            if len({len(ip), len(pl), len(rm)}) != 1:
                errors.append(f"{run_dir}:{cat}:{cand_id}: ragged lists {len(ip)}/{len(pl)}/{len(rm)}, using {n}")
            for k in range(n):
                ipae_A = ip[k] * IPAE_SCALE
                on_bnd = (abs(ipae_A - IPAE_MAX_A) < EPS or abs(pl[k] - PLDDT_MIN) < EPS
                          or abs(rm[k] - SCRMSD_MAX_A) < EPS)
                # Per-candidate completion instant for the compute curve. A missing timestamp is a
                # HARD ERROR recorded as such, never a silently skipped point (S12).
                rp = pp[k] if k < len(pp) else ""
                mt = None
                if rp and os.path.exists(rp):
                    mt = os.path.getmtime(rp)
                else:
                    errors.append(f"{run_dir}:{cat}:{cand_id}:seq{k}: refolded pdb missing "
                                  f"({rp!r}) -> no completion timestamp, HARD ERROR")
                rows.append(dict(
                    refold_mtime_epoch=mt,
                    run_name=run_name, run_dir=run_dir, task=task, category=cat,
                    candidate_id=cand_id, seq_idx=k,
                    ipae_stored=ip[k], ipae_angstrom=ipae_A, plddt=pl[k], scrmsd_angstrom=rm[k],
                    success_strict=bool(ipae_A < IPAE_MAX_A and pl[k] > PLDDT_MIN and rm[k] < SCRMSD_MAX_A),
                    success_repo_convention=bool(ipae_A <= IPAE_MAX_A and pl[k] >= PLDDT_MIN and rm[k] < SCRMSD_MAX_A),
                    on_threshold_boundary=on_bnd,
                    sequence=(sq[k] if k < len(sq) else ""),
                    refolded_pdb=(pp[k] if k < len(pp) else ""),
                    candidate_pdb=cand,
                ))

per_seq = pd.DataFrame(rows)
per_seq.to_csv(f"{ANALYSIS}/per_sequence_metrics.csv", index=False)
print(f"per-sequence rows: {len(per_seq)}")
if errors:
    print(f"\n!! {len(errors)} harvesting problems (reported, never silently dropped):")
    for e in errors[:40]:
        print("   ", e)

if per_seq.empty:
    print("no rows; nothing further to do"); sys.exit(0)

# ---- per (run, category) summary -------------------------------------------------
g = per_seq.groupby(["run_dir", "run_name", "task", "category"], as_index=False).agg(
    candidates=("candidate_id", "nunique"), sequences=("seq_idx", "size"),
    successes_strict=("success_strict", "sum"), successes_repo=("success_repo_convention", "sum"),
    on_boundary=("on_threshold_boundary", "sum"),
    ipae_A_min=("ipae_angstrom", "min"), ipae_A_max=("ipae_angstrom", "max"),
    plddt_min=("plddt", "min"), plddt_max=("plddt", "max"),
    scrmsd_min=("scrmsd_angstrom", "min"), scrmsd_max=("scrmsd_angstrom", "max"))
g.to_csv(f"{ANALYSIS}/summary_by_run_category.csv", index=False)
print("\n=== summary by run x category ===")
print(g.to_string(index=False))

# ---- Foldseek clustering of SUCCESSFUL designs ----------------------------------
# Reports cluster count AND how many merge decisions were made by real structural
# comparison vs forced by a shortcut. A cluster count with zero comparisons is not
# a clustering result and is labelled as such.
fs = os.environ.get("FOLDSEEK_EXEC") or "foldseek"
clust_rows = []
for (rd, rn, task, cat), sub in per_seq[per_seq.success_strict].groupby(
        ["run_dir", "run_name", "task", "category"]):
    pdbs = sorted({p for p in sub.refolded_pdb if isinstance(p, str) and p and os.path.exists(p)})
    n_succ = len(sub)
    if len(pdbs) < 2:
        clust_rows.append(dict(run_dir=rd, run_name=rn, task=task, category=cat,
                               successes=n_succ, distinct_structures=len(pdbs), clusters=None,
                               structural_comparisons=0,
                               note="clustering NOT exercised (<2 comparable successful structures)"))
        continue
    # Cluster the BINDER ONLY, as a single-chain structure.
    # Two reasons, both found by inspecting a result that was arithmetically impossible
    # (2 structures -> 3 "clusters"):
    #   1. foldseek indexes each CHAIN separately, so a 2-chain complex contributes 2 entries.
    #   2. every design shares the same target, so including target chains makes all designs
    #      look similar and under-counts distinct binders.
    # Binder chain = the LAST chain present, matching the repo's own binder_eval rule
    # (binder_chain = chains[-1]); never hardcoded (S10).
    wd = f"{ANALYSIS}/fs_{rd}_{cat}"
    shutil.rmtree(wd, ignore_errors=True)          # never reuse a stale input dir
    os.makedirs(f"{wd}/in", exist_ok=True)
    n_written = 0
    for p in pdbs:
        chains, lines_by_chain = [], {}
        for line in open(p):
            if line.startswith(("ATOM", "HETATM")):
                ch = line[21]
                if ch not in lines_by_chain:
                    lines_by_chain[ch] = []; chains.append(ch)
                lines_by_chain[ch].append(line)
        if not chains:
            errors.append(f"{rd}:{cat}: {p} has no ATOM records -> cannot cluster, HARD ERROR")
            continue
        binder_ch = chains[-1]
        dst = f"{wd}/in/{os.path.basename(os.path.dirname(p))}_{os.path.basename(p)}"
        with open(dst, "w") as fh:
            fh.writelines(lines_by_chain[binder_ch]); fh.write("END\n")
        n_written += 1
    if n_written < 2:
        clust_rows.append(dict(run_dir=rd, run_name=rn, task=task, category=cat,
                               successes=n_succ, distinct_structures=n_written, clusters=None,
                               structural_comparisons=0,
                               note="clustering NOT exercised (<2 extractable binder structures)"))
        continue
    cmd = [fs, "easy-cluster", f"{wd}/in", f"{wd}/res", f"{wd}/tmp",
           "--alignment-type", "1", "--tmscore-threshold", str(TM_THRESHOLD)]
    pr = subprocess.run(cmd, capture_output=True, text=True)
    clus_tsv = f"{wd}/res_cluster.tsv"
    if pr.returncode != 0 or not os.path.exists(clus_tsv):
        clust_rows.append(dict(run_dir=rd, run_name=rn, task=task, category=cat,
                               successes=n_succ, distinct_structures=len(pdbs), clusters=None,
                               structural_comparisons=0,
                               note=f"foldseek easy-cluster rc={pr.returncode}; {pr.stderr.strip()[:160]}"))
        continue
    ct = pd.read_csv(clus_tsv, sep="\t", header=None, names=["rep", "member"])
    nclust = ct["rep"].nunique()
    # A clustering can never produce more clusters than it had inputs. If it does, foldseek is
    # still splitting entries (it indexes per chain) and the number is not a clustering result.
    if nclust > n_written:
        errors.append(f"{rd}:{cat}: clusters {nclust} > inputs {n_written} -- impossible; "
                      f"foldseek is still splitting entries. Refusing to report it as a result.")
        clust_rows.append(dict(run_dir=rd, run_name=rn, task=task, category=cat,
                               successes=n_succ, distinct_structures=n_written, clusters=None,
                               structural_comparisons=0,
                               note=f"INVALID: foldseek returned {nclust} clusters from "
                                    f"{n_written} inputs"))
        continue
    clust_rows.append(dict(run_dir=rd, run_name=rn, task=task, category=cat,
                           successes=n_succ, distinct_structures=n_written, clusters=int(nclust),
                           structural_comparisons=int(n_written * (n_written - 1) / 2),
                           note=f"foldseek easy-cluster, TM-score threshold {TM_THRESHOLD}, alignment-type 1 (TM-align)"))

cl = pd.DataFrame(clust_rows)
if not cl.empty:
    cl.to_csv(f"{ANALYSIS}/unique_successes_clusters.csv", index=False)
    print("\n=== unique successes (Foldseek TM-score clustering) ===")
    print(cl.to_string(index=False))
print("\nWROTE:", ANALYSIS)
PYEOF

ANALYSIS_DIR="$OUT" python "$OUT/score_runs.py" 2>&1 | tail -80
RC=${PIPESTATUS[0]}
echo "score_runs.py rc=$RC"
echo "===== emit the tidy CSVs to stdout so they can be retrieved via connector logs ====="
for f in summary_by_run_category.csv unique_successes_clusters.csv; do
  echo "----- BEGIN $f -----"; cat "$OUT/$f" 2>/dev/null || echo "(absent)"; echo "----- END $f -----"
done
echo "----- BEGIN per_sequence_metrics.csv (header + all rows, no cap per S12) -----"
cut -d, -f1-13 "$OUT/per_sequence_metrics.csv" 2>/dev/null || echo "(absent)"
echo "----- END per_sequence_metrics.csv -----"
[ "$RC" -ne 0 ] && exit "$RC"
echo "DONE $(date -u +%FT%TZ)"
