#!/bin/bash
#SBATCH --job-name=cx-verify
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# CPU-only: everything here must pass before any GPU time is spent.
set -uo pipefail
PILOT=/scratch/$USER/pilot
REPO=$PILOT/Proteina-Complexa
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export JAX_PLATFORMS=cpu   # source: chosen by me — this node has no GPU; stops the jax CUDA plugin from erroring on import
cd "$REPO" || exit 10
source .venv/bin/activate || exit 11

echo "PROGRESS 1/5 patching .env  $(date -Is)"
# complexa init copied .env_example verbatim, so the paths are still placeholders.
sed -i "s|^LOCAL_CODE_PATH=.*|LOCAL_CODE_PATH=$REPO|"            .env
sed -i "s|^LOCAL_DATA_PATH=.*|LOCAL_DATA_PATH=$REPO/assets|"     .env
grep -E "^(LOCAL_CODE_PATH|LOCAL_DATA_PATH|AF2_DIR|DATA_PATH|COMMUNITY_MODELS_PATH|DSSP_EXEC)=" .env
python - <<'PY'
from dotenv import dotenv_values
v = dotenv_values(".env")
import os
for k in ("LOCAL_CODE_PATH","AF2_DIR","DATA_PATH","COMMUNITY_MODELS_PATH","ESM_DIR"):
    p = v.get(k)
    print(f"RESOLVED {k}={p} exists={os.path.exists(p) if p else None}")
PY

echo "PROGRESS 2/5 imports  $(date -Is)"
python - <<'PY'
import traceback, importlib
mods = ["torch","jax","haiku","colabdesign","proteinfoundation",
        "proteinfoundation.rewards.alphafold2_reward",
        "proteinfoundation.utils.colabdesign_utils","ProteinMPNN"]
for m in mods:
    try:
        mod = importlib.import_module(m)
        print(f"IMPORT_OK {m} {getattr(mod,'__version__','-')}")
    except Exception as e:
        print(f"IMPORT_FAIL {m} {type(e).__name__}: {e}")
        traceback.print_exc()
PY
echo "imports_exit=$?"

echo "PROGRESS 3/5 target entry + file  $(date -Is)"
python - <<'PY'
import yaml, os
d = yaml.safe_load(open("configs/targets/targets_dict.yaml"))["target_dict_cfg"]["33_TrkA"]
print("TARGET_ENTRY", d)
p = d["target_path"]
print("TARGET_FILE", p, "exists=", os.path.exists(p), "bytes=", os.path.getsize(p) if os.path.exists(p) else None)
chains = set(); resid = set()
for line in open(p):
    if line.startswith(("ATOM","HETATM")):
        chains.add(line[21]); resid.add(int(line[22:26]))
print("TARGET_CHAINS", sorted(chains), "RESID_RANGE", min(resid), max(resid), "NRES", len(resid))
PY

echo "PROGRESS 4/5 complexa validate  $(date -Is)"
complexa validate design configs/search_binder_local_pipeline.yaml 2>&1 | tail -40
echo "validate_exit=$?"

echo "PROGRESS 5/5 hydra config resolution dry check  $(date -Is)"
python - <<'PY'
from dotenv import load_dotenv; load_dotenv()
from hydra import compose, initialize_config_dir
from omegaconf import OmegaConf
import os
with initialize_config_dir(config_dir=os.path.abspath("configs"), version_base=None):
    cfg = compose(config_name="search_binder_local_pipeline",
                  overrides=["++generation.task_name=33_TrkA"])
    print("REWARD_MODEL:", OmegaConf.to_yaml(cfg.generation.reward_model))
    print("SEARCH:", OmegaConf.to_yaml(cfg.generation.search))
    print("NSTEPS:", cfg.generation.args.nsteps)
    print("TARGET_PATH_RESOLVED:", cfg.generation.dataloader.dataset.conditional_features[0].pdb_path)
    print("HOTSPOTS:", cfg.generation.dataloader.dataset.conditional_features[0].target_hotspots)
    print("INPUT_SPEC:", cfg.generation.dataloader.dataset.conditional_features[0].input_spec)
    print("NRES_RANGE:", cfg.generation.dataloader.dataset.nres.low, cfg.generation.dataloader.dataset.nres.high)
    print("METRIC:", OmegaConf.to_yaml(cfg.metric))
PY
echo "hydra_exit=$?"
echo "PROGRESS done $(date -Is)"
