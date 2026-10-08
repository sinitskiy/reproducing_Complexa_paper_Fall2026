#!/bin/bash
#SBATCH --job-name=cpu15_tmpl
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"

echo "===== 1. what is DATA_PATH in env.sh / .env ? ====="
grep -nE "^export DATA_PATH|^DATA_PATH|LOCAL_DATA_PATH" env.sh .env 2>/dev/null | head
set +u; [ -f env.sh ] && source env.sh; set -u
echo "resolved DATA_PATH=${DATA_PATH:-UNSET}"

echo "===== 2. does ANY target_template dir exist, anywhere? ====="
find "$R" -type d -name "target_template*" 2>/dev/null | head
[ -n "${DATA_PATH:-}" ] && { echo "--- under DATA_PATH ---"; ls -la "$DATA_PATH/target_data/" 2>/dev/null | head; }
echo "--- repo assets/target_data contents ---"
ls -la assets/target_data/ 2>/dev/null | head -20

echo "===== 3. would templating be ON for my three targets? (exact code path) ====="
python - <<'PY'
import os
dp = os.environ.get("DATA_PATH")
print("DATA_PATH =", dp)
for t in ("33_TrkA","04_IFNAR2","36_VEGFA"):
    if not dp:
        print(f"  {t}: DATA_PATH unset -> KeyError in get_target_template_path"); continue
    p = os.path.join(dp, f"target_data/target_template/{t}")
    print(f"  {t}: {p}  exists={os.path.exists(p)}  -> templating {'ON' if os.path.exists(p) else 'OFF (returns None)'}")
PY

echo "===== 4. where IS the target template actually taken from in the refold? ====="
grep -rnE "target_template_path|use_binder_template|rm_template_ic|rm_target_sc|template_pdb|get_target_template_path" \
  --include=*.py src/proteinfoundation/ | head -25

echo "===== 5. S10: how are binder/target chains determined? any hardcoded chain id? ====="
grep -rnE "binder_chain|target_chain|BINDER_CHAIN|chain_id *=|get_chain_ids_from_pdb" \
  --include=*.py src/proteinfoundation/evaluation/ src/proteinfoundation/utils/pdb_utils.py src/proteinfoundation/rewards/ | head -30
echo "--- any literal \"B\" chain assumption? ---"
grep -rnE "chain *= *[\"']B[\"']|chain_id *= *[\"']B[\"']|== *[\"']B[\"']" --include=*.py src/proteinfoundation/ | head -15
echo "DONE"
