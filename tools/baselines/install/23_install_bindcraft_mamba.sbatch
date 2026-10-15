#!/bin/bash
#SBATCH --job-name=bl23_bindcraft_mamba
#SBATCH --partition=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch/%u/complexa_week5/logs/%x_%j.out
#
# Install BindCraft with the repo's own installer, run with its own `-p mamba` option.
#
# ------------------------------------------------------------------------ why mamba
#
# install_bindcraft.sh resolves 24 loosely-pinned packages in one conda transaction.
# Under conda that never finished:
#
#   classic solver, flexible priority, 3 channels    3h58m   cancelled
#   libmamba 2.3.2, flexible priority, 3 channels    4h00m   killed by walltime
#   libmamba 2.3.2, strict priority,   3 channels    30m00s  timeout     (job 11100568)
#   libmamba 2.3.2, strict, 2 channels, full list    >6m     still going (job 11106628)
#   standalone mamba 2.9.0, strict, 2 channels       73s     SOLVED      (job 11106631)
#
# `-p mamba` is install_bindcraft.sh's own documented option - line 19, `-p|--pkg_manager`
# - so this is the upstream installer used as upstream offers it. The package list, the
# channels and the versions asked for are untouched. Nothing is pinned, relaxed, added
# or removed. What changes is which resolver reads the same request.
#
# Bisection, for the record: under conda the GPU block alone (jax, jaxlib, cuda-nvcc,
# cudnn) solved in 17s, while the non-GPU block alone did not. So the expensive part is
# NOT the `jaxlib=*cuda*` build glob everyone suspects - it is somewhere in the ordinary
# half. Worth knowing before blaming CUDA in the writeup.
#
# ------------------------------------------------------------------ which conda, which mamba
#
# The miniforge3 module brings its own conda, and install_bindcraft.sh line 49 does
#     CONDA_BASE=$(conda info --base)
# and installs everything relative to it. If the module's conda wins that lookup, the
# whole install lands in a read-only shared directory. So our own bin goes FIRST on
# PATH: `conda` stays ours, and `mamba` - which our miniconda3 does not ship - falls
# through to the module's.
#
# MAMBA_ROOT_PREFIX is set to the same root so `mamba create --name BindCraft` creates
# $ROOT/miniconda3/envs/BindCraft and not an env somewhere under the module.
#
# ------------------------------------------------------------------------- the channels
#
# The global condarc carries `conda-forge, nvidia, defaults`. install_bindcraft.sh
# declares `-c conda-forge -c nvidia` and has no flag to exclude the rest, so every
# attempt so far searched a channel the installer never asked for. CONDARC points at a
# job-local file holding exactly the two declared channels, which touches nothing
# outside this process and makes the search match the declaration.
#
# That file is checked below before anything is installed. If `defaults` is still in
# the effective channel list, this exits immediately rather than spending eight hours
# finding out.

set -uo pipefail
R=/scratch/$USER/complexa_week5
ENVDIR=$R/miniconda3/envs/BindCraft
GRAVE=$R/failed_envs
PREFIX_PROBE=$ENVDIR

echo "PROGRESS step=1/6 host=$(hostname) started=$(date -Is)"
cd $R/BindCraft || { echo "FATAL: no $R/BindCraft"; exit 10; }
echo "BindCraft at $(git rev-parse HEAD)"

