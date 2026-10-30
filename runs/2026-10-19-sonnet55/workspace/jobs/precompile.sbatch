#!/bin/bash
#SBATCH --job-name=hw6_precompile
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
# CPU-only. GPU job 11247092 sat 9+ min at 0% GPU: strace showed Python compiling and writing missing .pyc files over NFS
# (uv installs without bytecode). Precompile everything once so GPU jobs import from existing .pyc.
set -uo pipefail
BASE=/scratch/$USER/hw6run
export PYTHONUNBUFFERED=1 HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
source "$BASE/env/.venv/bin/activate"
cd "$BASE/Proteina-Complexa"
source ./env.sh

echo "PROGRESS 1/3 compileall (site-packages, repo src, community_models)"
t0=$(date +%s)
python -m compileall -q -j 8 "$BASE/env/.venv/lib/python3.12/site-packages" "$BASE/Proteina-Complexa/src" "$BASE/Proteina-Complexa/community_models"
rc=$?; echo "compileall exit code: $rc  elapsed=$(( $(date +%s) - t0 ))s"
# compileall returns 1 if any single file fails to compile (e.g. py2-only test files); report, do not treat as fatal here
find "$BASE/env/.venv/lib/python3.12/site-packages" -name '*.pyc' | wc -l

echo "PROGRESS 2/3 time the imports that generate/evaluate perform (cold-then-warm)"
for i in 1 2; do
  /usr/bin/time -f "import proteinfoundation.generate: %es (run $i)" python -c "import proteinfoundation.generate" 2>&1 | tail -3
done
/usr/bin/time -f "import proteinfoundation.evaluate: %es" python -c "import proteinfoundation.evaluate" 2>&1 | tail -3
echo "import exit codes above are from /usr/bin/time wrapper; failures would print a traceback"

echo "PROGRESS 3/3 verify no import still writes pyc: count pyc created in last 2 minutes after the import runs"
find "$BASE/env/.venv/lib/python3.12/site-packages" "$BASE/Proteina-Complexa/src" -name '*.pyc' -mmin -2 | wc -l
