#!/bin/bash
# Stage 4 (v2): TrkA generation-only smoke test, with env.sh sourced.
#
# Purpose: convert blockers B2 (VRAM) and B3 (throughput) from estimates into
# measurements, on the one target predicted to fit in 8 GB.
#
# Generation only:
#   search.algorithm=single-pass  -> no search, no lookahead
#   reward_model=null             -> reward never instantiated, so JAX/AF2 never imported
#   refinement.algorithm=null     -> no ColabDesign hallucination stage
set -uo pipefail

DST="$HOME/complexa"
export PATH="$HOME/.local/bin:$PATH"
cd "$DST"

echo "=== source env.sh ==="
source ./env.sh
echo "COMPLEXA_INIT=${COMPLEXA_INIT:-UNSET}"
echo "DATA_PATH=${DATA_PATH:-UNSET}"

echo "=== target file present? ==="
ls -la "${DATA_PATH}/target_data/alpha_proteo_targets/1www_cropped.pdb" 2>&1 | head -2

OUT=/tmp/trka_smoke
mkdir -p "$OUT"
VRAMLOG="$OUT/vram.log"
: > "$VRAMLOG"

echo "=== baseline VRAM ==="
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader

( while true; do
    nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> "$VRAMLOG"
    sleep 2
  done ) &
MONPID=$!

echo "=== running TrkA generation (single-pass, no reward, 2 samples) ==="
START=$(date +%s)

./.venv/bin/complexa generate configs/search_binder_local_pipeline.yaml --verbose \
    ++run_name=trka_smoke \
    ++generation.task_name=33_TrkA \
    ++generation.search.algorithm=single-pass \
    ++generation.reward_model=null \
    ++generation.refinement.algorithm=null \
    ++generation.dataloader.batch_size=1 \
    ++generation.dataloader.dataset.nres.nsamples=2 \
    2>&1 | tail -70
GEN_EXIT=${PIPESTATUS[0]}

END=$(date +%s)
kill $MONPID 2>/dev/null || true

echo "=== RESULT ==="
echo "GEN_EXIT=$GEN_EXIT"
echo "WALL_CLOCK_SEC=$((END-START))"
if [ -s "$VRAMLOG" ]; then
    echo "PEAK_VRAM_MiB=$(sort -n "$VRAMLOG" | tail -1)"
    echo "VRAM_SAMPLES=$(wc -l < "$VRAMLOG")"
else
    echo "PEAK_VRAM_MiB=(no samples)"
fi

echo "=== generated outputs ==="
find "$DST" -newermt "@$START" \( -name '*.pdb' -o -name '*.fasta' -o -name '*.csv' \) 2>/dev/null | grep -v '.venv' | head -20

echo "STAGE-4-COMPLETE"
