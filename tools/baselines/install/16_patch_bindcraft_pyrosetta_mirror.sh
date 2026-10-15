#!/bin/bash
# Point install_bindcraft.sh's PyRosetta step at the mirror that is up.
#
#   bash 16_patch_bindcraft_pyrosetta_mirror.sh            # apply and verify
#   bash 16_patch_bindcraft_pyrosetta_mirror.sh --revert   # restore the .orig
#
# Login node, no GPU, no allocation: one line in one shell script.
#
# ------------------------------------------------------------------- why
#
# `install_bindcraft.sh` lines 106-107:
#
#   pip install pyrosetta --find-links https://west.rosettacommons.org/pyrosetta/quarterly/release.cxx11thread.serialization
#   python -c "import pyrosetta" >/dev/null 2>&1 || { echo "Error: pyrosetta module not found after installation"; exit 1; }
#
# west.rosettacommons.org has been unreachable since about 02:30 on 2026-10-15 (HTTP
# 000 after a full 25 s on both index paths). So the installer cannot get past line
# 107, and that is the whole reason BindCraft has produced nothing on any target.
#
# The obvious workaround - install PyRosetta into the env beforehand, so line 106 finds
# the requirement already satisfied and returns without touching the dead host - was
# tried and does not survive. `install/12` put pyrosetta 2026.39+release.49e05e797c
# into the BindCraft env and verified it (import, init, pose_from_sequence, rosetta
# submodule). After the installer's own `conda install` of twenty-odd packages, the
# env was back to its bare eleven and pyrosetta was gone. Whatever the mechanism -
# conda reconciling an environment it does not consider pip's to modify - the lesson
# is that anything installed BEFORE that conda step is not guaranteed to be there
# after it.
#
# So the fix has to be inside the installer's own sequence, at the point where it
# installs PyRosetta itself.
#
# ----------------------------------------------------------------- what changes
#
#   --find-links  west.rosettacommons.org/pyrosetta/quarterly/release.cxx11thread.serialization
#   ->            graylab.jhu.edu/download/PyRosetta4/archive/release/PyRosetta4.Release.python310.ubuntu.wheel/
#
# and the line is prefixed with the CA bundle variables, because graylab omits its
# intermediate certificate and pip will not verify without it. The bundle is the one
# `install/12` builds and verifies: certifi's roots plus the intermediate named by the
# leaf's own AIA extension, with the chain checked by a real verified TLS handshake
# before anything is downloaded. Verification stays complete - see 12's header.
#
# The python version in the wheel directory is read from the env rather than hardcoded,
# so this does not quietly fetch cp310 wheels into a cp311 environment.
#
# Everything else in install_bindcraft.sh is untouched, the clone stays pinned at
# 7713aa0d, and a .orig sits beside the patched file.

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
SRC=$ROOT/BindCraft/install_bindcraft.sh
ORIG=$SRC.orig
CONDA_ROOT=$ROOT/miniconda3
BUNDLE=$ROOT/shared/certs/bundle_BindCraft.pem

[ -f "$SRC" ] || { echo "FATAL: $SRC missing"; exit 10; }

if [ "${1:-}" = "--revert" ]; then
  [ -f "$ORIG" ] || { echo "FATAL: no $ORIG"; exit 11; }
  cp "$ORIG" "$SRC" && echo "reverted $SRC"
  exit 0
fi

PYVER=$("$CONDA_ROOT/envs/BindCraft/bin/python" -c 'import sys;print(f"{sys.version_info.major}{sys.version_info.minor}")' 2>/dev/null)
[ -n "$PYVER" ] || { echo "FATAL: cannot read the BindCraft env's python version"; exit 12; }
WHEELDIR="https://graylab.jhu.edu/download/PyRosetta4/archive/release/PyRosetta4.Release.python${PYVER}.ubuntu.wheel/"

