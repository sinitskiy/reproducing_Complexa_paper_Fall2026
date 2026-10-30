#!/bin/bash
#SBATCH --job-name=hw6_awprobe
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
# CPU-only. Which atomworks release still defines AtomSelectionStack (used by repo's pdb_utils.py)?
# Text grep of unpacked wheels only; nothing is imported.
set -uo pipefail
BASE=/scratch/$USER/hw6run
export PYTHONUNBUFFERED=1 UV_CACHE_DIR=$BASE/env/.uv-cache UV_PYTHON_INSTALL_DIR=$BASE/uv-python UV_HTTP_TIMEOUT=300
export PATH="$BASE/uvboot/bin:$PATH"
PY=$BASE/env/.venv/bin/python

echo "PROGRESS 1/2 list available versions"
uv pip install --dry-run --python "$PY" "atomworks==0.0.0" 2>&1 | tail -5

echo "PROGRESS 2/2 probe candidate versions"
VERS=$(uv pip install --dry-run --python "$PY" "atomworks==0.0.0" 2>&1 | grep -o -E '[0-9]+\.[0-9]+\.[0-9]+' | sort -uV | tr '\n' ' ')
echo "candidate versions: $VERS"
for v in $VERS; do
  d=$BASE/tmp_aw/$v; rm -rf "$d"; mkdir -p "$d"
  if uv pip install --no-deps --target "$d" --python "$PY" "atomworks==$v" >/dev/null 2>&1; then
    n=$(grep -rl "class AtomSelectionStack" "$d" 2>/dev/null | wc -l)
    echo "atomworks==$v  installable=yes  defines_AtomSelectionStack_files=$n"
  else
    echo "atomworks==$v  installable=no"
  fi
done
rm -rf $BASE/tmp_aw
echo "done"
