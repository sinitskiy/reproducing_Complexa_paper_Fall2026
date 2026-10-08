#!/bin/bash
#SBATCH --job-name=cpu04_dlinspect
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf

echo "===== 1. complexa download --help (stdin closed so prompts fail fast) ====="
timeout 120 complexa download --help < /dev/null 2>&1 | head -60
echo "rc=$?"

echo "===== 2. complexa init --help ====="
timeout 120 complexa init --help < /dev/null 2>&1 | head -40
echo "rc=$?"

echo "===== 3. download_main source: non-interactive flags and URLs ====="
grep -n "add_argument\|complexa-all\|huggingface\|hf_hub\|snapshot_download\|NGC\|ngc\|def download_main" \
  src/proteinfoundation/cli/cli_runner.py | head -60

echo "===== 4. the download helper module(s) ====="
ls -la script_utils/download/ 2>/dev/null
for f in script_utils/download/*.py; do echo "--- $f (head 70) ---"; head -70 "$f"; done

echo "===== 5. .env_example: which env vars the runtime needs (AF2_DIR etc.) ====="
grep -vE "^\s*$" .env_example | head -80

echo "===== 6. what does build_uv_env.sh say it already fetched? ====="
grep -nE "AF2|alphafold|params|download|mpnn|MPNN|DSSP|foldseek" env/build_uv_env.sh | head -40

echo "===== 7. already-present weights on scratch ====="
ls -la ckpts/ 2>/dev/null || echo "no ckpts dir in repo"
du -sh /scratch/$USER/hf 2>/dev/null
find /scratch/$USER -maxdepth 3 -name "*.ckpt" -o -maxdepth 3 -name "params_model*" 2>/dev/null | head -20
echo "DONE"
