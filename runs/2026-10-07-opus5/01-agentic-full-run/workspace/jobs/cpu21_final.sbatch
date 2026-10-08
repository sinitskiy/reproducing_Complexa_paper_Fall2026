#!/bin/bash
#SBATCH --job-name=cpu21_final
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
# Final analysis: running UNIQUE successes vs cumulative GPU-hours, per method per target,
# in completion order, plus the figure. CPU only, 0 GPU-h.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
A=/scratch/$USER/complexa_2026-10-07/analysis
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export MPLBACKEND=Agg
mkdir -p "$A"

echo "===== sacct to disk (S11): state, elapsed, Start, End for every job today ====="
sacct --starttime=2026-10-07 --format=JobID,JobName%30,State,Elapsed,ElapsedRaw,Start,End,ReqTRES%60 -P \
  > "$A/sacct_all.psv" 2>&1
echo "sacct rc=$?  lines=$(wc -l < "$A/sacct_all.psv")"

python - <<'PYEOF'
import os, re, itertools
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tmtools import tm_align

A = "/scratch/%s/complexa_2026-10-07/analysis" % os.environ["USER"]
TM_THRESHOLD = 0.5      # source: chosen by me, conventional same-fold TM cut. No external source.
TIERS = {"33_TrkA": ("TrkA", "easy"), "04_IFNAR2": ("IFNAR2", "medium"), "36_VEGFA": ("VEGFA", "hard")}
METHOD_OF = {"indep": "1 independent sampling", "beam": "2 beam search",
             "fk": "3 steered resampling (FK)", "mcts": "4 tree search (MCTS)",
             "refine": "5 model-seeded refinement (repo-internal)"}
ORDER = list(METHOD_OF.values())
AA3to1 = {'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','GLN':'Q','GLU':'E','GLY':'G',
          'HIS':'H','ILE':'I','LEU':'L','LYS':'K','MET':'M','PHE':'F','PRO':'P','SER':'S',
          'THR':'T','TRP':'W','TYR':'Y','VAL':'V'}

def binder_ca(path):
    chains, per = [], {}
    for line in open(path):
        if line.startswith("ATOM") and line[12:16] == " CA ":
            ch = line[21]
            if ch not in per: per[ch] = []; chains.append(ch)
            per[ch].append((float(line[30:38]), float(line[38:46]), float(line[46:54]),
                            AA3to1.get(line[17:20].strip(), "X")))
    if not chains: return None, None
    rows = per[chains[-1]]                      # binder = last chain, repo's own rule (S10)
    return (np.array([[r[0],r[1],r[2]] for r in rows], float),
            "".join(r[3] for r in rows))

per = pd.read_csv(f"{A}/per_sequence_metrics.csv")
sa  = pd.read_csv(f"{A}/sacct_all.psv", sep="|")
sa  = sa[~sa["JobID"].astype(str).str.contains(r"\.", regex=True)]
sa["gpus"]      = sa["ReqTRES"].fillna("").str.extract(r"gres/gpu=(\d+)").fillna(0).astype(int)
sa["elapsed_s"] = pd.to_numeric(sa["ElapsedRaw"], errors="coerce").fillna(0)
sa["gpu_hours"] = sa["gpus"] * sa["elapsed_s"] / 3600.0
sa["Start_dt"]  = pd.to_datetime(sa["Start"], errors="coerce")
sa["End_dt"]    = pd.to_datetime(sa["End"], errors="coerce")

def mkey(run_name):
    for k in METHOD_OF:
        if run_name.endswith(k) or run_name.endswith(k + "_r2"): return k
    return None

