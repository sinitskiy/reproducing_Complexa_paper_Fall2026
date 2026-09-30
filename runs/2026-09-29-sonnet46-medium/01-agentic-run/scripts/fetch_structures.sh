#!/bin/bash
# Fetch PDB structures for all 7 PDB-sourced targets.
# AF2-prediction targets are handled separately (af2_predict.py).
# Run from WSL2: bash /mnt/d/binder-search-study/targets/fetch_structures.sh
set -uo pipefail

OUT="/mnt/d/binder-search-study/targets/structures"
mkdir -p "$OUT"

fetch_pdb() {
    local PDB=$1
    local F="$OUT/${PDB,,}.pdb"
    if [ -f "$F" ]; then
        echo "  $PDB already present"
        return
    fi
    echo "  Fetching $PDB..."
    curl -sL "https://files.rcsb.org/download/${PDB}.pdb" -o "$F"
    if [ $? -eq 0 ] && [ -s "$F" ]; then
        echo "  $PDB OK ($(wc -l < "$F") lines)"
    else
        echo "  $PDB FAILED"
    fi
}

echo "=== Fetching PDB structures for 7 targets ==="
fetch_pdb 9HAG   # BBF-14       chain A 1-112
fetch_pdb 1N8Z   # HER2-AAV     chain C 23-268
fetch_pdb 2LAG   # IFNAR2       chain A 1-103
fetch_pdb 2WH6   # BHRF1        chain A 2-158
fetch_pdb 3DI3   # IL7RA        chain B 17-209
fetch_pdb 5O45   # PD-L1        chain A 17-132
fetch_pdb 6M0J   # SARS-CoV-2 RBD  chain E 333-526
fetch_pdb 1WWW   # TrkA         chain X 282-382
fetch_pdb 1BJ1   # VEGFA        chains V,W 14-107
fetch_pdb 4ZXB   # Insulin      chain E 6-155

echo ""
echo "=== Done. Files in $OUT: ==="
ls -lh "$OUT/"
