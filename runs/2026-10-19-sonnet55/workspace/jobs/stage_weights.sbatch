#!/bin/bash
#SBATCH --job-name=hw6_weights
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
# CPU-only weight staging (S6): repo's own env/download_startup.sh, then independent completeness checks.
# The repo script wraps the complexa download in `|| true`, so success is verified here, not trusted.
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
export PYTHONUNBUFFERED=1 HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
source "$BASE/env/.venv/bin/activate"
cd "$R"

echo "PROGRESS 1/3 download (Complexa protein + ProteinMPNN + AF2; ESM2/RF3/LigandMPNN not needed)"
bash env/download_startup.sh --complexa --pmpnn --af2
echo "download script exit code: $?"

echo "PROGRESS 2/3 file inventory"
ls -l --time-style=long-iso ckpts/ community_models/ckpts/AF2/ community_models/ckpts/ProteinMPNN/* 2>&1 | head -60
du -sh ckpts community_models/ckpts/AF2 2>&1

echo "PROGRESS 3/3 completeness: load both checkpoints on CPU (truncated pickle fails here)"
python - <<'PY'
import os, sys, torch
bad = 0
for f in ["ckpts/complexa.ckpt", "ckpts/complexa_ae.ckpt"]:
    if not os.path.isfile(f) or os.path.getsize(f) == 0:
        print("MISSING", f); bad += 1; continue
    try:
        ck = torch.load(f, map_location="cpu", weights_only=False)
        keys = list(ck.keys())[:6] if isinstance(ck, dict) else type(ck)
        print("LOADED", f, os.path.getsize(f), "bytes; top keys:", keys)
    except Exception as e:
        print("FAILED_LOAD", f, repr(e)); bad += 1
af = "community_models/ckpts/AF2/params_model_5_ptm.npz"
print("AF2 params_model_5_ptm.npz present:", os.path.isfile(af), os.path.getsize(af) if os.path.isfile(af) else 0)
bad += 0 if os.path.isfile(af) else 1
sys.exit(1 if bad else 0)
PY
rc=$?; echo "completeness check exit code: $rc"; exit "$rc"