points, summary, problems = [], [], []
for (run_name, task, cat), sub in per.groupby(["run_name", "task", "category"]):
    k = mkey(run_name)
    if k is None or not run_name.startswith("prod_"):
        continue                                  # calibration/probes are not in the comparison
    abbrev = TIERS[task][0][:4]
    cand = sa[sa["JobName"].astype(str).str.match(rf"p_{abbrev}_{k}(_r2)?$", na=False)]
    if len(cand) == 0:
        problems.append(f"{run_name}/{cat}: no sacct row -> no GPU-hour axis"); continue
    row = cand.sort_values("End_dt").iloc[-1]
    gh_total, t_start = float(row["gpu_hours"]), row["Start_dt"]
    if pd.isna(t_start):
        problems.append(f"{run_name}/{cat}: sacct Start missing -> cannot place points"); continue
    t0 = t_start.timestamp()

    s = sub.dropna(subset=["refold_mtime_epoch"]).sort_values("refold_mtime_epoch")
    if len(s) != len(sub):
        problems.append(f"{run_name}/{cat}: {len(sub)-len(s)} rows lack a refold timestamp "
                        f"-> HARD ERROR, counted here not dropped silently")

    reps, n_unique, comparisons, merges = [], 0, 0, 0
    for _, r in s.iterrows():
        gh_at = (r.refold_mtime_epoch - t0) / 3600.0
        if bool(r.success_strict):
            xyz, seq = binder_ca(r.refolded_pdb) if isinstance(r.refolded_pdb, str) and \
                       os.path.exists(r.refolded_pdb) else (None, None)
            if xyz is None or len(xyz) < 3:
                problems.append(f"{run_name}/{cat}/{r.candidate_id}: success with no usable "
                                f"binder CA -> not clustered, HARD ERROR")
            else:
                matched = False
                for rx, rs in reps:                      # incremental single-linkage vs reps
                    res = tm_align(xyz, rx, seq, rs)
                    comparisons += 1
                    if max(res.tm_norm_chain1, res.tm_norm_chain2) >= TM_THRESHOLD:
                        matched = True; merges += 1; break
                if not matched:
                    reps.append((xyz, seq)); n_unique += 1
        points.append(dict(task=task, target=TIERS[task][0], tier=TIERS[task][1],
                           method=METHOD_OF[k], category=cat, run_name=run_name,
                           candidate_id=r.candidate_id, seq_idx=int(r.seq_idx),
                           gpu_hours_at_point=gh_at, success=bool(r.success_strict),
                           cum_unique_successes=n_unique))
    summary.append(dict(task=task, target=TIERS[task][0], tier=TIERS[task][1],
                        method=METHOD_OF[k], category=cat, run_name=run_name,
                        allowance_gpu_h=1.0, actual_gpu_h=round(gh_total, 4),
                        candidates=int(sub.candidate_id.nunique()), sequences=int(len(sub)),
                        raw_successes=int(sub.success_strict.sum()),
                        unique_successes=n_unique,
                        structural_comparisons=comparisons, merges_by_structure=merges,
                        merges_forced_by_shortcut=0,
                        clustering=("NOT exercised (<2 successes)"
                                    if int(sub.success_strict.sum()) < 2 else
                                    f"incremental single-linkage, TM-align, TM>={TM_THRESHOLD}")))

pts = pd.DataFrame(points); smry = pd.DataFrame(summary)
pts.to_csv(f"{A}/curve_points.csv", index=False)
smry.to_csv(f"{A}/matched_budget_summary.csv", index=False)
print("\n=== MATCHED BUDGET SUMMARY ===")
print(smry.to_string(index=False) if len(smry) else "(no production rows yet)")
if problems:
    print(f"\n!! {len(problems)} problems, reported not dropped:")
    for p in problems[:40]: print("   ", p)

# ---- figure: one panel per target, all five methods, zero-success series stay visible ----
for cat in ("self", "mpnn"):
    d_all = pts[pts.category == cat]
    tasks = [t for t in TIERS if t in set(d_all.task)]
    if not tasks: continue
    fig, axes = plt.subplots(1, len(tasks), figsize=(6*len(tasks), 4.8), squeeze=False)
    for ax, task in zip(axes[0], tasks):
        name, tier = TIERS[task]
        d = d_all[d_all.task == task]
        for m in ORDER:
            dm = d[d.method == m].sort_values("gpu_hours_at_point")
            if dm.empty: continue
            x = np.concatenate([[0.0], dm.gpu_hours_at_point.values])
            y = np.concatenate([[0],   dm.cum_unique_successes.values])
            ax.step(x, y, where="post", label=m, linewidth=1.8)
        ax.set_title(f"{name} ({tier})"); ax.set_xlabel("cumulative GPU-hours")
        ax.set_ylabel(f"unique successes — {cat}")
        ax.grid(alpha=0.3); ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"Unique successes vs cumulative GPU-hours, {cat} sequences. "
                 f"Points at actual per-sequence refold completion instants; "
                 f"flat prefix = batch-granular generation phase.")
    fig.tight_layout(); fig.savefig(f"{A}/curve_{cat}.png", dpi=150)
    print("wrote", f"{A}/curve_{cat}.png")
PYEOF
RC=$?; echo "final analysis rc=$RC"
echo "----- BEGIN matched_budget_summary.csv -----"; cat "$A/matched_budget_summary.csv" 2>/dev/null; echo "----- END -----"
# Emit the curve points as text so the figure can be rebuilt locally in the workspace.
# connector.py fetch returns only the job stdout, not arbitrary files, so a PNG on scratch
# cannot be retrieved; the underlying data can, and the brief wants the table alongside
# every panel anyway. No truncation (S12).
echo "----- BEGIN curve_points.csv -----"; cat "$A/curve_points.csv" 2>/dev/null; echo "----- END curve_points.csv -----"
ls -l "$A"/*.png 2>/dev/null
[ "$RC" -ne 0 ] && exit "$RC"
echo "DONE $(date -u +%FT%TZ)"
