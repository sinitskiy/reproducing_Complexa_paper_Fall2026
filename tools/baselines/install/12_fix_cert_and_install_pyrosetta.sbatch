#!/bin/bash
# Install PyRosetta from the EAST mirror, after supplying the intermediate certificate
# that mirror fails to send.
#
#   sbatch 12_fix_cert_and_install_pyrosetta.sbatch af2_binder_design
#   sbatch 12_fix_cert_and_install_pyrosetta.sbatch BindCraft
#
# ---------------------------------------------------------------- what was wrong
#
# On 2026-10-15 at about 02:30 EDT, west.rosettacommons.org stopped answering.
# Measured, not inferred - both of its index URLs, 25 s each:
#
#   release index    HTTP 000  25.0s
#   quarterly index  HTTP 000  25.0s
#
# It resolves to files.ipd.uw.edu and the connection simply times out. Every route
# 09_install_af2_evaluator.sbatch and BindCraft's own install_bindcraft.sh take points
# at that host, so both were dead in the water.
#
# ------------------------------------------------------------- the second mirror
#
# pyrosetta_installer carries two mirrors and uses the first by default:
#
#   _PYROSETTA_WEST_MIRROR_ = 'https://west.rosettacommons.org/pyrosetta/release/release'
#   _PYROSETTA_EAST_MIRROR_ = 'https://graylab.jhu.edu/download/PyRosetta4/archive/release'
#   _PYROSETTA_RELEASES_URLS_ = [WEST, EAST]       # install_pyrosetta(mirror=0) default
#
# So mirror=1 is the east one, and it is UP: curl -k returns HTTP 200 in 0.9 s.
#
# ------------------------------------------------- why it failed anyway, and the fix
#
# Without -k it fails instantly, in 0.07 s:
#
#   SSL certificate problem: unable to get local issuer certificate
#
# That is not an outage and not an expired certificate. graylab.jhu.edu's leaf is
# valid (CN=graylab.jhu.edu, issued by InCommon RSA OV SSL CA 3, 2026-05-18 to
# 2026-12-02) but the server sends ONE certificate and omits the intermediate, so
# nothing can build a chain to a trusted root. A browser papers over this by caching
# intermediates it has seen before; curl, urllib and pip do not.
#
# The certificate's own Authority Information Access extension says where the missing
# piece lives:
#
#   CA Issuers - URI:http://crt.sectigo.com/InCommonRSAOVSSLCA3.crt
#
# So this job fetches that intermediate, appends it to certifi's root bundle, and
# PROVES the chain validates before using it:
#
#   openssl verify -CAfile bundle.pem leaf.pem   ->   leaf.pem: OK
#
# The intermediate is signed by Sectigo Public Server Authentication Root R46, which
# is already one of certifi's 121 roots. Nothing new is trusted: verification stays
# complete and still terminates at a root the system already trusted. This supplies a
# missing link, it does not bypass a check.
#
# `curl -k`, `--trusted-host` and `ssl._create_unverified_context` would all also have
# "worked", by turning verification off on a 1.5 GB download of code that then gets
# executed. That is not a trade worth making when the correct fix is two commands.
#
#SBATCH --job-name=bl12_pyrosetta
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ENV=${1:?usage: sbatch 12_fix_cert_and_install_pyrosetta.sbatch <conda env name>}
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
CERTDIR=$ROOT/shared/certs
export PATH="$CONDA_ROOT/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp
mkdir -p "$CERTDIR" "$PIP_CACHE_DIR" "$TMPDIR"

PY=$CONDA_ROOT/envs/$ENV/bin/python
[ -x "$PY" ] || { echo "FATAL: no python in env '$ENV'"; exit 10; }
PYVER=$("$PY" -c 'import sys;print(f"{sys.version_info.major}{sys.version_info.minor}")')
echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} env=$ENV python=3.${PYVER:1} started=$(date -Is)"

if "$PY" -c "import pyrosetta" 2>/dev/null; then
  echo "pyrosetta already importable in $ENV: $("$PY" -c 'import importlib.metadata as m;print(m.version("pyrosetta"))' 2>/dev/null)"
  exit 0
fi

# ------------------------------------------------------------ 1. build the bundle
echo "PROGRESS step=1/4 fetch the intermediate named by the leaf's AIA extension"
AIA=http://crt.sectigo.com/InCommonRSAOVSSLCA3.crt
curl -sS --max-time 60 -o "$CERTDIR/intermediate.der" "$AIA" \
  || { echo "FATAL: could not fetch $AIA"; exit 20; }
openssl x509 -inform DER -in "$CERTDIR/intermediate.der" -out "$CERTDIR/intermediate.pem" 2>/dev/null \
  || cp "$CERTDIR/intermediate.der" "$CERTDIR/intermediate.pem"
openssl x509 -in "$CERTDIR/intermediate.pem" -noout -subject -issuer | sed 's/^/  /'

