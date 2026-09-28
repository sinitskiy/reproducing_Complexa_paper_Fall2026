#!/bin/bash
# Stage 9: inspect and collect the TrkA smoke-test outputs.
set -uo pipefail
DST="$HOME/complexa"
RUN="$DST/inference/search_binder_local_pipeline_33_TrkA_trka_smoke"
OUT="/mnt/c/Users/subha/Desktop/Workspace/binder-search-study/trka_smoke_results"

echo "=== output tree ==="
find "$RUN" -type f | head -20

echo
echo "=== timing csv ==="
cat "$RUN"/timing_0.csv 2>/dev/null | head -10

echo
echo "=== rewards csv ==="
cat "$RUN"/rewards_*.csv 2>/dev/null | head -10

echo
echo "=== PDB sanity check ==="
for f in $(find "$RUN" -name '*.pdb'); do
    echo "--- $(basename $f)"
    echo "    atoms   : $(grep -c '^ATOM' $f)"
    echo "    chains  : $(grep '^ATOM' $f | cut -c22 | sort -u | tr -d '\n')"
    for c in $(grep '^ATOM' $f | cut -c22 | sort -u); do
        n=$(grep '^ATOM' $f | awk -v ch="$c" 'substr($0,22,1)==ch {print substr($0,23,4)}' | sort -un | wc -l)
        echo "    chain $c: $n residues"
    done
    echo "    first   : $(head -2 $f | tail -1 | cut -c1-60)"
done

echo
echo "=== copy results to windows ==="
mkdir -p "$OUT"
cp -r "$RUN"/* "$OUT"/ 2>/dev/null
cp /tmp/trka_smoke/vram.log "$OUT"/ 2>/dev/null
echo "copied to $OUT"
ls -la "$OUT" | head -10

echo
echo "=== VRAM profile ==="
echo "samples: $(wc -l < /tmp/trka_smoke/vram.log)"
echo "peak   : $(sort -n /tmp/trka_smoke/vram.log | tail -1) MiB"
echo "median : $(sort -n /tmp/trka_smoke/vram.log | awk '{a[NR]=$1} END{print a[int(NR/2)]}') MiB"

echo "STAGE-9-COMPLETE"
