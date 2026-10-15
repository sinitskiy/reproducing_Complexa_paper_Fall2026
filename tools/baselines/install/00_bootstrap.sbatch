#!/bin/bash
# Step 0 of the shared install recipe for subtask 1.0.
#
# Installs a private Miniconda under /scratch and clones the three baseline tools
# at their pinned commits. CPU only, deliberately no --gres: holding a GPU during
# a download is waste, and the login node SIGKILLs `python -m venv` (observed
# 2026-10-06, see runs/2026-10-06-smoke-h200/build_torch_env.sbatch), so nothing
# heavy may run outside a batch job.
#
# Why a private Miniconda rather than `module load miniconda3`:
# install_bindcraft.sh hardcodes
#     source ${CONDA_BASE}/bin/activate ${CONDA_BASE}/envs/BindCraft
# where CONDA_BASE comes from `conda info --base`. With a module-loaded system
# conda that directory is read-only, and if the site redirects `conda create` to
# ~/.conda/envs then the env lands somewhere the next line does not look. Owning
# CONDA_BASE makes every assumption in both upstream install scripts hold with no
# patching. BoltzDesign1's setup.sh makes the same assumption.
#
# Nothing in this file is charged to any arm: EVALUATION_PROTOCOL.md section 2.2
# excludes weight downloads, environment builds and container pulls, because they
# are shared identically across arms.
#
#SBATCH --job-name=bl00_bootstrap
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
echo "PROGRESS step=0/6 host=$(hostname -f) started=$(date -Is)"

ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export TMPDIR=$ROOT/tmp
export PIP_CACHE_DIR=$ROOT/pip
export HF_HOME=$ROOT/hf
export TORCH_HOME=$ROOT/torch
mkdir -p "$ROOT" "$TMPDIR" "$PIP_CACHE_DIR" "$HF_HOME" "$TORCH_HOME" "$ROOT/tools"

# ---------------------------------------------------------------- 1. Miniconda
if [ -x "$CONDA_ROOT/bin/conda" ]; then
  echo "PROGRESS step=1/6 miniconda already at $CONDA_ROOT, skipping"
else
  echo "PROGRESS step=1/6 installing miniconda to $CONDA_ROOT  t=$(( $(date +%s) - START ))s"
  curl -fsSL -o "$TMPDIR/miniconda.sh" \
    https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh \
    || { echo "FATAL: miniconda download failed"; exit 11; }
  bash "$TMPDIR/miniconda.sh" -b -p "$CONDA_ROOT" \
    || { echo "FATAL: miniconda install failed"; exit 12; }
fi
export PATH="$CONDA_ROOT/bin:$PATH"
echo "conda base = $(conda info --base)"
[ "$(conda info --base)" = "$CONDA_ROOT" ] \
  || { echo "FATAL: conda info --base is not $CONDA_ROOT; the upstream install scripts will fail"; exit 13; }
conda --version

# ------------------------------------------------- 2. ~/.boltz off the home quota
# BoltzDesign1's setup.sh hardcodes Path('~/.boltz') for several GB of weights and
# boltzdesign.py reads the same path at run time, so one symlink fixes both. HPC
# home directories are small; this is the difference between a working install and
# a quota failure three GB in.
echo "PROGRESS step=2/6 pointing ~/.boltz at scratch"
mkdir -p "$ROOT/boltz_cache"
if [ -L "$HOME/.boltz" ]; then
  echo "  ~/.boltz already a symlink -> $(readlink -f "$HOME/.boltz")"
elif [ -e "$HOME/.boltz" ]; then
  echo "  WARNING: ~/.boltz exists and is NOT a symlink. Leaving it alone."
  echo "  Move it to $ROOT/boltz_cache yourself, or BoltzDesign1 will fill your home quota."
else
  ln -s "$ROOT/boltz_cache" "$HOME/.boltz"
  echo "  ~/.boltz -> $ROOT/boltz_cache"
fi

# --------------------------------------------------------- 3-5. clone the tools
# Commits are the ones week 3 pinned and verified; see each tool's README under
# runs/2026-09-29-sonnet5-xhigh-v2/baselines/.
clone_at() {
  local url=$1 dir=$2 commit=$3
  if [ -d "$ROOT/$dir/.git" ]; then
    echo "  $dir already cloned"
  else
    git clone --quiet "$url" "$ROOT/$dir" || { echo "FATAL: clone $dir failed"; return 1; }
  fi
  git -C "$ROOT/$dir" fetch --quiet --all
  git -C "$ROOT/$dir" checkout --quiet "$commit" \
    || { echo "FATAL: $dir has no commit $commit"; return 1; }
  echo "  $dir at $(git -C "$ROOT/$dir" rev-parse HEAD)"
}

echo "PROGRESS step=3/6 cloning BindCraft  t=$(( $(date +%s) - START ))s"
clone_at https://github.com/martinpacesa/BindCraft.git \
         BindCraft 7713aa0d0d351e4117a8befeb8541f3a8ebd3368 || exit 21

