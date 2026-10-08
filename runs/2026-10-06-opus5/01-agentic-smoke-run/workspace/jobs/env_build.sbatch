#!/bin/bash
#SBATCH --job-name=cx-envbuild
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
# No #SBATCH --partition / --gres / --time here: connector.py submit supplies them.
# CPU-only job on purpose: environment build and weight staging must not hold a GPU.
#   source for cpus/mem: chosen by me, no external source (pip/uv builds are CPU+RAM bound)

set -uo pipefail

PILOT=/scratch/$USER/pilot                 # source: chosen by me, no external source
REPO=$PILOT/Proteina-Complexa
export HF_HOME=/scratch/$USER/hf           # source: connector/compute/AGENTS_gpu_section.md "Quota"
export PIP_CACHE_DIR=/scratch/$USER/pip    # source: same
export TORCH_HOME=/scratch/$USER/torch     # source: same
export UV_CACHE_DIR=$PILOT/.uv-cache       # source: env/build_uv_env.sh sets this itself; set here too for the download step
export PATH="$HOME/.local/bin:$PATH"
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME"

echo "PROGRESS 0/7 start $(date -Is) node=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "=== quota before (every volume this job writes to) ==="
quota -s -f /home 2>/dev/null | grep -v Unable
quota -s -f /scratch 2>/dev/null | grep -v Unable
df -h /tmp | tail -1

cd "$REPO" || { echo "FATAL: repo not found at $REPO"; exit 10; }
echo "PROGRESS 1/7 repo_commit=$(git rev-parse HEAD)"

echo "PROGRESS 2/7 building uv env (full install) $(date -Is)"
t0=$(date +%s)
bash ./env/build_uv_env.sh --python 3.12 2>&1
rc_build=$?
t1=$(date +%s)
echo "PROGRESS 2/7 build_uv_env.sh exit=$rc_build elapsed_s=$((t1-t0))"
if [ ! -x "$REPO/.venv/bin/python" ]; then
  echo "FATAL: no .venv/bin/python after build (exit=$rc_build)"; exit 11
fi

source "$REPO/.venv/bin/activate"
echo "PROGRESS 3/7 python=$(which python) ver=$(python -V 2>&1)"
python - <<'PY' 2>&1
import importlib
for m in ("torch","jax","colabdesign","hydra","lightning","proteinfoundation"):
    try:
        mod = importlib.import_module(m)
        print(f"IMPORT_OK {m} {getattr(mod,'__version__','?')}")
    except Exception as e:
        print(f"IMPORT_FAIL {m} {type(e).__name__}: {e}")
PY

echo "PROGRESS 4/7 complexa init $(date -Is)"
complexa init 2>&1 | tail -20; echo "complexa_init_exit=$?"

echo "PROGRESS 5/7 staging weights (complexa ckpts + ProteinMPNN + AF2) $(date -Is)"
t2=$(date +%s)
bash ./env/download_startup.sh --complexa 2>&1 | grep -v "^\s*$" | tail -20
echo "download_complexa_exit=$?"
bash ./env/download_startup.sh --pmpnn 2>&1 | tail -15
echo "download_pmpnn_exit=$?"
bash ./env/download_startup.sh --af2 2>&1 | tail -15
echo "download_af2_exit=$?"
t3=$(date +%s)
echo "PROGRESS 5/7 downloads elapsed_s=$((t3-t2))"

echo "PROGRESS 6/7 verifying staged artifacts $(date -Is)"
echo "--- complexa checkpoints ---"
ls -l "$REPO/ckpts/" 2>/dev/null
for f in complexa.ckpt complexa_ae.ckpt; do
  p="$REPO/ckpts/$f"
  if [ -s "$p" ]; then
    echo "SIZE $f $(stat -c%s "$p") bytes  sha256_head=$(head -c 104857600 "$p" | sha256sum | cut -c1-16)"
    python - "$p" <<'PY'
import sys, torch
p = sys.argv[1]
try:
    d = torch.load(p, map_location="cpu", weights_only=False)
    keys = list(d.keys())[:6] if isinstance(d, dict) else type(d).__name__
    print(f"CKPT_LOADABLE {p.split('/')[-1]} keys={keys}")
except Exception as e:
    print(f"CKPT_BROKEN {p.split('/')[-1]} {type(e).__name__}: {e}")
PY
  else
    echo "MISSING $f"
  fi
done
echo "--- AF2 params ---"
ls -l "$REPO/community_models/ckpts/AF2/" 2>/dev/null | head -20
echo "--- ProteinMPNN weights ---"
ls -l "$REPO/community_models/ProteinMPNN/vanilla_model_weights/" 2>/dev/null

echo "=== quota after ==="
quota -s -f /home 2>/dev/null | grep -v Unable
quota -s -f /scratch 2>/dev/null | grep -v Unable
du -sh "$PILOT" 2>/dev/null

echo "PROGRESS 7/7 done $(date -Is)"
