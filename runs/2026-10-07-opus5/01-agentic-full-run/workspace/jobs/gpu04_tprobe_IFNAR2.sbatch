#!/bin/bash
#SBATCH --job-name=tprobe_IFNAR2
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# Generation-only cost probe for a NEW TARGET. Brief: measure each new target's first job before
# committing the rest; and run at least one VEGFA job before committing budget.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf PYTHONUNBUFFERED=1 XLA_PYTHON_CLIENT_PREALLOCATE=false
[ -f env.sh ] && { set +u; source env.sh; set -u; }
export AF2_DIR="${AF2_DIR:-$R/community_models/ckpts/AF2}"
RUN=tprobe_IFNAR2; SEED=4001; N=4; CKPT="$R/ckpts"
SAMPLE="$L/${RUN}_telemetry_${SLURM_JOB_ID}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ' ')"; sleep 5; done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup(){ pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }
trap cleanup EXIT TERM INT
echo "RUN_IDENTITY run=$RUN task=04_IFNAR2 algo=best-of-n seed=$SEED N=$N job=$SLURM_JOB_ID"
echo "STAGE_TS GEN_start $(date -u +%FT%TZ) epoch=$(date -u +%s)"
complexa generate configs/search_binder_local_pipeline.yaml   ++run_name="$RUN" ++generation.task_name=04_IFNAR2 ++seed=$SEED   ++generation.search.algorithm=best-of-n   ++generation.dataloader.dataset.nres.nsamples=$N   ++ckpt_path="$CKPT" ++ckpt_name=complexa.ckpt   ++autoencoder_ckpt_path="$CKPT/complexa_ae.ckpt" --verbose 2>&1 | tail -30
GEN_RC=${PIPESTATUS[0]}
echo "STAGE_TS GEN_end $(date -u +%FT%TZ) epoch=$(date -u +%s)"
echo "generate rc=$GEN_RC"
echo "--- repo timing CSV ---"; cat inference/*${RUN}*/timing_0.csv 2>/dev/null || echo "no timing csv"
echo "--- CHAINS IN A GENERATED COMPLEX (S10: what the two-chain target required) ---"
for p in $(find inference -path "*${RUN}*" -name "*.pdb" 2>/dev/null | head -2); do
  echo "  $p"
  awk '$1=="ATOM"{print substr($0,22,1)}' "$p" | sort -u | tr '
' ' '; echo "  <- chains"
  awk '$1=="ATOM" && substr($0,13,4)==" CA "{c=substr($0,22,1); n[c]++} END{for(k in n) printf "    chain %s: %d CA
", k, n[k]}' "$p"
done
echo "--- reward rows ---"
find inference -path "*${RUN}*" -name "rewards_*.csv" -exec sh -c 'echo "{}: $(($(wc -l < "{}")-1)) rows"' \;
echo "--- peak VRAM (H200, float32) ---"
awk -F, 'NR>1 && $3+0>m{m=$3+0} END{print "peak_mem_used_mib="m}' "$SAMPLE"
[ "$GEN_RC" -ne 0 ] && exit "$GEN_RC"
echo "DONE $(date -u +%FT%TZ)"
