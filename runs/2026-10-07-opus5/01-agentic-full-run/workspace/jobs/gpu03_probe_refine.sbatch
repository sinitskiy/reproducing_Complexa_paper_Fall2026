#!/bin/bash
#SBATCH --job-name=probe_refine
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# Cost probe, GENERATION ONLY, TrkA, N=4. Measures generation + in-loop AF2 reward for one method.
# Evaluation cost is method-independent and already measured (338.66 s / 16 candidates, gpu02).
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf PYTHONUNBUFFERED=1 XLA_PYTHON_CLIENT_PREALLOCATE=false
[ -f env.sh ] && { set +u; source env.sh; set -u; }
export AF2_DIR="${AF2_DIR:-$R/community_models/ckpts/AF2}"
RUN=probe_refine; SEED=3004; N=4; CKPT="$R/ckpts"
SAMPLE="$L/${RUN}_telemetry_${SLURM_JOB_ID}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ' ')"; sleep 5; done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup(){ pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }
trap cleanup EXIT TERM INT
echo "RUN_IDENTITY run=$RUN algo=best-of-n refine=sequence_hallucination seed=$SEED N=$N job=$SLURM_JOB_ID"
echo "STAGE_TS GEN_start $(date -u +%FT%TZ) epoch=$(date -u +%s)"
timeout 3000 complexa generate configs/search_binder_local_pipeline.yaml   ++run_name="$RUN" ++generation.task_name=33_TrkA ++seed=$SEED   ++generation.search.algorithm=best-of-n   ++generation.dataloader.dataset.nres.nsamples=$N   ++generation.refinement.algorithm=sequence_hallucination \
  ++ckpt_path="$CKPT" ++ckpt_name=complexa.ckpt   ++autoencoder_ckpt_path="$CKPT/complexa_ae.ckpt" --verbose 2>&1 | tail -25
GEN_RC=${PIPESTATUS[0]}
echo "STAGE_TS GEN_end $(date -u +%FT%TZ) epoch=$(date -u +%s)"
echo "generate rc=$GEN_RC  (124 would mean my 3000s timeout cut it)"
echo "--- repo timing CSV (authoritative) ---"
cat inference/*${RUN}*/timing_0.csv 2>/dev/null || echo "no timing csv"
echo "--- reward rows = number of AF2 reward evaluations recorded ---"
python - <<'PY' 2>/dev/null || echo "rewards csv unreadable"
import glob,pandas as pd
for f in glob.glob("inference/*probe_refine*/rewards_*.csv")+glob.glob("inference/*probe_refine*/all_rewards_*.csv"):
    d=pd.read_csv(f); print(f, "rows=", len(d))
    if "sample_type" in d.columns: print("  sample_type counts:", d["sample_type"].value_counts().to_dict())
PY
echo "--- candidate dirs produced ---"
find inference -path "*${RUN}*" -mindepth 1 -maxdepth 2 -type d 2>/dev/null | wc -l
echo "--- peak VRAM (H200, float32) ---"
awk -F, 'NR>1 && $3+0>m{m=$3+0} END{print "peak_mem_used_mib="m}' "$SAMPLE"
[ "$GEN_RC" -ne 0 ] && { echo "NOTE generate non-zero"; exit $GEN_RC; }
echo "DONE $(date -u +%FT%TZ)"