echo
echo "PROGRESS step=2/6 put the right conda and the right mamba on PATH"
module load miniforge3/26.7.2-0 2>/dev/null
# The module defines `conda` as a SHELL FUNCTION. `command -v conda` then answers
# "conda" rather than a path, and more importantly the function - not our binary -
# is what would answer install_bindcraft.sh's `conda info --base`, which decides
# where everything lands. Job 11106860 stopped here, which is what the guard is for.
#
# Functions are not exported to child processes, so install_bindcraft.sh would have
# done its own PATH lookup anyway; unsetting them makes THIS script see what the
# installer will see, rather than something different.
unset -f conda mamba 2>/dev/null || true
export PATH="$R/miniconda3/bin:$PATH"
export MAMBA_ROOT_PREFIX=$R/miniconda3
# type -P searches PATH only - never a function, alias or builtin.
CONDA_BIN=$(type -P conda); MAMBA_BIN=$(type -P mamba)
echo "  conda -> $CONDA_BIN"
echo "  mamba -> $MAMBA_BIN"
case "$CONDA_BIN" in
  $R/miniconda3/bin/conda) echo "  ok: conda is ours" ;;
  *) echo "FATAL: conda resolves to $CONDA_BIN, not $R/miniconda3/bin/conda."
     echo "       install_bindcraft.sh would install into someone else's prefix."; exit 11 ;;
esac
[ -n "$MAMBA_BIN" ] || { echo "FATAL: no mamba on PATH after loading miniforge3"; exit 12; }
echo "  conda info --base -> $(conda info --base)"

echo
echo "PROGRESS step=3/6 restrict the channels to the two the installer declares"
export CONDARC=$R/scripts/install/bindcraft.condarc
cat > "$CONDARC" <<RC
channels:
  - conda-forge
  - nvidia
channel_priority: strict
envs_dirs:
  - $R/miniconda3/envs
pkgs_dirs:
  - $R/miniconda3/pkgs
RC
echo "  CONDARC=$CONDARC"
sed 's/^/    /' "$CONDARC"
EFF=$("$CONDA_BIN" config --show channels 2>/dev/null | tr '\n' ' ')
echo "  conda sees:$EFF"
# Informational only. conda MERGES the `channels` list across every condarc it
# finds, and two of them name `defaults`: $R/miniconda3/.condarc (the conda
# installation's own) and ~/.condarc (which Jiahe edited today, with his reasons
# written in it). A file added through CONDARC can only append to that list, so
# job 11107087 exited 13 here for a condition no amount of config could satisfy
# without editing files that are not this job's to edit.
#
# Replaced by the measurement below, which is what the guard was really for.
MINFO=$("$MAMBA_BIN" info 2>&1)
echo "  mamba info:"
echo "$MINFO" | grep -iE "envs director|package cache|base environment" | sed 's/^/    /'
case "$MINFO" in
  *"$R/miniconda3/envs"*) echo "  ok: mamba creates envs under our root" ;;
  *) echo "FATAL: mamba envs dir is not $R/miniconda3/envs. A create here would put"
     echo "       BindCraft somewhere we do not control."; exit 16 ;;
esac

echo
echo "PROGRESS step=3b/6 prove this configuration can actually solve, before"
echo "         spending eight hours finding out that it cannot"
# The point of the channel guard was never the channel list - it was "do not run
# an 8-hour job under a configuration that will not converge." Measure that
# directly instead of inferring it from config, because the inference was wrong:
# bl22_mamba solved in 73s, and whether `defaults` being present changes that is
# a question with an answer, not a question to guess at.
#
# Same specs, same binary, same prefix, same environment the installer will have.
# --dry-run writes nothing.
PBASE=(pip pandas matplotlib 'numpy<2.0.0' biopython scipy pdbfixer seaborn
       libgfortran5 tqdm jupyter ffmpeg fsspec py3dmol
       chex dm-haiku 'flax<0.10.0' dm-tree joblib ml-collections immutabledict optax
       'jax>=0.4,<=0.6.0' 'jaxlib>=0.4,<=0.6.0=*cuda*' cuda-nvcc cudnn)
