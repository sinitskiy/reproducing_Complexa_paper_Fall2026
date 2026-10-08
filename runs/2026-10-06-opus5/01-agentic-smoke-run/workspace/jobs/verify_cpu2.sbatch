#!/bin/bash
#SBATCH --job-name=cx-verify2
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
set -uo pipefail
REPO=/scratch/$USER/pilot/Proteina-Complexa
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export JAX_PLATFORMS=cpu
cd "$REPO" || exit 10
source .venv/bin/activate || exit 11

echo "PROGRESS 1/3 full inference-path imports $(date -Is)"
python - <<'PY'
import traceback, importlib
mods = ["proteinfoundation.utils.pdb_utils",
        "proteinfoundation.rewards.alphafold2_reward",
        "proteinfoundation.rewards.reward_utils",
        "proteinfoundation.search.search_factory",
        "proteinfoundation.proteina",
        "proteinfoundation.generate",
        "proteinfoundation.filter",
        "proteinfoundation.evaluate",
        "proteinfoundation.analyze",
        "proteinfoundation.utils.colabdesign_utils"]
bad = 0
for m in mods:
    try:
        importlib.import_module(m); print(f"IMPORT_OK {m}")
    except Exception as e:
        bad += 1
        print(f"IMPORT_FAIL {m} {type(e).__name__}: {e}")
        traceback.print_exc()
print(f"IMPORT_SUMMARY failures={bad}")
PY

echo "PROGRESS 2/3 target parse through the patched code path $(date -Is)"
python - <<'PY'
import traceback
from dotenv import load_dotenv; load_dotenv("/scratch/" + __import__("os").environ["USER"] + "/pilot/Proteina-Complexa/.env")
try:
    from proteinfoundation.utils.pdb_utils import load_target_from_pdb
except Exception:
    from proteinfoundation.utils import pdb_utils
    cands = [n for n in dir(pdb_utils) if "target" in n.lower()]
    print("TARGET_FNS", cands)
    load_target_from_pdb = None
try:
    from atomworks.io.utils.query import AtomSelectionStack
    from atomworks.io import load_any
    s = AtomSelectionStack.from_contig("X282-382")
    st = load_any("./assets/target_data/alpha_proteo_targets/1www_cropped.pdb", model=1)
    m = s.get_mask(st)
    print("SELECTION_OK selected_atoms=", int(m.sum()), "of", len(m))
    sel = st[m]
    ca = sel[sel.atom_name == "CA"]
    print("CA_COUNT", len(ca), "first_res", ca.res_id[0], "last_res", ca.res_id[-1])
    hs = {"X294","X296","X333"}
    hit = [f"{a.chain_id}{a.res_id}" for a in ca if f"{a.chain_id}{a.res_id}" in hs]
    print("HOTSPOTS_FOUND", sorted(hit))
except Exception:
    traceback.print_exc()
PY

echo "PROGRESS 3/3 hydra resolution of the generate config $(date -Is)"
python - <<'PY'
import os, traceback
from dotenv import load_dotenv
load_dotenv(os.path.join(os.getcwd(), ".env"))
try:
    from hydra import compose, initialize_config_dir
    from omegaconf import OmegaConf
    with initialize_config_dir(config_dir=os.path.abspath("configs"), version_base=None):
        cfg = compose(config_name="search_binder_local_pipeline",
                      overrides=["++generation.task_name=33_TrkA"])
        g = cfg.generation
        cf = g.dataloader.dataset.conditional_features[0]
        print("RESOLVED pdb_path =", cf.pdb_path)
        print("RESOLVED input_spec =", cf.input_spec)
        print("RESOLVED hotspots =", OmegaConf.to_container(cf.target_hotspots))
        print("RESOLVED nres low/high =", g.dataloader.dataset.nres.low, g.dataloader.dataset.nres.high)
        print("RESOLVED nsteps =", g.args.nsteps, "algorithm =", g.search.algorithm,
              "replicas =", g.search.best_of_n.replicas, "max_batch_size =", g.search.max_batch_size)
        print("RESOLVED af2 reward:", OmegaConf.to_yaml(g.reward_model.reward_models.af2folding))
        print("RESOLVED metric.sequence_types =", OmegaConf.to_container(cfg.metric.sequence_types),
              "num_redesign_seqs =", cfg.metric.num_redesign_seqs,
              "inverse_folding_model =", cfg.metric.inverse_folding_model,
              "binder_folding_method =", cfg.metric.binder_folding_method)
except Exception:
    traceback.print_exc()
PY
echo "PROGRESS done $(date -Is)"
