#!/bin/bash
# Step 4: write the version record. This is not bookkeeping, it is a protocol
# requirement and an R8 requirement, and it is the thing that makes 1.1-1.3
# comparable to each other and to week 4's Complexa curves.
#
# EVALUATION_PROTOCOL.md section 2.5: "Same GPU SKU, driver, container, and
# single-tenancy for every arm." You cannot assert that afterwards; you record it.
# TRUST_GUARDRAILS.md R8 additionally wants the alignment binary's version string
# shipped with any headline count.
#
# Run this once per person, on a GPU node, and commit the output next to your
# target's results. If two people's files disagree on driver or SKU, their targets
# are not comparable and the analysis has to say so rather than pooling them.
#
#SBATCH --job-name=bl04_versions
#SBATCH --partition=gpu
#SBATCH --gres=gpu:h200:1
#SBATCH --time=00:15:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"
OUT=$ROOT/shared/versions_${USER}_$(date -u +%Y%m%dT%H%M%SZ).txt
mkdir -p "$ROOT/shared"

{
  echo "# Environment record for EVALUATION_PROTOCOL.md section 2.5 and TRUST_GUARDRAILS R8"
  echo "# Written by 04_record_versions.sbatch, subtask 1.0"
  echo "generated_utc   $(date -u +%FT%TZ)"
  echo "user            $USER"
  echo "slurm_job_id    ${SLURM_JOB_ID:-unset}"
  echo "host            $(hostname -f)"
  echo "partition       ${SLURM_JOB_PARTITION:-unset}"
  echo "account         ${SLURM_JOB_ACCOUNT:-unset}"
  echo

  echo "## GPU and driver (the pinned SKU, section 2.5)"
  nvidia-smi --query-gpu=name,driver_version,memory.total,compute_cap \
             --format=csv,noheader 2>/dev/null || echo "  nvidia-smi unavailable"
  echo "  gres_requested  ${SLURM_JOB_GRES:-unset}"
  echo "  gpus_on_node    $(nvidia-smi -L 2>/dev/null | wc -l)"
  echo
  echo "## Single tenancy (section 2.5: no arm may share a device)"
  echo "  other processes visible on this GPU:"
  nvidia-smi --query-compute-apps=pid,process_name,used_memory \
             --format=csv,noheader 2>/dev/null | sed 's/^/    /' || echo "    none reported"
  echo

  echo "## Pinned commits"
  for d in BindCraft BoltzDesign1 alpha-design novobench; do
    if [ -d "$ROOT/$d/.git" ]; then
      printf "  %-14s %s\n" "$d" "$(git -C "$ROOT/$d" rev-parse HEAD)"
    else
      printf "  %-14s MISSING\n" "$d"
    fi
  done
  echo

  echo "## Conda environments"
  conda env list 2>/dev/null | sed 's/^/  /'
  echo

  for env in BindCraft boltz_design alphadesign; do
    echo "## $env package versions"
    if [ -d "$CONDA_ROOT/envs/$env" ]; then
      "$CONDA_ROOT/envs/$env/bin/python" - <<'PY' 2>/dev/null | sed 's/^/  /'
import importlib.metadata as m
for p in ("jax", "jaxlib", "torch", "numpy", "biopython", "pyrosetta",
          "colabdesign", "boltz", "alphafold", "novobench", "matplotlib"):
    try:
        print(f"{p:14s} {m.version(p)}")
    except Exception:                             # noqa: BLE001
        pass
PY
    else
      echo "  env not installed"
    fi
    echo
  done

  echo "## Alignment binary (R8 requires this string with any unique-success count)"
  for exe in TMalign TMscore USalign tmalign; do
    if command -v "$exe" >/dev/null 2>&1; then
      printf "  %-10s %s\n" "$exe" "$(command -v "$exe")"
      "$exe" 2>&1 | head -3 | sed 's/^/    /'
    fi
  done
  command -v TMalign >/dev/null 2>&1 || \
    echo "  WARNING: no TM-align binary on PATH. CLUSTERING_PREREGISTRATION.md needs"
  command -v TMalign >/dev/null 2>&1 || \
    echo "           TM-score to collapse duplicates, and R8 needs its version string."
  echo

  echo "## Shared assets"
  printf "  af2_params      %s files, %s\n" \
    "$(ls "$ROOT/shared/af2_params" 2>/dev/null | wc -l)" \
    "$(du -sh "$ROOT/shared/af2_params" 2>/dev/null | cut -f1)"
  printf "  boltz_cache     %s\n" "$(du -sh "$ROOT/boltz_cache" 2>/dev/null | cut -f1)"
  printf "  msa_cache       %s files\n" "$(ls "$ROOT/shared/msa_cache" 2>/dev/null | wc -l)"
  echo

  echo "## Quota, as settled by subtask 1.5 (per-user, 8 submitted jobs each)"
  sacctmgr -nP show assoc where user="$USER" \
    format=Account,User,Partition,QOS,GrpTRES,MaxSubmitJobs 2>/dev/null | sed 's/^/  /'
} | tee "$OUT"

echo
echo "===== written to $OUT ====="
echo "Commit this next to your target's results. Two people whose records differ on"
echo "GPU name or driver_version do NOT have comparable targets."
