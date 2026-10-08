#!/bin/bash
#SBATCH --job-name=cpu11_caliban
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"

echo "===== timing CSVs (authoritative per-sample timing; NOT stage wall-clock) ====="
for f in inference/search_binder_local_pipeline_33_TrkA_calib_singlepass/timing_0.csv \
         inference/search_binder_local_pipeline_33_TrkA_calib_bestofn/timing_0.csv \
         evaluation_results/search_binder_local_pipeline_33_TrkA_calib_bestofn/timing_0.csv ; do
  echo "--- $f ---"; cat "$f" 2>/dev/null || echo MISSING
done

echo "===== binder_results schema ====="
python - <<'PY'
import pandas as pd, numpy as np, glob, json
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
f = "evaluation_results/search_binder_local_pipeline_33_TrkA_calib_bestofn/binder_results_search_binder_local_pipeline_0.csv"
df = pd.read_csv(f)
print("shape:", df.shape)
print("\n--- ALL COLUMNS ---")
for c in df.columns: print("   ", c)
print("\n--- columns matching the three criteria ---")
for pat in ("ipae","i_pae","plddt","rmsd","scrmsd"):
    hits=[c for c in df.columns if pat in c.lower()]
    print(f"  {pat:8s}: {hits}")
print("\n--- identity columns ---")
for pat in ("sample","name","dir","path","seq","id"):
    hits=[c for c in df.columns if pat in c.lower()][:12]
    print(f"  {pat:8s}: {hits}")
print("\n--- head ---")
print(df.head(3).to_string())
PY

echo "===== apply the brief's STRICT success rule, native vs MPNN kept separate ====="
python - <<'PY'
import pandas as pd, numpy as np
f = "evaluation_results/search_binder_local_pipeline_33_TrkA_calib_bestofn/binder_results_search_binder_local_pipeline_0.csv"
df = pd.read_csv(f)

def pick(df, must, avoid=()):
    out=[]
    for c in df.columns:
        lc=c.lower()
        if all(m in lc for m in must) and not any(a in lc for a in avoid):
            out.append(c)
    return out

print("candidate ipAE cols :", pick(df,["ipae"]))
print("candidate pLDDT cols:", pick(df,["plddt"]))
print("candidate RMSD cols :", pick(df,["rmsd"]))

# Report observed ranges so a reader can see the thresholds discriminate (brief requirement).
for c in df.columns:
    lc=c.lower()
    if any(k in lc for k in ("ipae","plddt","rmsd")) and pd.api.types.is_numeric_dtype(df[c]):
        s=df[c].dropna()
        if len(s):
            print(f"{c:70s} n={len(s):4d} min={s.min():.4f} max={s.max():.4f}")
PY
echo "DONE"
