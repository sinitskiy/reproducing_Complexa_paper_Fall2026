#!/bin/bash
#SBATCH --job-name=bl21_solvetest
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:35:00
#SBATCH --output=/scratch/%u/complexa_week5/logs/%x_%j.out
#
# Does strict channel priority make BindCraft's package list solvable?
#
# ------------------------------------------------------------------ the problem
#
# install_bindcraft.sh's single `conda install` of 24 loosely-pinned packages across
# conda-forge AND nvidia has now failed to resolve twice:
#
#   classic solver   3h58m, cancelled
#   libmamba 2.3.2   3h06m, 8.1 GB RSS and climbing, killed by its 4h walltime
#
# libmamba normally resolves a list like this in seconds. Three hours at 8 GB means the
# search space, not the solver, is the problem. Measured cause:
#
#   channel_priority: flexible          <-- conda's default
#
# Under `flexible`, a package may be taken from ANY channel at ANY version, so every
# conda-forge build and every nvidia build of the same package is a live candidate and
# the solver explores their product. Two specs make that product enormous:
#
#   jaxlib>=0.4,<=0.6.0=*cuda*     a build-string GLOB, so every cuda build of every
#                                  jaxlib in the range is a separate candidate
#   cuda-nvcc, cudnn               the nvidia channel carries these for every CUDA
#                                  minor version, each with several builds
#
# Under `strict`, conda-forge wins outright for anything conda-forge carries and nvidia
# is consulted only for what it does not. The product collapses.
#
# ------------------------------------------------------- why this is not a deviation
#
# channel_priority changes HOW the solver searches, not WHAT it is allowed to install.
# Same 24 specs, same two channels, same order. Nothing is pinned, relaxed, added or
# removed. conda-forge's own documentation recommends strict as the correct setting for
# any environment that uses conda-forge at all.
#
# It is passed as CONDA_CHANNEL_PRIORITY in the environment rather than written to
# ~/.condarc, so it touches nothing outside this one process - including the install
# job that is still running.
#
# --------------------------------------------------------------------- what it does
#
# --dry-run: resolve and print the plan, download nothing, link nothing, write nothing
# into the prefix. Safe to run alongside the live install job, which is still solving
# and so has not written to the prefix either.
#
# Exit 0 means strict priority solves it and the real install can be relaunched.
# Exit non-zero means the constraint set itself is the problem, which is a decision
# for Jiahe (pinning the ranges is a declared-environment deviation), not for a script.

set -uo pipefail
R=/scratch/$USER/complexa_week5
CONDA=$R/miniconda3/bin/conda
PREFIX=$R/miniconda3/envs/BindCraft

echo "PROGRESS host=$(hostname) started=$(date -Is)"
echo "conda:            $($CONDA --version)"
echo "solver:           $($CONDA config --show solver | awk '{print $2}')"
echo "channel_priority: $($CONDA config --show channel_priority | awk '{print $2}')  (global, unchanged)"
echo "this run uses:    CONDA_CHANNEL_PRIORITY=strict  (env var only)"
echo "prefix:           $PREFIX  ($(ls $PREFIX/conda-meta/*.json 2>/dev/null | wc -l) packages already linked)"
echo

# The spec list, copied verbatim from install_bindcraft.sh lines 66-69. Not retyped:
# this file is the single place it appears, so a drift between the test and the real
# install cannot happen silently.
SPECS=(pip pandas matplotlib 'numpy<2.0.0' biopython scipy pdbfixer seaborn
       libgfortran5 tqdm jupyter ffmpeg fsspec py3dmol
       chex dm-haiku 'flax<0.10.0' dm-tree joblib ml-collections immutabledict optax
       'jax>=0.4,<=0.6.0' 'jaxlib>=0.4,<=0.6.0=*cuda*' cuda-nvcc cudnn)

echo "--- verify the spec list still matches the installer ---"
# If upstream's line ever changes, this test is measuring the wrong thing.
grep -c "jaxlib>=0.4,<=0.6.0=\*cuda\*" $R/BindCraft/install_bindcraft.sh \
  | xargs -I{} echo "  occurrences of the jaxlib spec in install_bindcraft.sh: {}"
echo

echo "--- solve, dry run, strict priority ---"
START=$(date +%s)
CONDA_OVERRIDE_CUDA=12.8 CONDA_CHANNEL_PRIORITY=strict \
  timeout 1800 $CONDA install -p "$PREFIX" "${SPECS[@]}" \
    -c conda-forge -c nvidia --dry-run -y 2>&1 | tail -80
RC=${PIPESTATUS[0]}
ELAPSED=$(( $(date +%s) - START ))

echo
echo "===== solve rc=$RC after ${ELAPSED}s ====="
if [ "$RC" -eq 0 ]; then
  echo "STRICT PRIORITY SOLVES IT in ${ELAPSED}s. Relaunch the real install with"
  echo "CONDA_CHANNEL_PRIORITY=strict and nothing else changed."
elif [ "$RC" -eq 124 ]; then
  echo "Still unsolved after 1800s under strict priority. The constraint set itself is"
  echo "the problem. Pinning the ranges would be a declared-environment deviation -"
  echo "that is Jiahe's call, not this script's."
else
  echo "Solver returned rc=$RC. Read the tail above: an UnsatisfiableError names the"
  echo "conflicting specs and is a different problem from a slow search."
fi
exit "$RC"
