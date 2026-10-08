#!/bin/bash
#SBATCH --job-name=cpu22_audit
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"
echo "===== WHICH RUNS HAVE ACTUAL FOLDED, SCORED RESULTS ON DISK? ====="
python - <<'PY'
import glob, os
import pandas as pd
runs = sorted({os.path.basename(d) for d in glob.glob("inference/*prod_*")})
print(f"{'run_dir':62s} {'cand':>5s} {'binder_results rows':>20s}  eval_timing")
for rd in runs:
    cand = len([x for x in glob.glob(f"inference/{rd}/*")
                if os.path.isdir(x) and os.path.basename(x)!="filtered_out_samples"])
    ev = glob.glob(f"evaluation_results/{rd}/binder_results_*.csv")
    rows = len(pd.read_csv(ev[0])) if ev else 0
    t = glob.glob(f"evaluation_results/{rd}/timing_0.csv")
    tt = open(t[0]).read().strip().split("\n")[-1] if t else "NONE"
    print(f"{rd:62s} {cand:5d} {rows:20d}  {tt}")
PY
echo "===== total scored sequences available for the comparison ====="
python - <<'PY'
import glob, pandas as pd, os
tot=0
for f in sorted(glob.glob("evaluation_results/*prod_*/binder_results_*.csv")):
    d=pd.read_csv(f); tot+=len(d)
    print(f"  {os.path.basename(os.path.dirname(f)):62s} {len(d):4d} candidates")
print("TOTAL candidates with folded results:", tot)
PY
echo "DONE"
