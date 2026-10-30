#!/bin/bash
#SBATCH --job-name=hw6_envinit
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
# CPU-only. The smoke GPU job failed at `complexa generate`: "Environment not initialized. Run: complexa init <uv|docker>; source env.sh".
# Run `complexa init uv` (writes env.sh from .env), show it, and validate the TrkA/IFNAR2/VEGFA generation configs on CPU.
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
export PYTHONUNBUFFERED=1 HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
source "$BASE/env/.venv/bin/activate"
cd "$R"

echo "PROGRESS 1/3 complexa init uv"
complexa init uv 2>&1 | tail -30
rc=${PIPESTATUS[0]}; echo "complexa init uv exit code: $rc"
ls -l env.sh 2>&1
echo "---- env.sh (credential-looking lines masked) ----"
sed -E 's/((TOKEN|KEY|SECRET|PASSWORD)[A-Z_]*=).*/\1***masked***/I' env.sh 2>&1 | head -80
[ "$rc" -eq 0 ] || exit "$rc"

echo "PROGRESS 2/3 source env.sh and check"
source ./env.sh
echo "AF2_DIR=$AF2_DIR CKPT_PATH=$CKPT_PATH DATA_PATH=$DATA_PATH"

echo "PROGRESS 3/3 complexa validate (per target)"
for t in 33_TrkA 04_IFNAR2 36_VEGFA; do
  echo "=== validate $t ==="
  complexa validate design configs/search_binder_local_pipeline.yaml "++generation.task_name=$t" 2>&1 | tail -40
  echo "validate $t exit code: ${PIPESTATUS[0]}"
done
