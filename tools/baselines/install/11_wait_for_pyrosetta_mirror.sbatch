#!/bin/bash
# Wait for west.rosettacommons.org to come back, then finish the evaluator env.
#
#   sbatch 11_wait_for_pyrosetta_mirror.sbatch
#
# Why this exists. On 2026-10-15 at 02:30 EDT, 09_install_af2_evaluator.sbatch failed
# after three pyrosetta_installer attempts and the --find-links fallback:
#
#   ReadTimeoutError("HTTPSConnectionPool(host='west.rosettacommons.org', port=443):
#     Read timed out. (read timeout=15)")
#   ERROR: Could not find a version that satisfies the requirement pyrosetta
#          (from versions: none)
#
# Measured directly afterwards, both index URLs:
#
#   release index    HTTP 000  25.0s
#   quarterly index  HTTP 000  25.0s
#
# HTTP 000 after a full timeout is no response at all - not a 403, not rate limiting,
# not an auth problem. The same host served this package successfully for
# BoltzDesign1's environment about eighteen hours earlier, so it is an outage on their
# side and the only thing that fixes it is their side coming back.
#
# Three things were ruled out before writing this, each by measurement rather than
# reasoning:
#
#   * Reuse the copy already on disk. boltz_design has pyrosetta
#     2026.39+release.49e05e797c, 3.1 GB, and its rosetta.so carries no ABI tag in the
#     filename, which looked promising. It is not usable:
#         ImportError: Python version mismatch: module was compiled for Python 3.10,
#         but the interpreter version is incompatible: 3.11.17
#     Upstream's af2_binder_design.yml pins python=3.11; boltz_design is 3.10.
#   * A cached wheel. There is none, anywhere under the project, pip's cache or /tmp.
#   * The licensed channel. That needs a username and password in ~/.condarc, which is
#     the account owner's to decide and not something a script should carry.
#
# So: poll, and install the moment it answers. Partition `short` is CPU-only and does
# not count against the gpu QOS, so this costs nothing anyone else is waiting for.
#
# If this job times out having never seen the mirror, the remaining option is to build
# the environment at python=3.10 instead of 3.11 and reuse the copy that already
# exists. That is a second deviation from the evaluator's declared environment, on top
# of the pyrosetta source, and section 1 of EVALUATION_PROTOCOL.md is specifically
# about declaring the evaluator - so it is Jiahe's call, not this script's.
#
#SBATCH --job-name=bl11_pyro_wait
#SBATCH --partition=short
#SBATCH --time=10:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp

MIRROR=https://west.rosettacommons.org/pyrosetta/release/release/
POLL=600          # 10 minutes; the outage is theirs, hammering it helps nobody
MAX_HOURS=9

echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} started=$(date -Is)"
[ -d "$CONDA_ROOT/envs/af2_binder_design" ] \
  || { echo "FATAL: af2_binder_design env missing - run 09 first"; exit 10; }

# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/af2_binder_design" || exit 11

if python -c "import pyrosetta" 2>/dev/null; then
  echo "pyrosetta is already importable; nothing to wait for"
  exit 0
fi

echo "waiting for $MIRROR  (poll ${POLL}s, give up after ${MAX_HOURS}h)"
N=0
while [ $(( ($(date +%s) - START) / 3600 )) -lt "$MAX_HOURS" ]; do
  N=$((N + 1))
  CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 30 "$MIRROR" 2>/dev/null)
  ELAPSED=$(( $(date +%s) - START ))
  echo "POLL n=$N http=$CODE t=${ELAPSED}s $(date -Is)"

  # 200 is the index listing; 403 means it answered and refused to list, which still
  # means the host is up and the direct file paths the installer uses may well work.
  if [ "$CODE" = "200" ] || [ "$CODE" = "403" ]; then
    echo "MIRROR UP (http=$CODE) - installing"
    python -c "import pyrosetta_installer; pyrosetta_installer.install_pyrosetta()" 2>&1 | tail -8
    if python -c "import pyrosetta" 2>/dev/null; then
      V=$(python -c "import pyrosetta;print(pyrosetta.__version__)" 2>/dev/null)
      echo
      echo "===== pyrosetta installed: $V  after ${ELAPSED}s of waiting ====="
      echo "The evaluator environment is complete. Next:"
      echo "  sbatch runs/30_score_designs.sbatch TrkA boltzdesign1 both"
      echo
      echo "Deviation still applies and still travels with every number:"
      echo "  pyrosetta via pyrosetta-installer, not conda.graylab.jhu.edu"
      exit 0
    fi
    echo "  mirror answered but the install still failed; continuing to poll"
  fi
  sleep "$POLL"
done

echo
echo "===== gave up after ${MAX_HOURS}h; the mirror never answered ====="
echo "This is not a configuration error and nothing here should be changed over it."
echo "Decision for Jiahe, stated in the header:"
echo "  build af2_binder_design at python=3.10 instead of 3.11 and reuse the"
echo "  pyrosetta already in boltz_design - a second declared deviation - or keep"
echo "  waiting for rosettacommons."
exit 1
