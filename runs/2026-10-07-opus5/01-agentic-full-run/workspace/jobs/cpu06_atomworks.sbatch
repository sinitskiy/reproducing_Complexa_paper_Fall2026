#!/bin/bash
#SBATCH --job-name=cpu06_atomworks
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export UV_CACHE_DIR=/scratch/$USER/uv
cd "$R" || { echo "FATAL no repo"; exit 10; }

echo "===== 1. installed atomworks version ====="
python -c "import atomworks, importlib.metadata as m; print('atomworks', m.version('atomworks')); print(atomworks.__file__)" 2>&1 | tail -5
echo "rc=$?"

echo "===== 2. what names DOES selection.py export now? ====="
grep -nE "^class |^def |^AtomSelection" .venv/lib/python3.12/site-packages/atomworks/io/utils/selection.py | head -40
echo "--- any AtomSelectionStack anywhere in the installed package? ---"
grep -rn "AtomSelectionStack" .venv/lib/python3.12/site-packages/atomworks/ 2>/dev/null | head -10

echo "===== 3. how does the repo use it? ====="
grep -rn "AtomSelectionStack" --include=*.py src/ | head -20

echo "===== 4. does the repo pin atomworks anywhere? ====="
grep -rnE "atomworks" --include=*.toml --include=*.txt --include=*.sh --include=*.yaml --include=*.yml --include=Dockerfile \
  pyproject.toml env/ .github/ docs/ 2>/dev/null | head -30

echo "===== 5. available atomworks versions on PyPI ====="
uv pip index versions atomworks 2>&1 | head -20 || \
  python -c "
import json,urllib.request
d=json.load(urllib.request.urlopen('https://pypi.org/pypi/atomworks/json'))
vs=sorted(d['releases'].keys())
print('versions:', vs)
print('latest:', d['info']['version'])
" 2>&1 | tail -10

echo "===== 6. release dates, to pick the one contemporary with the repo commit (2026-10-05) ====="
python - <<'PY'
import json, urllib.request
try:
    d = json.load(urllib.request.urlopen('https://pypi.org/pypi/atomworks/json', timeout=60))
    rows = []
    for v, files in d['releases'].items():
        if files:
            rows.append((files[0].get('upload_time', '?'), v))
    for t, v in sorted(rows):
        print(t, v)
except Exception as e:
    print('PyPI query failed:', e)
PY
echo "DONE"
