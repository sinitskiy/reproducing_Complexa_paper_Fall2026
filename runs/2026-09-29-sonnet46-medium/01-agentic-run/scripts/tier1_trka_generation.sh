#!/bin/bash
# Tier 1: TrkA independent sampling, 20 samples, generation only.
# Run as: wsl -d Ubuntu -- bash /mnt/d/binder-search-study/runs/tier1_trka_generation.sh
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"

DST="$HOME/complexa"
OUT="/mnt/d/binder-search-study/runs/tier1_output"
mkdir -p "$OUT"
cd "$DST"

echo "=== 1. init complexa ==="
./.venv/bin/complexa init uv 2>&1 | tail -5
source ./env.sh 2>/dev/null || true

# Ensure DATA_PATH points to the repo's assets (default placeholder is /path/to/PFM_data)
if [ -z "${DATA_PATH:-}" ] || [[ "$DATA_PATH" == *"path/to"* ]]; then
    export DATA_PATH="$DST/assets"
fi
echo "DATA_PATH=$DATA_PATH"

echo "=== 2. checkpoint status ==="
./.venv/bin/complexa download --status 2>&1 | tail -20

echo "=== 3. download complexa protein-target weights (skips if already present) ==="
./.venv/bin/complexa download --complexa 2>&1
echo "DOWNLOAD_EXIT=$?"

echo "=== 4. confirm target file ==="
ls -lh "$DATA_PATH/target_data/alpha_proteo_targets/1www_cropped.pdb"

echo "=== 5. baseline VRAM ==="
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader

# VRAM monitor in background
VRAMLOG="$OUT/vram.log"
: > "$VRAMLOG"
( while true; do
    nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> "$VRAMLOG" 2>/dev/null
    sleep 3
  done ) &
MONPID=$!

echo "=== 6. generate 20 TrkA binders (generation only, no reward model) ==="
START=$(date +%s)

./.venv/bin/complexa generate configs/search_binder_local_pipeline.yaml \
    ++run_name=tier1_trka \
    ++generation.task_name=33_TrkA \
    ++generation.search.algorithm=single-pass \
    ++generation.reward_model=null \
    ++generation.refinement.algorithm=null \
    ++generation.dataloader.batch_size=1 \
    ++generation.dataloader.dataset.nres.nsamples=20 \
    2>&1

GEN_EXIT=${PIPESTATUS[0]}
END=$(date +%s)
kill $MONPID 2>/dev/null || true
ELAPSED=$((END - START))

echo ""
echo "=== 7. results ==="
echo "GEN_EXIT=$GEN_EXIT"
echo "WALL_CLOCK_SEC=$ELAPSED  ($(( ELAPSED / 60 )) min $(( ELAPSED % 60 )) sec)"
if [ -s "$VRAMLOG" ]; then
    echo "PEAK_VRAM_MiB=$(sort -n "$VRAMLOG" | tail -1)"
fi

# Collect outputs
echo "=== 8. collect outputs to $OUT ==="
find "$DST" -newermt "@$START" \( -name '*.pdb' -o -name '*.csv' \) \
    -not -path '*/.venv/*' 2>/dev/null | while read f; do
    cp "$f" "$OUT/"
    echo "  copied: $(basename "$f")"
done

echo ""
echo "PDBs generated:"
ls -lh "$OUT/"*.pdb 2>/dev/null | wc -l
ls -lh "$OUT/"*.pdb 2>/dev/null

echo ""
echo "TIER1-COMPLETE"
