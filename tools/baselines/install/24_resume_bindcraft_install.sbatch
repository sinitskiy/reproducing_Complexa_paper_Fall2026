#!/bin/bash
#SBATCH --job-name=bl24_bindcraft_resume
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch/%u/complexa_week5/logs/%x_%j.out
#
# Finish the BindCraft install that job 11107205 got 99% of the way through.
#
# ------------------------------------------------------------------- where it stopped
#
# The solve that four conda attempts could not finish took mamba 24 seconds, the
# transaction linked 436 packages, and every import the environment needs works:
#
#   jax 0.6.0   jaxlib 0.6.0   numpy 1.26.4   dm-haiku 0.0.17   flax 0.9.0
#   biopython 1.88   pdbfixer 1.12.0   optax 0.2.8   chex 0.1.90
#
# It then failed at install_bindcraft.sh:102, and the reason is worth writing down
# because the script hides it:
#
#   101:  pip3 install git+https://github.com/sokrypton/ColabDesign.git --no-deps
#   102:  python -c "import colabdesign" >/dev/null 2>&1 || { echo "...not found"; exit 1; }
#
# Line 101 reported success, line 102 said the module was missing, and both were true.
# Measured by step 3 of this job rather than reasoned about, because the first reasoned
# answer was wrong:
#
#   PATH after `source activate BindCraft`:
#     $ROOT/miniconda3/bin                     <- BASE, first
#     $ROOT/miniconda3/envs/BindCraft/bin      <- the env, second
#
# Activation APPENDS the env rather than prepending it here, so python, python3, pip and
# pip3 ALL resolved to base. The chain is then:
#
#   101  base pip3 installs colabdesign into base's python3.14 site-packages
#   102  base python3.14 imports colabdesign -> colabdesign imports jax -> base has no
#        jax (verified: ModuleNotFoundError, and no jaxlib, haiku or optax either)
#        -> ModuleNotFoundError, which `>/dev/null 2>&1` turns into "module not found"
#
# So nothing was ever installed into the wrong interpreter relative to its own checker -
# both were base. The missing piece was jax, in an environment that was never meant to
# have it. The env's own bin/pip3 is fine; its shebang names the env's python3.10 and
# `pip3 -V` reports the env's site-packages. It simply never got a chance to run.
#
# An earlier reading of this said pip3 went to base while python went to the env. That
# fits the artefact but not the measurement, and the measurement is above.
#
# --------------------------------------------------------------------- what it replays
#
# Lines 99-107 and 125-128 of install_bindcraft.sh, piped to bash rather than retyped,
# so the commands cannot drift from upstream. Two deliberate differences, both of them
# decisions this project already made and wrote down:
#
#   AF2 weights (lines 109-123). Upstream wgets alphafold_params_2022-12-06.tar, 5.3 GB,
#   into its own repo directory. Subtask 1.0 says one shared copy for all three tools,
#   and §2.2 excludes weight downloads from any arm's budget. $ROOT/shared/af2_params
#   already holds the 15 extracted .npz files, so params/ is symlinked onto them. The
#   file upstream's check looks for, params_model_5_ptm.npz, is verified afterwards.
#
#   `mamba clean -a -y` (line 138). Skipped. The package cache at $ROOT/miniconda3/pkgs
#   is shared with boltz_design and af2_binder_design; wiping it to reclaim space would
#   force every later environment to re-download. Space is not short on /scratch.
#
# `mamba create` and the 24-spec `mamba install` are NOT replayed. They already ran, and
# the 436 linked packages are the artefact.

set -uo pipefail
R=/scratch/$USER/complexa_week5
E=$R/miniconda3/envs/BindCraft
SRC=$R/BindCraft/install_bindcraft.sh
SHARED=$R/shared/af2_params
HERE=$R/scripts/install

echo "PROGRESS step=1/6 host=$(hostname) started=$(date -Is)"
[ -d "$E" ] || { echo "FATAL: $E does not exist - nothing to resume"; exit 10; }
[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 11; }
echo "  env:      $E  ($(ls $E/conda-meta/*.json 2>/dev/null | wc -l) packages)"
echo "  upstream: $SRC  (BindCraft $(git -C $R/BindCraft rev-parse --short=8 HEAD))"

echo
echo "PROGRESS step=2/6 remove the stray colabdesign from the base environment"
# Installed there by job 11107205's line 101. Base is this project's conda root, shared
# by every environment on it, so a package nothing asked for does not belong in it.
STRAY=$R/miniconda3/lib/python3.14/site-packages/colabdesign
if [ -d "$STRAY" ]; then
  echo "  found $STRAY ($(du -sh "$STRAY" 2>/dev/null | cut -f1))"
  "$R/miniconda3/bin/pip" uninstall -y colabdesign 2>&1 | tail -3 | sed 's/^/    /'
  if [ -d "$STRAY" ]; then echo "  still there, removing the directory"; rm -rf "$STRAY"; fi
  echo "  base still has colabdesign: $("$R/miniconda3/bin/python" -c "import importlib.util;print(importlib.util.find_spec('colabdesign') is not None)" 2>/dev/null)"
else
  echo "  not present, nothing to remove"
fi