# Root bundle, in preference order. certifi FIRST, from any env in the project that
# has it, then the system store.
#
# A CA bundle is a PEM file - data, not code - so borrowing certifi from the python
# 3.11 env for a python 3.10 env is sound in a way that borrowing a compiled package
# is not.
#
# Preferring it is not cosmetic. The BindCraft env has no certifi (11 packages when
# this was written), so the first version fell back to /etc/ssl/certs/ca-bundle.crt
# and failed with
#
#   CERTIFICATE_VERIFY_FAILED: unable to get issuer certificate
#
# - note ISSUER, not LOCAL ISSUER, meaning the intermediate was present but its own
# root was not. The system store is not the same on every node: that bundle holds
# 146 certificates on the login node and 143 on compute node c0614, and the Sectigo
# Public Server Authentication Root R46 that signs this intermediate is in the
# former and not the latter. certifi is one file, the same everywhere, and does
# contain it. Checked rather than assumed:
#   openssl storeutl -noout -text -certs <bundle> | grep -c 'Sectigo ... Root R46'
CERTIFI=$("$PY" -c "import certifi;print(certifi.where())" 2>/dev/null)
if [ -z "$CERTIFI" ] || [ ! -f "$CERTIFI" ]; then
  CERTIFI=$(ls "$CONDA_ROOT"/envs/*/lib/python*/site-packages/certifi/cacert.pem 2>/dev/null | head -1)
  [ -n "$CERTIFI" ] && echo "  (target env has no certifi; borrowing $CERTIFI)"
fi
if [ -z "$CERTIFI" ] || [ ! -f "$CERTIFI" ]; then
  for c in /etc/ssl/certs/ca-bundle.crt /etc/ssl/certs/ca-certificates.crt \
           /etc/pki/tls/certs/ca-bundle.crt "$CONDA_ROOT/ssl/cacert.pem"; do
    if [ -f "$c" ]; then
      CERTIFI=$c
      echo "  (no certifi anywhere; using the system store $c, which differs"
      echo "   between nodes - if verification fails, that is the first suspect)"
      break
    fi
  done
fi
[ -n "$CERTIFI" ] && [ -f "$CERTIFI" ] \
  || { echo "FATAL: found no CA root bundle for env $ENV"; exit 21; }
echo "  roots: $CERTIFI ($(grep -c "BEGIN CERTIFICATE" "$CERTIFI") certificates)"
BUNDLE=$CERTDIR/bundle_${ENV}.pem
cat "$CERTIFI" "$CERTDIR/intermediate.pem" > "$BUNDLE"
echo "  bundle: $BUNDLE ($(grep -c 'BEGIN CERTIFICATE' "$BUNDLE") certificates)"

# -------------------------------------------------------- 2. prove the chain holds
#
# The check is a real TLS handshake with verification ON, through whatever path the
# download will actually take. That is not a weaker test than `openssl verify` - it is
# the same test, run against the thing that matters.
#
# The first version of this job used `openssl s_client -connect graylab.jhu.edu:443`
# to pull the leaf and verify it offline. It failed on compute node c0219 with
#
#   Could not find certificate file from .../leaf.pem
#
# because leaf.pem came back 0 bytes: this cluster reaches the outside through an HTTP
# proxy at 10.99.0.130:3128, curl and urllib honour http_proxy/https_proxy, and
# `openssl s_client` does not. Step 1's curl worked on the same node in the same job,
# which is what made the cause obvious. Verifying through urllib removes the
# discrepancy entirely, since urllib is what pyrosetta_installer uses.
export SSL_CERT_FILE=$BUNDLE
export REQUESTS_CA_BUNDLE=$BUNDLE
export CURL_CA_BUNDLE=$BUNDLE

echo "PROGRESS step=2/4 verify the chain BEFORE trusting it"
echo "  https_proxy=${https_proxy:-<unset>}  HTTPS_PROXY=${HTTPS_PROXY:-<unset>}"
"$PY" - "$BUNDLE" "$PYVER" <<'PYCHK'
import ssl
import sys
import urllib.request

bundle, pyver = sys.argv[1], sys.argv[2]
url = ("https://graylab.jhu.edu/download/PyRosetta4/archive/release/"
       f"PyRosetta4.Release.python{pyver}.ubuntu.wheel/")

# Verification fully on, hostname checking fully on, roots = our completed bundle.
# If the chain were broken this raises CERTIFICATE_VERIFY_FAILED and the job stops.
ctx = ssl.create_default_context(cafile=bundle)
ctx.check_hostname = True
ctx.verify_mode = ssl.CERT_REQUIRED

try:
    with urllib.request.urlopen(url, timeout=60, context=ctx) as r:
        body = r.read(20000).decode("utf-8", "replace")