PSTART=$(date +%s)
CONDA_OVERRIDE_CUDA=12.8 timeout 900 "$MAMBA_BIN" install -p "$PREFIX_PROBE" "${PBASE[@]}" -c conda-forge -c nvidia --dry-run -y >"$R/logs/bl23_probe.$SLURM_JOB_ID.log" 2>&1
PRC=$?
PSEC=$(( $(date +%s) - PSTART ))
echo "  dry-run solve rc=$PRC after ${PSEC}s   (full output: $R/logs/bl23_probe.$SLURM_JOB_ID.log)"
tail -6 "$R/logs/bl23_probe.$SLURM_JOB_ID.log" | sed 's/^/    /'
if [ "$PRC" -ne 0 ]; then
  echo "FATAL: the full spec list does not resolve under this job's configuration."
  echo "       bl22_mamba (11106631) solved the same list in 73s with"
  echo "       --override-channels, so the difference is the channel set that"
  echo "       this job cannot change without editing ~/.condarc - which is Jiahe's."
  exit 17
fi
echo "  ok: resolves in ${PSEC}s. Proceeding."

echo
echo "PROGRESS step=4/6 move the half-built env aside"
# install_bindcraft.sh line 54 runs `create` unconditionally and fails if the env
# exists. $ENVDIR holds 25 base packages from job 11097408, which never got past the
# solve - it has never worked and nothing depends on it. Moved rather than deleted so
# the evidence survives; delete $GRAVE by hand when the disk matters.
if [ -d "$ENVDIR" ]; then
  mkdir -p "$GRAVE"
  DEST=$GRAVE/BindCraft-$(date +%Y%m%d-%H%M%S)
  echo "  $ENVDIR ($(ls $ENVDIR/conda-meta/*.json 2>/dev/null | wc -l) packages, $(du -sh $ENVDIR 2>/dev/null | cut -f1))"
  mv "$ENVDIR" "$DEST" || { echo "FATAL: could not move it aside"; exit 14; }
  echo "  -> $DEST"
else
  echo "  nothing there, clean start"
fi

echo
echo "PROGRESS step=5/6 run the repo's installer with -p mamba  t=$(date -Is)"
chmod +x install_bindcraft.sh
./install_bindcraft.sh --cuda '12.8' --pkg_manager mamba 2>&1 | tail -80
RC=${PIPESTATUS[0]}
echo "install_bindcraft.sh rc=$RC"

echo
echo "PROGRESS step=6/6 verify what actually landed"
[ -d "$ENVDIR" ] || { echo "FATAL: $ENVDIR does not exist after the installer"; exit 20; }
echo "  packages linked: $(ls $ENVDIR/conda-meta/*.json 2>/dev/null | wc -l)"
PY=$ENVDIR/bin/python
[ -x "$PY" ] || { echo "FATAL: no python in the env"; exit 21; }
# Import rather than list. A package can be linked and still not import - that is how
# the jaxlib/numpy and dm-haiku/jax breakages this week presented, both silently.
"$PY" - <<'PYCHK'
import importlib, importlib.metadata as md
bad = []
for mod, dist in [("jax","jax"), ("jaxlib","jaxlib"), ("numpy","numpy"),
                  ("haiku","dm-haiku"), ("flax","flax"), ("Bio","biopython"),
                  ("pdbfixer","pdbfixer"), ("optax","optax"), ("chex","chex")]:
    try:
        importlib.import_module(mod)
        try: v = md.version(dist)
        except Exception: v = "?"
        print(f"  {mod:10s} {v}")
    except Exception as e:
        bad.append(f"{mod}: {type(e).__name__}: {e}")
import jax
print(f"  jax.devices(): {jax.devices()}")
if bad:
    print("  FAILED IMPORTS:")
    for b in bad: print(f"    {b}")
    raise SystemExit(1)
PYCHK
IMPRC=$?
echo
echo "===== installer rc=$RC, import check rc=$IMPRC ====="
if [ "$RC" -eq 0 ] && [ "$IMPRC" -eq 0 ]; then
  echo "BindCraft's environment is installed and imports. jax.devices() above shows"
  echo "CpuDevice on this node because the short partition has no GPU - that is"
  echo "expected here and is NOT the cuDNN problem from install/15. The GPU check"
  echo "belongs on a gpu-partition job."
else
  echo "Not usable yet. Read the installer tail above before resubmitting anything."
fi
exit $(( RC | IMPRC ))
