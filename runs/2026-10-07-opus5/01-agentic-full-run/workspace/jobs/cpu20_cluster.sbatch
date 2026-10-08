#!/bin/bash
#SBATCH --job-name=cpu20_cluster
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
# Clustering of successful designs by structural similarity, replacing foldseek easy-cluster.
# Why: foldseek easy-cluster returned rc=1 "No k-mer could be extracted" on small input sets
# (10 and 2 structures) while succeeding on 53 and 59. A method that silently fails exactly where
# a category has few successes is unusable here, since MCTS is expected to have few.
# Replacement: all-vs-all TM-score (TM-align) + single-linkage at a stated threshold.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
A=/scratch/$USER/complexa_2026-10-07/analysis
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export UV_CACHE_DIR=/scratch/$USER/uv VIRTUAL_ENV="$R/.venv"

echo "PROGRESS 1/3 install tmtools (TM-align wrapper) - CPU job, 0 GPU-h"
python -c "import tmtools; print('tmtools already present')" 2>/dev/null || \
  uv pip install tmtools 2>&1 | tail -5
python -c "import tmtools, numpy; print('tmtools import OK')"
TM_RC=$?; echo "tmtools import rc=$TM_RC"
[ "$TM_RC" -ne 0 ] && { echo "FATAL tmtools unavailable"; exit 20; }

echo "PROGRESS 2/3 cluster"
python - <<'PYEOF'
import os, glob, itertools, json
import numpy as np, pandas as pd
from tmtools import tm_align

A = "/scratch/%s/complexa_2026-10-07/analysis" % os.environ["USER"]
TM_THRESHOLD = 0.5   # source: chosen by me; conventional TM-score cut for "same fold". No external source.

AA3to1 = {'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','GLN':'Q','GLU':'E','GLY':'G',
          'HIS':'H','ILE':'I','LEU':'L','LYS':'K','MET':'M','PHE':'F','PRO':'P','SER':'S',
          'THR':'T','TRP':'W','TYR':'Y','VAL':'V'}

def binder_ca(path):
    """CA coords + 1-letter sequence of the LAST chain (the binder, per the repo's own rule)."""
    chains, per = [], {}
    for line in open(path):
        if line.startswith("ATOM") and line[12:16] == " CA ":
            ch = line[21]
            if ch not in per:
                per[ch] = []; chains.append(ch)
            per[ch].append((float(line[30:38]), float(line[38:46]), float(line[46:54]),
                            AA3to1.get(line[17:20].strip(), "X")))
    if not chains:
        return None, None, None
    rows = per[chains[-1]]
    xyz = np.array([[r[0], r[1], r[2]] for r in rows], dtype=float)
    seq = "".join(r[3] for r in rows)
    return xyz, seq, chains[-1]

per_seq = pd.read_csv(f"{A}/per_sequence_metrics.csv")
out, errors = [], []

for (rd, rn, task, cat), sub in per_seq[per_seq.success_strict].groupby(
        ["run_dir", "run_name", "task", "category"]):
    paths = sorted({p for p in sub.refolded_pdb if isinstance(p, str) and p and os.path.exists(p)})
    n_succ = len(sub)
    structs = []
    for p in paths:
        xyz, seq, ch = binder_ca(p)
        if xyz is None or len(xyz) < 3:
            errors.append(f"{rd}:{cat}: {p} -> no usable binder CA, HARD ERROR (not skipped silently)")
            continue
        structs.append((p, xyz, seq, ch))
    n = len(structs)
    if n < 2:
        out.append(dict(run_dir=rd, run_name=rn, task=task, category=cat, successes=n_succ,
                        distinct_structures=n, clusters=None, structural_comparisons=0,
                        merges_by_structure=0, merges_forced_by_shortcut=0,
                        note="clustering NOT exercised (<2 successful structures to compare)"))
        continue

    parent = list(range(n))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj: parent[ri] = rj; return True
        return False

    comparisons = 0
    merges_struct = 0
    tm_values = []
    for i, j in itertools.combinations(range(n), 2):
        _, xi, si, _ = structs[i]
        _, xj, sj, _ = structs[j]
        r = tm_align(xi, xj, si, sj)
        tm = max(r.tm_norm_chain1, r.tm_norm_chain2)   # length-normalised both ways; take the larger
        comparisons += 1
        tm_values.append(tm)
        if tm >= TM_THRESHOLD:
            if union(i, j): merges_struct += 1
    clusters = len({find(i) for i in range(n)})
    out.append(dict(run_dir=rd, run_name=rn, task=task, category=cat, successes=n_succ,
                    distinct_structures=n, clusters=clusters,
                    structural_comparisons=comparisons,
                    merges_by_structure=merges_struct, merges_forced_by_shortcut=0,
                    tm_min=round(float(np.min(tm_values)), 4),
                    tm_median=round(float(np.median(tm_values)), 4),
                    tm_max=round(float(np.max(tm_values)), 4),
                    note=f"all-vs-all TM-align, TM-score >= {TM_THRESHOLD}, single linkage; "
                         f"every merge decided by a structural comparison"))

df = pd.DataFrame(out)
df.to_csv(f"{A}/unique_successes_tmalign.csv", index=False)
print(df.to_string(index=False))
if errors:
    print(f"\n!! {len(errors)} problems (reported, never silently dropped):")
    for e in errors[:30]: print("   ", e)
PYEOF
RC=$?
echo "cluster rc=$RC"
echo "PROGRESS 3/3 emit"
echo "----- BEGIN unique_successes_tmalign.csv -----"
cat "$A/unique_successes_tmalign.csv" 2>/dev/null || echo "(absent)"
echo "----- END -----"
[ "$RC" -ne 0 ] && exit "$RC"
echo "DONE $(date -u +%FT%TZ)"