except Exception as exc:                                   # noqa: BLE001
    sys.exit(f"  VERIFIED CONNECTION FAILED: {type(exc).__name__}: {exc}")

import re
wheels = sorted(set(re.findall(r"pyrosetta[^\"'<>]*\.whl", body)))
if not wheels:
    sys.exit("  connection verified, but the listing contains no .whl - wrong URL?")
print(f"  verified TLS handshake ok, {len(wheels)} wheels listed")
for w in wheels[-2:]:
    print(f"    {w}")
PYCHK
[ $? -eq 0 ] || {
  echo "FATAL: could not establish a VERIFIED connection to the east mirror."
  echo "       NOT falling back to an unverified download."
  echo "       If the certificate was rotated, re-read its AIA extension and update"
  echo "       the \$AIA url at the top of this script:"
  echo "         openssl s_client -connect graylab.jhu.edu:443 -servername graylab.jhu.edu \\"
  echo "           </dev/null 2>/dev/null | openssl x509 -noout -text \\"
  echo "           | grep -A3 'Authority Information'"
  echo "       (run that on the LOGIN node - s_client does not use the proxy)"
  exit 22
}

# ------------------------------------------------------------------ 3. install
echo "PROGRESS step=3/4 install from the east mirror  t=$(( $(date +%s) - START ))s"
WHEELDIR="https://graylab.jhu.edu/download/PyRosetta4/archive/release/PyRosetta4.Release.python${PYVER}.ubuntu.wheel/"
echo "  $WHEELDIR"

# mirror=1 is the east mirror; see the header. Tried first because it is the installer's
# own code path and handles the directory listing and version pick itself.
"$PY" -c "import pyrosetta_installer; pyrosetta_installer.install_pyrosetta(mirror=1)" 2>&1 | tail -6

if ! "$PY" -c "import pyrosetta" 2>/dev/null; then
  echo "  installer route did not take; trying pip against the same directory"
  # --no-deps. Without it pip pulls pyrosetta's numpy dependency, and on
  # 2026-10-15 that meant numpy 2.2.6 landing in the BindCraft env moments before
  # install_bindcraft.sh asked conda for numpy<2.0.0 - two package managers
  # fighting over one package, with conda's solve the one that loses track.
  # pyrosetta works against either numpy line; the env's own requirement wins.
  "$PY" -m pip install --no-cache-dir --no-deps pyrosetta \
    --find-links "$WHEELDIR" 2>&1 | tail -8
  # numpy has to exist for the import check below, but it is the env's business
  # which one, so it is only installed if absent and never replaced.
  "$PY" -c "import numpy" 2>/dev/null \
    || { echo "  env has no numpy; installing the newest below 2.0 for the check"
         "$PY" -m pip install --no-cache-dir "numpy<2" 2>&1 | tail -3; }
fi

# ------------------------------------------------------------------- 4. verify
echo "PROGRESS step=4/4 verify  t=$(( $(date +%s) - START ))s"
"$PY" - <<'PYVERIFY'
import importlib.metadata as meta
import sys

# pyrosetta exposes NO __version__ attribute. The first run of this job installed
# 1.7 GB correctly, printed "Successfully installed pyrosetta-2026.39+release.49e05e797c",
# and then reported FATAL because this block asked for pyrosetta.__version__ and got
# AttributeError. The version lives in the distribution metadata, so read it there.
try:
    print(f"  version (from distribution metadata): {meta.version('pyrosetta')}")
except Exception as exc:                                   # noqa: BLE001
    sys.exit(f"  no installed distribution named pyrosetta: {exc}")

try:
    import pyrosetta
except Exception as exc:                                   # noqa: BLE001
    sys.exit(f"  FAILED to import: {type(exc).__name__}: {exc}")

# Importing is not enough - pyrosetta ships a multi-GB database alongside the
# extension module, and a truncated download imports fine and then dies on init().
pyrosetta.init("-mute all")
p = pyrosetta.pose_from_sequence("AAAA")
if p.size() != 4:
    sys.exit(f"  pose_from_sequence returned {p.size()} residues, expected 4")
from pyrosetta.rosetta.core.pose import Pose                # noqa: F401,E402
print(f"  import, init, pose_from_sequence and rosetta submodule all ok")
PYVERIFY
RC=$?
[ "$RC" -eq 0 ] || { echo "FATAL: pyrosetta not usable in $ENV"; exit 30; }

echo
echo "===== pyrosetta installed into $ENV in $(( $(date +%s) - START ))s ====="
echo "Source: EAST mirror (graylab.jhu.edu), not west, which was down."
echo "Certificate: the chain was completed with the intermediate the server omits"
echo "  and verified against certifi's roots before any download. Bundle: $BUNDLE"
echo
echo "The deviation on record is unchanged in substance: pyrosetta comes from"
echo "rosettacommons' own public distribution rather than the licensed"
echo "conda.graylab.jhu.edu channel. Only the mirror changed."