echo
echo "PROGRESS step=3/6 activate, then RECORD which pip and which python win"
module load miniforge3/26.7.2-0 2>/dev/null
unset -f conda mamba 2>/dev/null || true
export PATH="$R/miniconda3/bin:$PATH"
export MAMBA_ROOT_PREFIX=$R/miniconda3
export CONDARC=$R/scripts/install/bindcraft.condarc
# set +u around the activation. The env ships
#   envs/BindCraft/etc/conda/activate.d/~cuda-nvcc_activate.sh
# which reads $NVCC_PREPEND_FLAGS before setting it. Under `set -u` that is a
# fatal "unbound variable" and job 11107654 died there, inside a file neither we
# nor BindCraft wrote. Conda activation scripts are not written to be -u clean;
# -u comes straight back afterwards so the rest of this job keeps the check.
set +u
source "$R/miniconda3/bin/activate" "$E"
ACTRC=$?
set -u
[ "$ACTRC" -eq 0 ] || { echo "FATAL: could not activate $E (rc=$ACTRC)"; exit 12; }
echo "  CONDA_DEFAULT_ENV=${CONDA_DEFAULT_ENV:-unset}  CONDA_PREFIX=${CONDA_PREFIX:-unset}"
echo "  --- resolution order as the upstream script sees it ---"
for c in python python3 pip pip3; do
  echo "    $c -> $(type -P $c 2>/dev/null || echo none)"
done
echo "  PATH head: $(echo "$PATH" | tr ':' '\n' | head -3 | tr '\n' ' ')"
# Whatever that showed, pin the environment's own bin ahead of everything so line 101
# cannot repeat the mistake. This is the env's own pip, not a substitute.
export PATH="$E/bin:$PATH"
hash -r
echo "  after pinning: pip3 -> $(type -P pip3)   python -> $(type -P python)"
PIPPY=$("$E/bin/pip3" -V 2>&1)
case "$PIPPY" in
  *"$E"*) echo "  ok: pip3 writes into $E" ;;
  *) echo "FATAL: pip3 reports $PIPPY"; exit 13 ;;
esac

# certifi where it exists, for the reason install/12 documents: the system CA bundle
# differs between login and compute nodes on this cluster (146 certs against 143).
CERT=$("$E/bin/python" -c "import certifi;print(certifi.where())" 2>/dev/null)
if [ -n "$CERT" ] && [ -f "$CERT" ]; then
  export SSL_CERT_FILE=$CERT REQUESTS_CA_BUNDLE=$CERT PIP_CERT=$CERT
  echo "  TLS: certifi at $CERT"
fi

echo
echo "PROGRESS step=4/6 replay install_bindcraft.sh lines 99-107 verbatim"
install_dir=$R/BindCraft
pkg_manager=mamba
export install_dir pkg_manager
cd "$install_dir" || exit 14
sed -n '99,107p' "$SRC" | sed 's/^/    > /'
echo "  --- running ---"
sed -n '99,107p' "$SRC" | bash
TAILRC=$?
echo "  lines 99-107 rc=$TAILRC"

if [ "$TAILRC" -ne 0 ]; then
  if ! "$E/bin/python" -c "import colabdesign" 2>/dev/null; then
    echo "FATAL: colabdesign still will not import. That is not the mirror; read above."
    exit 20
  fi
  # Upstream's PyRosetta line pulls from west.rosettacommons.org, which was unreachable
  # earlier this week - install/11 exists only because of that outage. If that is what
  # failed, fall back to pyrosetta-installer: the same package from the same project,
  # already this project's documented deviation for the AF2 evaluator.
  echo "  colabdesign is in. The failure is PyRosetta; trying pyrosetta-installer."
  echo "  DEVIATION: PyRosetta from pyrosetta-installer, not from"
  echo "             west.rosettacommons.org as install_bindcraft.sh:106 specifies."
  echo "             Same as the AF2 evaluator; it travels with every number."
  "$E/bin/pip" install pyrosetta-installer 2>&1 | tail -3 | sed 's/^/    /'
  "$E/bin/python" -c "import pyrosetta_installer; pyrosetta_installer.install_pyrosetta()" 2>&1 | tail -5 | sed 's/^/    /'
fi

echo
echo "PROGRESS step=5/6 AF2 weights by symlink, then the chmod step"
params_dir=$install_dir/params
mkdir -p "$params_dir" || exit 15
N=0
for f in "$SHARED"/*.npz "$SHARED"/LICENSE; do
  [ -e "$f" ] || continue
  ln -sf "$f" "$params_dir/$(basename "$f")" && N=$((N+1))
done
echo "  linked $N files from $SHARED"
# the exact check upstream line 122 makes
[ -f "$params_dir/params_model_5_ptm.npz" ] \
  || { echo "FATAL: params_model_5_ptm.npz not reachable under $params_dir"; exit 16; }
echo "  params_model_5_ptm.npz: $(stat -L -c %s "$params_dir/params_model_5_ptm.npz") bytes"
sed -n '125,128p' "$SRC" | bash
echo "  chmod rc=$?"

echo
echo "PROGRESS step=6/6 verify"
"$E/bin/python" "$HERE/24_verify_bindcraft.py"
VRC=$?
for f in functions/dssp functions/DAlphaBall.gcc; do
  if [ -x "$install_dir/$f" ]; then echo "  $f executable"; else echo "  $f NOT executable"; VRC=1; fi
done

echo
echo "===== resume rc=$VRC ====="
if [ "$VRC" -eq 0 ]; then
  echo "BindCraft is installed. Next is a gpu-partition check, because jax.devices() on"
  echo "a CPU node says CpuDevice and that tells us nothing about cuDNN - the failure"
  echo "install/15 exists for, which runs 16x slow and never errors."
else
  echo "Not usable yet. Read above; nothing here has been cleaned up."
fi
exit "$VRC"
