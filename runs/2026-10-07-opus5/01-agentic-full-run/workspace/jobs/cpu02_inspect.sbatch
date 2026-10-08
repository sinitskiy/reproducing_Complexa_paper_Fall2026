#!/bin/bash
#SBATCH --job-name=cpu02_inspect
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
echo "PROGRESS commit=$(git rev-parse HEAD)"

echo "===== 1. SEARCH MODULE: what search algorithms does the repo already ship? ====="
ls -la src/proteinfoundation/search/
echo "--- search_factory.py ---"; cat src/proteinfoundation/search/search_factory.py

echo "===== 2. SEARCH CONFIGS ====="
for f in configs/search_binder_local_pipeline.yaml configs/search_binder_pipeline.yaml; do
  echo "=== $f ==="; cat "$f"
done

echo "===== 3. binder_generate.yaml (search + refinement + reward knobs) ====="
cat configs/pipeline/binder/binder_generate.yaml

echo "===== 4. TARGET ENTRIES verbatim (field-by-field check vs brief table) ====="
sed -n '20,45p'   configs/targets/targets_dict.yaml
sed -n '320,370p' configs/targets/targets_dict.yaml

echo "===== 5. SHIPPED TARGET PDBs: chains and residue ranges, measured ====="
for p in assets/target_data/alpha_proteo_targets/1www_cropped.pdb \
         assets/target_data/bindcraft_targets/IFNAR2.pdb \
         assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb ; do
  if [ -f "$p" ]; then
    echo "--- $p ---"
    ls -l "$p"
    awk '$1=="ATOM"{print substr($0,22,1)}' "$p" | sort -u | tr '\n' ' '; echo "<- chains"
    awk '$1=="ATOM"{ch=substr($0,22,1); r=substr($0,23,4)+0; if(!(ch in mn)||r<mn[ch])mn[ch]=r; if(!(ch in mx)||r>mx[ch])mx[ch]=r}
         END{for(c in mn) printf "chain %s: %d-%d\n", c, mn[c], mx[c]}' "$p"
    awk '$1=="ATOM" && substr($0,13,4)==" CA "{ch=substr($0,22,1); n[ch]++} END{for(c in n) printf "chain %s: %d CA\n", c, n[c]}' "$p"
  else
    echo "--- $p MISSING ---"
  fi
done

echo "===== 6. ipAE SCALING: verify the /31 factor against the repo, do not trust the brief ====="
grep -rn "31" --include=*.py src/proteinfoundation/ 2>/dev/null | grep -iE "pae|ipae|align" | head -20
grep -rniE "def .*pae|ipae|interface_pae|pae_interaction" --include=*.py src/ community_models/colabdesign 2>/dev/null | head -25

echo "===== 7. pLDDT scale and success criteria in repo ====="
grep -rniE "plddt" --include=*.py --include=*.yaml src/ configs/ 2>/dev/null | grep -iE "0\.9|90|thresh|>=|filter" | head -20

echo "===== 8. env build script (repo's own installer wins) ====="
cat env/build_uv_env.sh

echo "===== 9. CLI: download + generate entry points ====="
sed -n '1,60p' src/proteinfoundation/cli/cli_runner.py
echo "--- README install + quickstart ---"
sed -n '100,215p' README.md
echo "DONE"
