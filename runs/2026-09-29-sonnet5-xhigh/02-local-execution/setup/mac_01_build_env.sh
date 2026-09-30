#!/bin/bash
# Step 1: build a Python 3.12 environment for Proteina-Complexa on macOS/Apple Silicon.
# Deviates from env/build_uv_env.sh (upstream) in exactly one way: every CUDA-specific
# index/wheel is replaced with the plain macOS/arm64 build, because there is no NVIDIA
# GPU on this host for CUDA wheels to target.
set -e

REPO_DIR="$1"   # path to the cloned Proteina-Complexa checkout
cd "$REPO_DIR"

export UV_CACHE_DIR="$REPO_DIR/../.uv-cache"
export UV_HTTP_TIMEOUT=180
UV=uv   # use whatever uv is on PATH; a langflow-bundled uv 0.7.17 was used for this run

# [1] venv, Python 3.12 (repo requires >=3.12; system python was 3.9.6)
"$UV" venv --python 3.12 --prompt complexa-mac "$REPO_DIR/.venv"
source "$REPO_DIR/.venv/bin/activate"

# [2] PyTorch — plain macOS/arm64 wheel (MPS-capable), NOT +cu126
"$UV" pip install torch torchvision torchaudio
python -c "import torch; print(torch.__version__, 'mps available:', torch.backends.mps.is_available())"

# [3] base project deps from pyproject.toml
"$UV" pip install --index-strategy unsafe-best-match -e "$REPO_DIR"

# [4] Graphein + Atomworks (unchanged from upstream — pure-Python / already portable)
"$UV" pip install graphein==1.7.7 --no-deps
"$UV" pip install "atomworks[ml,openbabel,dev]"

# [5] ColabDesign / AlphaFold-ColabFold / local colabdesign / JAX
#     Upstream pins jax==0.4.29+cuda12 from a Google Cloud Storage CUDA index.
#     There is no CUDA build for macOS, so this installs whatever CPU jax the
#     resolver picks from PyPI instead (landed on jax==0.11.2, CpuDevice).
"$UV" pip install colabdesign==1.1.1 alphafold-colabfold==2.3.7
"$UV" pip install -e "$REPO_DIR/community_models/colabdesign"
"$UV" pip install flax==0.9.0 --no-deps
python -c "import jax; print('jax', jax.__version__, jax.devices())"

# [6] PyTorch Geometric extensions.
#     Upstream installs prebuilt wheels from https://data.pyg.org/whl/torch-2.7.0+cu126.html
#     (CUDA+Linux only). No macOS/arm64 prebuilt wheels exist for torch-scatter/
#     torch-sparse/torch-cluster, so these are BUILT FROM SOURCE against the local
#     torch install. --no-build-isolation is required or the build can't see torch
#     (see bug: "ModuleNotFoundError: No module named 'torch'" during build_wheel).
"$UV" pip install torch_geometric
"$UV" pip install --no-build-isolation torch_scatter                 # ~42s to build
"$UV" pip install --no-build-isolation torch_sparse torch_cluster    # ~2min to build

# [7] biotite version override, same as upstream's final step
"$UV" pip install biotite==1.6.0

echo "Environment build complete."
