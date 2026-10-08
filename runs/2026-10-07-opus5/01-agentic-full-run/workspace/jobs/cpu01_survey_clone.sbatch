#!/bin/bash
#SBATCH --job-name=cpu01_survey
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
# CPU-only job: costs zero GPU-hours. partition/time/gres come from connector.py submit flags.
set -uo pipefail

echo "PROGRESS 0/7 start $(date -u +%FT%TZ) host=$(hostname)"
RUN=/scratch/$USER/complexa_2026-10-07
mkdir -p "$RUN"/{repo,logs,ckpt,work} || { echo "FATAL mkdir RUN"; exit 10; }
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME"
echo "RUNDIR=$RUN"

echo "PROGRESS 1/7 real quota on every volume the runtime touches (S1)"
for v in /home/$USER /scratch/$USER /tmp; do
  echo "--- df $v ---"; df -h "$v" 2>&1 | tail -2
done
echo "--- quota tools present? ---"
for q in quota lfs vastquota mmlsquota du_quota; do
  command -v $q >/dev/null 2>&1 && echo "HAVE $q" || echo "MISSING $q"
done
echo "--- quota attempts (non-fatal) ---"
quota -s 2>&1 | head -20 || true
lfs quota -h -u "$USER" /scratch 2>&1 | head -10 || true
echo "--- actual usage by du (authoritative where quota cmd absent) ---"
du -sh /home/$USER 2>/dev/null | tail -1 || echo "du /home failed"
du -sh /scratch/$USER 2>/dev/null | tail -1 || echo "du /scratch failed (may not exist yet)"

echo "PROGRESS 2/7 does the model repo exist? (go/no-go)"
for url in \
  https://github.com/NVIDIA-BioNeMo/Proteina-Complexa.git \
  https://github.com/NVIDIA-Digital-Bio/proteina.git ; do
  echo "--- ls-remote $url ---"
  timeout 120 git ls-remote --heads "$url" 2>&1 | head -5
  echo "ls-remote rc=$?"
done

echo "PROGRESS 3/7 clone the stated repo"
cd "$RUN/repo" || exit 11
if [ ! -d Proteina-Complexa/.git ]; then
  timeout 600 git clone --depth 1 https://github.com/NVIDIA-BioNeMo/Proteina-Complexa.git 2>&1 | tail -20
  CLONE_RC=${PIPESTATUS[0]}
  echo "clone rc=$CLONE_RC"
else
  echo "already cloned"; CLONE_RC=0
fi

if [ "${CLONE_RC:-1}" -ne 0 ]; then
  echo "FATAL clone failed rc=$CLONE_RC - stated repo not reachable. Stopping; this is a finding, not a detour."
  echo "PROGRESS abort"
  exit 12
fi

cd Proteina-Complexa || exit 13
echo "PROGRESS 4/7 repo identity"
git rev-parse HEAD
git log -1 --format='%H %ci %s'
echo "--- top-level ---"; ls -la
echo "PROGRESS 5/7 declared dependencies (gpu-env-build step 1 order)"
for f in pyproject.toml requirements.txt requirements-dev.txt environment.yml setup.py uv.lock Dockerfile Makefile; do
  [ -f "$f" ] && { echo "=== $f (first 120 lines) ==="; head -120 "$f"; } || echo "=== $f absent ==="
done
echo "--- install scripts / CLI ---"
ls -la scripts/ 2>/dev/null | head -30
find . -maxdepth 3 -name "*.sh" -o -maxdepth 3 -name "cli*.py" 2>/dev/null | head -20
echo "--- README head ---"; head -80 README.md 2>/dev/null

echo "PROGRESS 6/7 targets dict and refinement config (brief Structure retrieval + category 5)"
find . -path ./.git -prune -o -name "targets_dict.yaml" -print 2>/dev/null
for p in configs/targets/targets_dict.yaml; do
  [ -f "$p" ] && { echo "=== $p ==="; wc -l "$p"; grep -n -iE "trka|ifnar|vegf|1www|2lag|1bjl|1bj1" "$p" | head -40; } || echo "$p absent"
done
echo "--- refinement.algorithm references ---"
grep -rn "refinement" --include=*.yaml --include=*.py . 2>/dev/null | grep -iE "algorithm|refine" | head -20

echo "PROGRESS 7/7 checkpoint availability WITHOUT downloading"
grep -rniE "NV-Proteina-Complexa|huggingface|hf_hub|snapshot_download|complexa.ckpt|complexa_ae.ckpt" \
  --include=*.py --include=*.md --include=*.yaml . 2>/dev/null | head -25
echo "DONE $(date -u +%FT%TZ)"
