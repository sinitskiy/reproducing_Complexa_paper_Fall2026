#!/bin/bash
#SBATCH --job-name=cpu17_count
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"

echo "===== candidate counts per production run, and the sample_type breakdown ====="
python - <<'PY'
import glob, os
import pandas as pd
for run in ("prod_TrkA_indep","prod_TrkA_beam","prod_TrkA_fk","prod_TrkA_mcts","prod_TrkA_refine"):
    dirs = glob.glob(f"inference/*{run}")
    if not dirs:
        print(f"{run}: no inference dir"); continue
    d = dirs[0]
    cand = [x for x in glob.glob(f"{d}/*") if os.path.isdir(x) and os.path.basename(x) != "filtered_out_samples"]
    filt = glob.glob(f"{d}/filtered_out_samples/*")
    print(f"\n=== {run} ===")
    print(f"  candidate dirs kept       : {len(cand)}")
    print(f"  filtered_out_samples dirs : {len(filt)}")
    for name in ("rewards_search_binder_local_pipeline_0.csv",
                 "all_rewards_search_binder_local_pipeline.csv",
                 "top_samples_search_binder_local_pipeline.csv"):
        p = f"{d}/{name}"
        if os.path.exists(p):
            df = pd.read_csv(p)
            st = df["sample_type"].value_counts().to_dict() if "sample_type" in df.columns else {}
            print(f"  {name:52s} rows={len(df):5d} sample_type={st}")
    t = f"{d}/timing_0.csv"
    if os.path.exists(t):
        print("  timing_0.csv:", open(t).read().strip().replace("\n", " | "))
    # how many were actually EVALUATED
    ev = glob.glob(f"evaluation_results/*{run}/binder_results_*.csv")
    if ev:
        e = pd.read_csv(ev[0])
        print(f"  EVALUATED rows in binder_results: {len(e)}")
    else:
        print("  EVALUATED rows in binder_results: NONE (evaluate did not finish)")
    evt = glob.glob(f"evaluation_results/*{run}/timing_0.csv")
    if evt:
        print("  eval timing:", open(evt[0]).read().strip().replace("\n", " | "))
PY

echo "===== does keep_lookahead_samples default to true for these algorithms? ====="
grep -n -A4 "beam_search:\|fk_steering:\|mcts:" configs/pipeline/binder/binder_generate.yaml | grep -E "keep_lookahead|beam_search|fk_steering|mcts|n_branch|beam_width|n_simulations"
echo "DONE"
