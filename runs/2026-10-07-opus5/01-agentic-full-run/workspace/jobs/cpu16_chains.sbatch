#!/bin/bash
#SBATCH --job-name=cpu16_chains
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"

echo "===== per-chain CA counts in generated complexes: TrkA (1 target chain) vs VEGFA (2) ====="
python - <<'PY'
import glob, os
from collections import Counter
for tag, pat in (("TrkA  (single-chain target)",
                  "inference/*33_TrkA_calib_bestofn/*/*.pdb"),
                 ("VEGFA (TWO-chain target)",
                  "inference/*36_VEGFA_tprobe_VEGFA/*/*.pdb")):
    files = sorted(glob.glob(pat))
    print(f"\n--- {tag}: {len(files)} pdb files ---")
    for f in files[:3]:
        ca = Counter()
        for line in open(f):
            if line.startswith("ATOM") and line[12:16] == " CA ":
                ca[line[21]] += 1
        order = sorted(ca)
        print(f"  {os.path.basename(f)}")
        print(f"    chains present: {order}")
        for c in order:
            print(f"      chain {c}: {ca[c]} CA")
        if order:
            print(f"    repo rule -> binder = chains[-1] = {order[-1]} "
                  f"({ca[order[-1]]} residues); target = {order[:-1]}")
PY

echo "===== the repo's OWN detected-chain log line (authoritative, not my inference) ====="
grep -rhn "Detected chains" logs/*.log 2>/dev/null | sort -u | head -20 || echo "none found in logs/"
echo "--- also search evaluate logs specifically ---"
for f in $(ls -t logs/evaluate_*.log 2>/dev/null | head -4); do
  echo "  [$f]"; grep -h "Detected chains\|binder_chain\|multi_target" "$f" 2>/dev/null | head -5
done

echo "===== binder length ranges requested vs produced ====="
python - <<'PY'
import glob, re, os
from collections import Counter
for tag, pat, rng in (("TrkA", "inference/*33_TrkA_calib_bestofn/*/", "50-120"),
                      ("VEGFA", "inference/*36_VEGFA_tprobe_VEGFA/*/", "50-140")):
    ds = [d for d in glob.glob(pat) if os.path.isdir(d)]
    ns = sorted({int(m.group(1)) for d in ds if (m := re.search(r"_n_(\d+)_", d))})
    print(f"{tag}: configured binder_length {rng}; dir-name n values present: {ns}")
PY
echo "DONE"
