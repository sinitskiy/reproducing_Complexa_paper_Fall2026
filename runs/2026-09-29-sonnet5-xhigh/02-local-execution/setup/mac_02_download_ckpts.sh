#!/bin/bash
# Step 2: initialize the runtime config and download the Complexa protein weights only.
# Deliberately narrower than the reference run's own downloads: this smoke test uses
# search.algorithm=single-pass, reward_model=null, refinement.algorithm=null — i.e.
# generation only, so ProteinMPNN/AF2/RF3/ESM2 weights are never touched and were not
# downloaded, saving several GB and avoiding an unrelated HF/NGC auth surface.
set -e

REPO_DIR="$1"
cd "$REPO_DIR"
source .venv/bin/activate

# wget is required by complexa download and is not preinstalled on macOS.
if ! command -v wget &>/dev/null; then
  brew install wget
fi

cp .env_example .env
sed -i '' "s|LOCAL_CODE_PATH=/path/to/Proteina-Complexa|LOCAL_CODE_PATH=$REPO_DIR|" .env
sed -i '' "s|LOCAL_DATA_PATH=/path/to/PFM_data|LOCAL_DATA_PATH=$REPO_DIR/assets|" .env

complexa init uv
source env.sh

# Complexa protein weights only: complexa.ckpt (~2.9GB) + complexa_ae.ckpt (~4.1GB)
complexa download --complexa
du -sh ckpts/
