#!/bin/bash
#SBATCH --job-name=bl25_pyrosetta_copy
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch/%u/complexa_week5/logs/%x_%j.out
#
# Give the BindCraft environment PyRosetta by copying it from boltz_design, because
# every network route to it is down.
#
# ---------------------------------------------------------------------- why not download
#
# install_bindcraft.sh:106 wants
#   pip install pyrosetta --find-links https://west.rosettacommons.org/pyrosetta/quarterly/...
# and pyrosetta-installer, our documented fallback, reaches the same host. Measured from
# a cluster node on 2026-10-15 through the same TLS path pip uses:
#
#   west.rosettacommons.org/pyrosetta/release/release/   URLError: timed out
#   graylab.jhu.edu/download/PyRosetta4/archive/release/ CERTIFICATE_VERIFY_FAILED
#
# install/11 exists because this host was already down earlier in the week. Waiting on it
# is not a plan with a date attached.
#
# ------------------------------------------------------------------ why this is sound
#
# boltz_design already holds pyrosetta 2026.39+release.49e05e797c, 3.1 GB, installed by
# pyrosetta-installer 0.1.2 - the same package from the same project by the same tool
# the fallback would have used. The copy is lateral, not a different artefact.
#
# PyRosetta is a compiled extension, so the question is whether the two interpreters have
# the same ABI. Measured, not assumed:
#
#   boltz_design   Python 3.10.22  linux-x86_64  cpython-310  cpython-310-x86_64-linux-gnu
#   BindCraft      Python 3.10.22  linux-x86_64  cpython-310  cpython-310-x86_64-linux-gnu
#
# Same version, same platform tag, same cache tag, same SOABI, same conda root, same
# node architecture. The precondition is re-checked below and this job refuses if it
# ever stops holding, because the failure mode otherwise is a segfault far from here.
#
# This does NOT generalise. af2_binder_design is Python 3.11.17 and a copy into it would
# be broken; that is the whole content of the ABI note.
#
# ------------------------------------------------------------------------ the deviation
#
# PyRosetta did not come from the channel install_bindcraft.sh names. It came from
# pyrosetta-installer, and into this environment by a local copy. Both halves are stated
# here, printed by the job, and belong beside any BindCraft number.

set -uo pipefail
R=/scratch/$USER/complexa_week5
SRC_ENV=$R/miniconda3/envs/boltz_design
DST_ENV=$R/miniconda3/envs/BindCraft
SRC=$SRC_ENV/lib/python3.10/site-packages
DST=$DST_ENV/lib/python3.10/site-packages
HERE=$R/scripts/install

echo "PROGRESS step=1/4 host=$(hostname) started=$(date -Is)"

echo
echo "PROGRESS step=2/4 re-check the ABI precondition"
abi() {
  "$1/bin/python" -c "import sys,sysconfig;print(sys.version.split()[0],sysconfig.get_platform(),sys.implementation.cache_tag,sysconfig.get_config_var('SOABI'))" 2>/dev/null
}
A=$(abi "$SRC_ENV"); B=$(abi "$DST_ENV")
echo "  boltz_design  $A"
echo "  BindCraft     $B"
[ -n "$A" ] && [ -n "$B" ] || { echo "FATAL: could not read one of the interpreters"; exit 10; }
if [ "$A" != "$B" ]; then
  echo "FATAL: the interpreters differ. A PyRosetta copied between them would import and"
  echo "       then crash inside compiled code, far from this job. Refusing."
  exit 11
fi
echo "  ok: identical"

if "$DST_ENV/bin/python" -c "import pyrosetta" 2>/dev/null; then
  echo "  BindCraft already has a working pyrosetta - nothing to do"
  "$DST_ENV/bin/python" "$HERE/25_verify_pyrosetta.py"
  exit $?
fi

echo
echo "PROGRESS step=3/4 copy"
[ -d "$SRC/pyrosetta" ] || { echo "FATAL: no $SRC/pyrosetta to copy from"; exit 12; }
SZ=$(du -sb "$SRC/pyrosetta" | cut -f1)
AVAIL=$(df -B1 --output=avail "$DST" | tail -1)
echo "  source $(numfmt --to=iec $SZ), free $(numfmt --to=iec $AVAIL)"
[ "$AVAIL" -gt $(( SZ * 2 )) ] || { echo "FATAL: not enough room for the copy plus headroom"; exit 13; }

# -a keeps symlinks, permissions and timestamps. The .dist-info goes too, or
# importlib.metadata reports nothing and every version string downstream says "?".
for item in pyrosetta pyrosetta-2026.39+release.49e05e797c.dist-info; do
  if [ -e "$SRC/$item" ]; then
    echo "  copying $item"
    cp -a "$SRC/$item" "$DST/" || { echo "FATAL: copy of $item failed"; exit 14; }
  else
    echo "  WARNING: $SRC/$item is not there; the name may have moved on"
  fi
done
echo "  copied $(du -sh "$DST/pyrosetta" | cut -f1) into $DST"

echo
echo "PROGRESS step=4/4 verify it RUNS, not just imports"
"$DST_ENV/bin/python" "$HERE/25_verify_pyrosetta.py"
PRC=$?
echo
echo "  --- whole-environment check ---"
"$DST_ENV/bin/python" "$HERE/24_verify_bindcraft.py"
ERC=$?

echo
echo "===== pyrosetta rc=$PRC, environment rc=$ERC ====="
if [ "$PRC" -eq 0 ] && [ "$ERC" -eq 0 ]; then
  echo "BindCraft is complete."
  echo
  echo "DEVIATION, to travel with every BindCraft number: PyRosetta is"
  echo "  pyrosetta $("$DST_ENV/bin/python" -c "import importlib.metadata as m;print(m.version('pyrosetta'))" 2>/dev/null)"
  echo "obtained by pyrosetta-installer 0.1.2 into the boltz_design environment and"
  echo "copied laterally into BindCraft, because west.rosettacommons.org - the source"
  echo "install_bindcraft.sh:106 names - was unreachable. Both interpreters are"
  echo "CPython 3.10.22 with SOABI cpython-310-x86_64-linux-gnu."
  echo
  echo "Next: a gpu-partition run. jax.devices() on a CPU node says CpuDevice and tells"
  echo "us nothing about cuDNN, which is the failure install/15 exists for - 16x slow,"
  echo "no error."
else
  echo "Not complete. Read above."
fi
exit $(( PRC | ERC ))