echo "PROGRESS step=4/6 cloning BoltzDesign1"
clone_at https://github.com/yehlincho/BoltzDesign1.git \
         BoltzDesign1 31aeedd7f187ba88dd9e92514070aee13381cb93 || exit 22
# boltz/ and LigandMPNN/ are in-tree directories, not submodules (verified: the
# repo has no .gitmodules at this commit), so a plain clone is complete.
for d in boltz LigandMPNN; do
  [ -d "$ROOT/BoltzDesign1/$d" ] && echo "    $d present" \
    || { echo "FATAL: BoltzDesign1/$d missing after clone"; exit 23; }
done

echo "PROGRESS step=5/6 cloning AlphaDesign and novobench"
clone_at https://github.com/mjendrusch/alpha-design.git \
         alpha-design bd6dddc8217716926385249e6b4856bc9b6b3f3c || exit 24
# novobench is required by alpha-design's README install steps and is missing from
# our week-3 baseline notes. Without it `pip install -e alpha-design` leaves an
# import error at run time rather than at install time.
clone_at https://github.com/mjendrusch/novobench.git novobench HEAD || {
  echo "NOTE: novobench pinned commit unknown; using default branch tip. Record it in versions.txt."
  git clone --quiet https://github.com/mjendrusch/novobench.git "$ROOT/novobench" || exit 25
}

# ------------------------------------------------------- 6. shared AF2 parameters
# All three tools fetch the identical file from the identical URL:
#   BindCraft install_bindcraft.sh  -> wget .../alphafold_params_2022-12-06.tar
#   alpha-design download_params.sh -> wget -qnc  (same URL)
#   BoltzDesign1 does not need AF2 (run_alphafold False)
# Download once, point both tools at this copy, save ~5.3 GB and one download.
echo "PROGRESS step=6/6 shared AF2 parameters  t=$(( $(date +%s) - START ))s"
AF2_DIR=$ROOT/shared/af2_params
mkdir -p "$AF2_DIR"
TAR=$AF2_DIR/alphafold_params_2022-12-06.tar
if [ -s "$AF2_DIR/params_model_1_ptm.npz" ]; then
  echo "  already extracted, skipping"
else
  wget -q -O "$TAR" \
    https://storage.googleapis.com/alphafold/alphafold_params_2022-12-06.tar \
    || { echo "FATAL: AF2 parameter download failed"; exit 31; }
  tar tf "$TAR" >/dev/null 2>&1 || { echo "FATAL: AF2 tar is corrupt"; exit 32; }
  tar -xf "$TAR" -C "$AF2_DIR"
  rm -f "$TAR"
fi
echo "  $(ls "$AF2_DIR" | wc -l) files in $AF2_DIR"
du -sh "$AF2_DIR"

# ------------------------------------------------------------- 7. TM-align
# Found missing on 2026-10-14: no TMalign/USalign binary and no module providing
# one. CLUSTERING_PREREGISTRATION.md (subtask 2.1) registers single linkage at
# TM-score >= 0.5 as the duplicate-collapse rule, and R8 (subtask 2.2) requires
# the alignment binary's version string to ship with any count derived from it.
# Neither is possible without this, so building it belongs in the shared recipe
# rather than being discovered at analysis time.
#
# Source is the single-file reference implementation from the Zhang lab. One
# translation unit, no dependencies beyond a C++ compiler.
echo "PROGRESS step=7/7 TM-align  t=$(( $(date +%s) - START ))s"
BIN=$ROOT/shared/bin
mkdir -p "$BIN"
if [ -x "$BIN/TMalign" ]; then
  echo "  already built"
else
  SRC=$ROOT/shared/src
  mkdir -p "$SRC"
  if curl -fsSL -o "$SRC/TMalign.cpp" https://zhanggroup.org/TM-align/TMalign.cpp; then
    g++ -O3 -ffast-math -lm -o "$BIN/TMalign" "$SRC/TMalign.cpp" 2>&1 | tail -5
    if [ -x "$BIN/TMalign" ]; then
      echo "  built $BIN/TMalign"
    else
      echo "  WARNING: compile failed. 2.1's clustering rule cannot be applied without it."
      echo "           Try: module load gcc && g++ -O3 -o $BIN/TMalign $SRC/TMalign.cpp"
    fi
  else
    echo "  WARNING: could not download TMalign.cpp from zhanggroup.org."
    echo "           Fetch it by hand and compile, or clustering stays blocked."
  fi
fi
# The version string R8 wants. TM-align prints it in its banner.
if [ -x "$BIN/TMalign" ]; then
  "$BIN/TMalign" 2>&1 | head -3 | sed 's/^/    /'
  "$BIN/TMalign" 2>&1 | head -3 > "$ROOT/shared/tool_versions.txt"
fi

echo
echo "===== bootstrap done in $(( $(date +%s) - START ))s ====="
echo "ROOT=$ROOT"
echo "Add to PATH for later steps: export PATH=\"$BIN:\$PATH\""
echo "Next: sbatch 01_install_bindcraft.sbatch"
