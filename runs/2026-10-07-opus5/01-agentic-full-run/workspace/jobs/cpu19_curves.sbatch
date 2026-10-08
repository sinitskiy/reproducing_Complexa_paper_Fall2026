#!/bin/bash
#SBATCH --job-name=cpu19_curves
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
# Build the success-vs-cumulative-GPU-hours curves and the figure. CPU only, 0 GPU-h.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
A=/scratch/$USER/complexa_2026-10-07/analysis
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"
export MPLBACKEND=Agg
mkdir -p "$A"

# The per-job GPU-hour ledger must come from the scheduler, not by hand (S7). sacct output is
# written to a file so the numbers are auditable from disk afterwards (S11).
echo "===== sacct for every production job, saved to disk ====="
sacct --starttime=2026-10-07 --format=JobID,JobName%28,State,Elapsed,ElapsedRaw,Start,End,ReqTRES%60 -P \
  > "$A/sacct_all.psv" 2>&1
echo "sacct rc=$?"
wc -l "$A/sacct_all.psv"
head -3 "$A/sacct_all.psv"

python - <<'PYEOF'
import os, re, glob
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

A = "/scratch/%s/complexa_2026-10-07/analysis" % os.environ["USER"]
TIERS = {"33_TrkA": ("TrkA", "easy"), "04_IFNAR2": ("IFNAR2", "medium"), "36_VEGFA": ("VEGFA", "hard")}
METHOD_OF = {   # run_name suffix -> display label. source: my own run naming
    "indep":  "1 independent sampling",
    "beam":   "2 beam search",
    "fk":     "3 steered resampling (FK)",
    "mcts":   "4 tree search (MCTS)",
    "refine": "5 model-seeded refinement (repo-internal variant)",
}
ORDER = list(METHOD_OF.values())

per = pd.read_csv(f"{A}/per_sequence_metrics.csv")
clus = pd.read_csv(f"{A}/unique_successes_clusters.csv") if os.path.exists(
    f"{A}/unique_successes_clusters.csv") else pd.DataFrame()

# ---- job elapsed / GPU-hours from sacct (scheduler, not by hand) -------------------
sa = pd.read_csv(f"{A}/sacct_all.psv", sep="|")
sa = sa[~sa["JobID"].astype(str).str.contains(r"\.", regex=True)]
sa["gpus"] = sa["ReqTRES"].fillna("").str.extract(r"gres/gpu=(\d+)").fillna(0).astype(int)
sa["elapsed_s"] = pd.to_numeric(sa["ElapsedRaw"], errors="coerce").fillna(0)
sa["gpu_hours"] = sa["gpus"] * sa["elapsed_s"] / 3600.0
sa["End_dt"] = pd.to_datetime(sa["End"], errors="coerce")
sa["Start_dt"] = pd.to_datetime(sa["Start"], errors="coerce")

def method_key(run_name: str):
    for k in METHOD_OF:
        if run_name.endswith(k) or run_name.endswith(k + "_r2"):
            return k
    return None

