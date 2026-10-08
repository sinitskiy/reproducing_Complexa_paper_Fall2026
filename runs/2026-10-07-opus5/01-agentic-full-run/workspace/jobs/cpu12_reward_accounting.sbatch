#!/bin/bash
#SBATCH --job-name=cpu12_reward
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"
SP=inference/search_binder_local_pipeline_33_TrkA_calib_singlepass
BN=inference/search_binder_local_pipeline_33_TrkA_calib_bestofn

echo "===== 1. DID the reward run in each arm? (rewards CSV contents) ====="
for d in "$SP" "$BN"; do
  echo "--- $d/rewards_search_binder_local_pipeline_0.csv ---"
  python - "$d" <<'PY'
import sys, pandas as pd
d=sys.argv[1]
df=pd.read_csv(f"{d}/rewards_search_binder_local_pipeline_0.csv")
print("shape:", df.shape)
print("columns:", list(df.columns))
num=[c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
print(df[num].describe().T.to_string())
PY
done

echo "===== 2. does single-pass invoke the AF2 reward? grep the generate logs ====="
for pat in calib_singlepass calib_bestofn; do
  f=$(ls -t logs/generate_33_TrkA_${pat}_*.log 2>/dev/null | head -1)
  echo "--- $pat log: $f ---"
  [ -n "$f" ] && grep -inE "reward|af2|alphafold|initial_guess|recycle|fold" "$f" | head -20 || echo "no log"
done

echo "===== 3. what nsteps does the flow use? (relates to step_checkpoints 0..400) ====="
python - <<'PY'
import pandas as pd
df=pd.read_csv("evaluation_results/search_binder_local_pipeline_33_TrkA_calib_bestofn/binder_results_search_binder_local_pipeline_0.csv")
for c in ("generation_args_nsteps","task_name","run_name","id_gen","pdb_path"):
    if c in df.columns: print(f"{c:28s}", df[c].iloc[0])
PY

echo "===== 4. STRICT per-sequence success rule, native vs MPNN, using the _all lists ====="
python - <<'PY'
import pandas as pd, numpy as np, ast
f="evaluation_results/search_binder_local_pipeline_33_TrkA_calib_bestofn/binder_results_search_binder_local_pipeline_0.csv"
df=pd.read_csv(f)
SCALE=31.0   # source: repo refolded_structure_utils.py:131 and binder_analysis_utils.py:79

def tolist(v):
    if isinstance(v,str):
        try: return list(np.atleast_1d(ast.literal_eval(v)))
        except Exception: return [float(v)] if v.replace('.','',1).replace('-','',1).isdigit() else []
    if isinstance(v,(int,float,np.floating)): return [float(v)]
    return []

for cat in ("self","mpnn"):
    ipae_c=f"{cat}_complex_i_pAE_all"; pl_c=f"{cat}_complex_pLDDT_all"; rm_c=f"{cat}_binder_scRMSD_all"
    if not all(c in df.columns for c in (ipae_c,pl_c,rm_c)):
        print(f"[{cat}] missing _all columns"); continue
    rows=[]; n_seq_total=0; n_succ=0; boundary=[]
    for i,r in df.iterrows():
        ip=tolist(r[ipae_c]); pl=tolist(r[pl_c]); rm=tolist(r[rm_c])
        n=min(len(ip),len(pl),len(rm))
        if n==0: print(f"  WARN row {i}: empty metric list (hard error, not skipped silently)"); continue
        n_seq_total+=n
        for k in range(n):
            ipae_A=ip[k]*SCALE
            ok = (ipae_A < 7.0) and (pl[k] > 0.90) and (rm[k] < 1.5)   # STRICT, per the brief
            if abs(ipae_A-7.0)<1e-9 or abs(pl[k]-0.90)<1e-9 or abs(rm[k]-1.5)<1e-9:
                boundary.append((r.get("pdb_path","?"),k,ipae_A,pl[k],rm[k]))
            if ok:
                n_succ+=1
                rows.append((r.get("pdb_path","?"),k,round(ipae_A,3),round(pl[k],4),round(rm[k],3)))
    print(f"\n[{cat}] candidates={len(df)} sequences_scored={n_seq_total} successes_strict={n_succ}")
    print(f"[{cat}] designs on a threshold boundary: {len(boundary)}")
    for b in boundary[:5]: print("   boundary:",b)
    for x in rows[:20]: print("   SUCCESS:",x)
PY
echo "DONE"
