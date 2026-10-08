#!/bin/bash
#SBATCH --job-name=cpu05_download
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
# CPU-only weight staging. Brief §Model: "Download them outside the GPU allocation". S6, skill §5.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
cd "$R" || { echo "FATAL no repo"; exit 10; }
echo "PROGRESS 0/7 start $(date -u +%FT%TZ) host=$(hostname)"

echo "PROGRESS 1/7 disk BEFORE (S1: check every volume the runtime writes to)"
df -h /scratch /home /tmp | tail -4
du -sh /scratch/$USER 2>/dev/null

echo "PROGRESS 2/7 complexa init (create .env)"
complexa init --force < /dev/null 2>&1 | tail -15
echo "init rc=${PIPESTATUS[0]}"
[ -f .env ] || { echo "FATAL .env not created"; exit 11; }

echo "PROGRESS 3/7 point .env at this checkout"
sed -i "s|^LOCAL_CODE_PATH=.*|LOCAL_CODE_PATH=$R|"                       .env
sed -i "s|^LOCAL_DATA_PATH=.*|LOCAL_DATA_PATH=/scratch/$USER/complexa_2026-10-07/data|" .env
sed -i "s|^CLUSTER_USER=.*|CLUSTER_USER=$USER|"                          .env
mkdir -p /scratch/$USER/complexa_2026-10-07/data
grep -E "^(LOCAL_CODE_PATH|LOCAL_DATA_PATH|AF2_DIR|ESM_DIR|COMMUNITY_MODELS_PATH)=" .env

echo "PROGRESS 4/7 complexa init uv (generate env.sh)"
complexa init uv --force < /dev/null 2>&1 | tail -15
echo "init-uv rc=${PIPESTATUS[0]}"
ls -la env.sh 2>/dev/null || echo "no env.sh"

echo "PROGRESS 5/7 status BEFORE download"
complexa download --status < /dev/null 2>&1 | tail -40
echo "status rc=${PIPESTATUS[0]}"

echo "PROGRESS 6/7 download Complexa protein-binder weights (complexa.ckpt + complexa_ae.ckpt)"
timeout 7200 complexa download --complexa < /dev/null 2>&1 | tail -40
DL1=${PIPESTATUS[0]}; echo "download --complexa rc=$DL1"

echo "PROGRESS 6b/7 download community models (ProteinMPNN, LigandMPNN, AF2, ESM2, RF3)"
timeout 10800 complexa download --all < /dev/null 2>&1 | tail -60
DL2=${PIPESTATUS[0]}; echo "download --all rc=$DL2"

echo "PROGRESS 7/7 verify completeness by size, before any GPU is requested"
echo "--- complexa checkpoints ---"
find /scratch/$USER -name "complexa*.ckpt" -printf "%s\t%p\n" 2>/dev/null
echo "--- community ckpts tree ---"
du -sh community_models/ckpts/* 2>/dev/null
echo "--- AF2 params ---"
ls -la community_models/ckpts/AF2/ 2>/dev/null | head -20
find community_models/ckpts/AF2 -name "params_model*" -printf "%s\t%p\n" 2>/dev/null | head -10
echo "--- ProteinMPNN weights ---"
find community_models -path "*ProteinMPNN*" -name "*.pt" -printf "%s\t%p\n" 2>/dev/null | head -10
echo "--- status AFTER ---"
complexa download --status < /dev/null 2>&1 | tail -40
echo "--- disk AFTER ---"
df -h /scratch /home | tail -3
du -sh /scratch/$USER 2>/dev/null
echo "DL1=$DL1 DL2=$DL2"
if [ "$DL1" -ne 0 ]; then echo "FATAL complexa weights incomplete"; exit "$DL1"; fi
echo "DONE $(date -u +%FT%TZ)"
