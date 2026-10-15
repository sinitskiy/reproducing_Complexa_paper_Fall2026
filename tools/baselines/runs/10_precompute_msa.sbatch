#!/bin/bash
# Precompute and cache the MSA for one target, on a CPU node, before any GPU work.
#
# Why this exists. BoltzDesign1 is configured with use_msa=true for every target
# (AGENTS.md requires it for protein targets). At run time the vendored boltz
# package POSTs to https://api.colabfold.com to build the alignment:
#
#   boltz/src/boltz/main.py:530                default="https://api.colabfold.com"
#   boltz/src/boltz/data/msa/mmseqs2.py:27     host_url: str = "https://api.colabfold.com"
#   boltz/src/boltz/data/msa/mmseqs2.py:46     res = requests.post(f"{host_url}/...")
#
# boltzdesign.py exposes --use_msa but not the server URL, so the call cannot be
# redirected from the CLI. If GPU nodes have no outbound internet the job fails
# *after* it has already claimed an H200. CPU nodes demonstrably do have internet
# (week 4's env build pulled from storage.googleapis.com and astral.sh).
#
# EVALUATION_PROTOCOL.md section 2.2 wants this anyway, and for a stronger reason:
# target preprocessing is excluded from the compute budget ONLY because it is
# "computed once per target and reused by every arm from a shared read-only cache".
# No such cache exists in this project today. Until one does, the exclusion is
# unjustified and preprocessing would have to be charged per arm, which changes the
# accounting subtask 1.4 is defining. Building the cache is what makes the
# exclusion true.
#
# Usage:
#   sbatch 10_precompute_msa.sbatch TrkA
#
#SBATCH --job-name=msa
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=%x_%A_%a.out
#SBATCH --error=%x_%A_%a.out

set -uo pipefail
TARGET=${1:?usage: sbatch 10_precompute_msa.sbatch <TrkA|IFNAR2|VEGFA>}
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
CACHE=$ROOT/shared/msa_cache
CONFIG=$ROOT/baselines/boltzdesign1/target_configs/$TARGET.json
export PATH="$CONDA_ROOT/bin:$PATH"
mkdir -p "$CACHE"

echo "PROGRESS target=$TARGET host=$(hostname -f) started=$(date -Is)"
[ -f "$CONFIG" ] || { echo "FATAL: no config at $CONFIG"; exit 10; }

# Outbound reachability first. Failing here costs nothing; failing on a GPU node
# costs an allocation.
echo "== checking api.colabfold.com reachability from this node =="
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 https://api.colabfold.com/ || echo 000)
echo "  HTTP $code"
if [ "$code" = "000" ]; then
  echo "FATAL: no outbound access to api.colabfold.com from $(hostname -f)."
  echo "       Report this rather than retrying: it means the MSA has to come from"
  echo "       a local mmseqs2 database, which is a different piece of work and"
  echo "       changes what section 1 can run this week."
  exit 20
fi

# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/boltz_design" || exit 21

echo "== extracting the target sequence from the config's structure =="
python - "$CONFIG" "$CACHE" "$TARGET" <<'PY'
"""Pull the target chains out of the PDB the config points at, write one FASTA.

Deliberately does not use the boltz API itself. Letting boltz compute the MSA as
part of a design run is what we are trying to avoid; here we only need the query
sequence, which is read straight from the coordinates so it cannot drift from what
the design run will see.
"""
import json
import pathlib
import sys

THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V", "MSE": "M", "SEC": "U", "PYL": "O",
}

config_path, cache_dir, target = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
cfg = json.loads(pathlib.Path(config_path).read_text(encoding="utf-8"))
pdb = pathlib.Path(cfg["pdb_path"])
wanted = [c.strip() for c in str(cfg["pdb_target_ids"]).split(",") if c.strip()]

if not pdb.is_file():
    sys.exit(f"FATAL: structure missing: {pdb}\n"
             "       Run configs/fix_target_config_paths.py first.")

chains: dict[str, list[tuple[int, str]]] = {c: [] for c in wanted}
seen: set[tuple[str, int]] = set()
for line in pdb.read_text(encoding="utf-8", errors="replace").splitlines():
    if not line.startswith(("ATOM  ", "HETATM")):
        continue
    chain = line[21]
    if chain not in chains:
        continue
    resseq = int(line[22:26])
    if (chain, resseq) in seen:
        continue
    seen.add((chain, resseq))
    chains[chain].append((resseq, THREE_TO_ONE.get(line[17:20].strip().upper(), "X")))

out = cache_dir / f"{target}.fasta"
with out.open("w", encoding="utf-8", newline="") as fh:
    for chain in wanted:
        residues = sorted(chains[chain])
        seq = "".join(aa for _, aa in residues)
        if not seq:
            sys.exit(f"FATAL: chain {chain} has no residues in {pdb.name}; "
                     "pdb_target_ids does not match the file")
        unknown = seq.count("X")
        print(f"  chain {chain}: {len(seq)} residues, "
              f"{residues[0][0]}-{residues[-1][0]}"
              + (f", {unknown} unknown" if unknown else ""))
        fh.write(f">{target}_{chain}\n")
        for i in range(0, len(seq), 60):
            fh.write(seq[i:i + 60] + "\n")
print(f"  wrote {out}")
PY
[ $? -eq 0 ] || { echo "FATAL: sequence extraction failed"; exit 30; }

echo
echo "===== $TARGET sequence cached at $CACHE/$TARGET.fasta ====="
echo
echo "REMAINING, and it needs a decision rather than a command:"
echo "  boltz reads its MSA from a path given per-input, so the cached alignment has"
echo "  to be handed to it rather than letting it call out. Two ways:"
echo "    a) pre-run boltz's own msa step once per target with --msa_server_url and"
echo "       keep the .a3m, then point the design run at it;"
echo "    b) patch main.py's msa_server_url default to a local mmseqs2 instance."
echo "  (a) is in scope this week, (b) is not. Either way the cache must exist before"
echo "  the first GPU job, and both arms plus the Complexa arm must read the SAME"
echo "  cache or section 2.2's exclusion does not hold."
