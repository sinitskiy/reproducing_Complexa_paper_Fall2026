#!/bin/bash
#SBATCH --job-name=cpu18_foldseek
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
# Install foldseek. The repo's .env sets FOLDSEEK_EXEC=$VENV/bin/foldseek but build_uv_env.sh never
# installs it, so the clustering step of my analysis failed with FileNotFoundError.
# Downloaded archive goes in its OWN empty directory and is invoked by absolute path.
set -uo pipefail
TOOLS=/scratch/$USER/tools
DL=$TOOLS/foldseek_download
mkdir -p "$DL" || { echo "FATAL mkdir"; exit 10; }
cd "$DL" || exit 11

echo "PROGRESS 1/4 pick a build matching this CPU"
grep -o -m1 -E 'avx2|sse4_1' /proc/cpuinfo | head -1
ARCH=avx2
grep -q avx2 /proc/cpuinfo || ARCH=sse2
echo "chosen build: foldseek-linux-${ARCH}"

echo "PROGRESS 2/4 download (compute node has outbound internet)"
URL="https://github.com/steineggerlab/foldseek/releases/download/9-427df8a/foldseek-linux-${ARCH}.tar.gz"
echo "URL=$URL  # source: foldseek official GitHub releases, tag 9-427df8a"
curl -fsSL --retry 3 -o foldseek.tar.gz "$URL"
DL_RC=$?; echo "curl rc=$DL_RC"
[ "$DL_RC" -ne 0 ] && { echo "FATAL download failed"; exit "$DL_RC"; }
ls -l foldseek.tar.gz; sha256sum foldseek.tar.gz

echo "PROGRESS 3/4 extract"
tar xzf foldseek.tar.gz
echo "tar rc=$?"
BIN="$DL/foldseek/bin/foldseek"
ls -l "$BIN" || { echo "FATAL binary not where expected"; find "$DL" -name foldseek -type f | head; exit 12; }

echo "PROGRESS 4/4 verify it runs, then expose it where .env already points"
"$BIN" version
V_RC=$?; echo "foldseek version rc=$V_RC"
[ "$V_RC" -ne 0 ] && { echo "FATAL foldseek will not execute"; exit "$V_RC"; }

R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
mkdir -p "$TOOLS/bin"
ln -sf "$BIN" "$TOOLS/bin/foldseek"
# .env already sets FOLDSEEK_EXEC to the venv bin; satisfy that path too so no config edit is needed
ln -sf "$BIN" "$R/.venv/bin/foldseek"
echo "--- resolved ---"
ls -l "$TOOLS/bin/foldseek" "$R/.venv/bin/foldseek"
"$R/.venv/bin/foldseek" version
echo "via FOLDSEEK_EXEC path rc=$?"
echo "DONE $(date -u +%FT%TZ)"