echo "=== BindCraft PyRosetta mirror patch ==="
echo "file:      $SRC"
echo "BindCraft: $(git -C "$ROOT/BindCraft" rev-parse --short=8 HEAD 2>/dev/null)"
echo "python:    3.${PYVER:1}  ->  $WHEELDIR"
echo "bundle:    $BUNDLE"
[ -r "$BUNDLE" ] || {
  echo "FATAL: $BUNDLE missing. Run install/12 first - it builds the bundle and"
  echo "       verifies the chain before anything trusts it."
  exit 13; }

[ -f "$ORIG" ] || cp "$SRC" "$ORIG"
echo "backup:    $ORIG"

echo
echo "--- before ---"
grep -n "pyrosetta" "$SRC" | sed 's/^/  /'

python3 - "$SRC" "$WHEELDIR" "$BUNDLE" <<'PY'
import pathlib
import sys

src, wheeldir, bundle = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
lines = src.read_text(encoding="utf-8").splitlines()

WEST = "west.rosettacommons.org/pyrosetta/quarterly/release.cxx11thread.serialization"
hits = [i for i, l in enumerate(lines) if "pip install pyrosetta" in l and WEST in l]
if not hits:
    if any("graylab.jhu.edu" in l for l in lines):
        print("  already patched")
        sys.exit(0)
    sys.exit("FATAL: the west --find-links line is not where it was; inspect the file")
if len(hits) != 1:
    sys.exit(f"FATAL: {len(hits)} matching lines, expected exactly 1")

i = hits[0]
indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
lines[i:i + 1] = [
    f"{indent}# PATCHED 2026-10-15: west.rosettacommons.org is down (HTTP 000). This is the",
    f"{indent}# east mirror, which omits its intermediate certificate - hence the explicit",
    f"{indent}# CA bundle, built and chain-verified by install/12. Not an unverified download:",
    f"{indent}# SSL_CERT_FILE still makes pip check the full chain to a trusted root.",
    f'{indent}SSL_CERT_FILE="{bundle}" REQUESTS_CA_BUNDLE="{bundle}" CURL_CA_BUNDLE="{bundle}" \\',
    f'{indent}  pip install --no-cache-dir --no-deps pyrosetta --find-links "{wheeldir}"',
]
with src.open("w", encoding="utf-8", newline="") as fh:
    fh.write("\n".join(lines) + "\n")
print("  patched")
PY
[ $? -eq 0 ] || { echo "patch failed"; exit 20; }

echo
echo "--- after ---"
grep -n -A1 "PATCHED 2026-10-15" "$SRC" | sed 's/^/  /'
echo
echo "--- diff ---"
diff -u "$ORIG" "$SRC" | sed 's/^/  /'

echo
echo "--- verify: the line is syntactically valid shell ---"
bash -n "$SRC" && echo "  bash -n: ok"

echo
echo "--- verify: the wheel directory answers, with verification on ---"
# Through the same path pip will take, rather than a separate openssl check that would
# not use the proxy. 12's header has the long version of why that matters.
SSL_CERT_FILE="$BUNDLE" "$CONDA_ROOT/envs/af2_binder_design/bin/python" - "$WHEELDIR" "$BUNDLE" <<'PYCHK'
import ssl
import sys
import urllib.request

url, bundle = sys.argv[1], sys.argv[2]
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
    sys.exit("  verified, but no .whl in the listing - wrong URL?")
print(f"  verified TLS handshake ok, {len(wheels)} wheels listed")
print(f"    {wheels[-1]}")
PYCHK
VRC=$?

echo
if [ "$VRC" -eq 0 ]; then
  echo "===== patched; install_bindcraft.sh will now get PyRosetta from the east mirror ====="
  echo "Carry this with any BindCraft number: the generator is upstream 7713aa0d with its"
  echo "PyRosetta --find-links URL repointed from west.rosettacommons.org (down) to"
  echo "graylab.jhu.edu, and nothing else changed. Backup at $ORIG."
else
  echo "===== the east mirror did not verify; NOT proceeding ====="
  echo "Do not fall back to an unverified download. Re-check 12's bundle first."
  exit 30
fi