# map run_name -> the sacct row for its job (by JobName we set at submit is unreliable; match on
# the run dir recorded in the per-sequence table instead, via the job that produced it)
rows = []
for (run_name, task), sub in per.groupby(["run_name", "task"]):
    mk = method_key(run_name)
    if mk is None or not run_name.startswith("prod_"):
        continue   # calibration/probe runs are not part of the matched-budget comparison
    for cat in ("self", "mpnn"):
        s = sub[sub.category == cat].copy()
        if s.empty:
            continue
        s = s.dropna(subset=["refold_mtime_epoch"]).sort_values("refold_mtime_epoch")
        if s.empty:
            continue
        t0, t1 = s.refold_mtime_epoch.min(), s.refold_mtime_epoch.max()
        # GPU-hours for this run, from the scheduler. Match on BOTH the target abbreviation and
        # the method, because matching on the method alone makes "indep" hit p_TrkA_indep AND
        # p_IFNA_indep. Job names were built as p_<task[:4]>_<method>[_r2] at submit time.
        abbrev = TIERS[task][0][:4]                      # TrkA / IFNA / VEGF
        pat = rf"p_{abbrev}_{mk}(_r2)?$"
        cand = sa[sa["JobName"].astype(str).str.match(pat, na=False)]
        if len(cand) == 0:
            print(f"  !! no sacct row matching {pat!r} for run {run_name} -> GPU-hours unknown "
                  f"(reported, not silently dropped)")
            gh = np.nan
        else:
            # if a run was re-run, the completed one is the last by End time
            gh = float(cand.sort_values("End_dt").iloc[-1]["gpu_hours"])
        # Cumulative GPU-hours at which each evaluated sequence COMPLETED, measured from the job's
        # own start instant: (refold mtime - job start) / 3600, one GPU held throughout.
        # This deliberately includes the generation phase as a flat prefix with zero successes,
        # because the pipeline generates every candidate before evaluating any (batch-granular);
        # using only the evaluation span would put the first success at 0 GPU-h and understate cost.
        start_epoch = np.nan
        if len(cand):
            sd = cand.sort_values("End_dt").iloc[-1]["Start_dt"]
            if pd.notna(sd):
                start_epoch = sd.timestamp()
        if start_epoch != start_epoch:
            print(f"  !! no sacct Start for {run_name}; cannot place points on the GPU-hour axis")
        for _, r in s.iterrows():
            gh_at = ((r.refold_mtime_epoch - start_epoch) / 3600.0
                     if start_epoch == start_epoch else np.nan)
            rows.append(dict(task=task, method=METHOD_OF[mk], category=cat,
                             run_name=run_name, job_gpu_hours=gh,
                             gpu_hours_at_point=gh_at,
                             success=bool(r.success_strict),
                             candidate_id=r.candidate_id, seq_idx=r.seq_idx))
curve = pd.DataFrame(rows)
if curve.empty:
    print("no production rows yet; nothing to plot"); raise SystemExit(0)
curve.to_csv(f"{A}/curve_points.csv", index=False)

# ---- cumulative successes vs cumulative GPU-hours, in COMPLETION ORDER -------------
out = []
for (task, method, cat), s in curve.groupby(["task", "method", "category"]):
    s = s.sort_values("gpu_hours_at_point")
    s = s.assign(cum_successes=s.success.cumsum())
    out.append(s)
cum = pd.concat(out)
cum.to_csv(f"{A}/curve_cumulative.csv", index=False)

print("\n=== cumulative curve endpoints (strict successes) ===")
ends = cum.groupby(["task","method","category"]).agg(
    sequences=("success","size"), successes=("success","sum"),
    gpu_hours=("job_gpu_hours","max")).reset_index()
print(ends.to_string(index=False))
ends.to_csv(f"{A}/curve_endpoints.csv", index=False)

# ---- figure: one panel per target, five series, zero-success series stay visible ----
for cat in ("self", "mpnn"):
    sub_all = cum[cum.category == cat]
    tasks = [t for t in TIERS if t in set(sub_all.task)]
    if not tasks:
        continue
    fig, axes = plt.subplots(1, len(tasks), figsize=(6 * len(tasks), 4.8), squeeze=False)
    for ax, task in zip(axes[0], tasks):
        name, tier = TIERS[task]
        d = sub_all[sub_all.task == task]
        for m in ORDER:
            dm = d[d.method == m].sort_values("gpu_hours_at_point")
            if dm.empty:
                continue   # method not run on this target
            x = np.concatenate([[0.0], dm.gpu_hours_at_point.values])
            y = np.concatenate([[0], dm.cum_successes.values])
            ax.step(x, y, where="post", label=m, linewidth=1.8)
        ax.set_title(f"{name} ({tier})")
        ax.set_xlabel("cumulative GPU-hours")
        ax.set_ylabel(f"unique successes ({cat})")
        ax.grid(alpha=0.3)
        ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"Successes vs cumulative GPU-hours — {cat} sequences "
                 f"(points at actual per-candidate refold completion instants)")
    fig.tight_layout()
    p = f"{A}/curve_{cat}.png"
    fig.savefig(p, dpi=150)
    print("wrote", p)
PYEOF
RC=$?
echo "curves rc=$RC"
echo "----- BEGIN curve_endpoints.csv -----"; cat "$A/curve_endpoints.csv" 2>/dev/null; echo "----- END -----"
ls -l "$A"/*.png 2>/dev/null
[ "$RC" -ne 0 ] && exit "$RC"
echo "DONE $(date -u +%FT%TZ)"
