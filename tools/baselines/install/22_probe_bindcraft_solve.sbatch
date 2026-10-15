#!/bin/bash
#SBATCH --job-name=bl22_probe
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:35:00
#SBATCH --output=/scratch/%u/complexa_week5/logs/%x_%j.out
#
#   sbatch 22_probe_bindcraft_solve.sbatch <variant>
#
# Locate what in BindCraft's package list will not resolve. Every variant is --dry-run:
# nothing is downloaded, nothing is linked, the prefix is not touched.
#
# ------------------------------------------------------------------- what came before
#
#   classic solver, flexible priority, 3 channels    3h58m   cancelled
#   libmamba 2.3.2, flexible priority, 3 channels    4h00m   killed by walltime
#   libmamba 2.3.2, strict priority,   3 channels    30m00s  timeout (job 11100568)
#
# The third one is the informative failure: strict priority is the standard remedy for
# a slow conda solve and it did not even change the shape of the problem. So the cost
# is not channel mixing alone.
#
# ------------------------------------------------------------------------- the probes
#
#   declared    the two channels the installer actually asks for, and only those.
#               Measured: the global condarc adds `defaults`, so every attempt so far
#               searched three channels while install_bindcraft.sh declares two:
#                   conda config --show channels  ->  conda-forge, nvidia, defaults
#                   install_bindcraft.sh          ->  -c conda-forge -c nvidia
#               --override-channels RESTORES the declared environment rather than
#               deviating from it. That distinction is the whole point.
#
#   mamba       the same specs through standalone mamba. install_bindcraft.sh takes
#               `-p mamba` as a first-class documented option, so this is the upstream
#               installer used as upstream offers it, not a substitution.
#
#   nogpu       everything EXCEPT jax, jaxlib, cuda-nvcc and cudnn. Diagnostic only -
#               an environment without them cannot run BindCraft. If this solves in
#               seconds, the GPU block is the cost and the rest is innocent.
#
#   gpuonly     ONLY jax, jaxlib, cuda-nvcc, cudnn. The other half of the bisection.
#               If this is the slow one, it names the four specs to discuss.
#
# None of the four installs anything. Pinning a version range WOULD be a deviation from
# the declared environment and is deliberately not among them: that is Jiahe's call.

set -uo pipefail
VARIANT=${1:?usage: sbatch 22_probe_bindcraft_solve.sbatch declared|mamba|nogpu|gpuonly}
R=/scratch/$USER/complexa_week5
CONDA=$R/miniconda3/bin/conda
PREFIX=$R/miniconda3/envs/BindCraft

BASE=(pip pandas matplotlib 'numpy<2.0.0' biopython scipy pdbfixer seaborn
      libgfortran5 tqdm jupyter ffmpeg fsspec py3dmol
      chex dm-haiku 'flax<0.10.0' dm-tree joblib ml-collections immutabledict optax)
GPU=('jax>=0.4,<=0.6.0' 'jaxlib>=0.4,<=0.6.0=*cuda*' cuda-nvcc cudnn)

echo "PROGRESS variant=$VARIANT host=$(hostname) started=$(date -Is)"
echo "prefix:  $PREFIX  ($(ls $PREFIX/conda-meta/*.json 2>/dev/null | wc -l) packages linked)"
echo "python:  $(ls $PREFIX/conda-meta/python-*.json 2>/dev/null | xargs -n1 basename | sed 's/.json//')"
echo

BIN=$CONDA
EXTRA=(--override-channels)
case "$VARIANT" in
  declared) SPECS=("${BASE[@]}" "${GPU[@]}") ;;
  nogpu)    SPECS=("${BASE[@]}") ;;
  gpuonly)  SPECS=("${GPU[@]}") ;;
  mamba)
    SPECS=("${BASE[@]}" "${GPU[@]}")
    module load miniforge3/26.7.2-0 2>/dev/null
    BIN=$(command -v mamba || true)
    if [ -z "$BIN" ]; then
      echo "FATAL: the miniforge3 module did not put mamba on PATH. Nothing to probe."
      echo "       module list says:"; module list 2>&1 | sed 's/^/         /'
      exit 30
    fi
    echo "mamba:   $BIN  ($($BIN --version 2>&1 | head -2 | tr '\n' ' '))"
    ;;
  *) echo "FATAL: unknown variant '$VARIANT'"; exit 2 ;;
esac

echo "specs (${#SPECS[@]}):"
printf '  %s\n' "${SPECS[@]}"
echo "channels: conda-forge, nvidia  (--override-channels, so the condarc's 'defaults' is excluded)"
echo

START=$(date +%s)
CONDA_OVERRIDE_CUDA=12.8 CONDA_CHANNEL_PRIORITY=strict \
  timeout 1700 "$BIN" install -p "$PREFIX" "${SPECS[@]}" \
    "${EXTRA[@]}" -c conda-forge -c nvidia --dry-run -y 2>&1 | tail -60
RC=${PIPESTATUS[0]}
ELAPSED=$(( $(date +%s) - START ))

echo
echo "===== variant=$VARIANT rc=$RC after ${ELAPSED}s ====="
case "$RC" in
  0)   echo "SOLVED in ${ELAPSED}s." ;;
  124) echo "TIMED OUT at 1700s. This variant is as unsolvable as the full list." ;;
  *)   echo "rc=$RC - read the tail. An UnsatisfiableError names conflicting specs and"
       echo "is a different finding from a search that never ends." ;;
esac
exit "$RC"
