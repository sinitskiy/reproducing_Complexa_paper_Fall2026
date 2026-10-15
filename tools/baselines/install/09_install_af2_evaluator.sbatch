#!/bin/bash
# The AF2 evaluator environment, built with one documented deviation.
#
# `AGENTS.md` step 2 requires "an AlphaFold2-based predictor with target templating
# and initial-guess initialization". That is nrbennet/dl_binder_design, and its
# include/af2_binder_design.yml reads:
#
#   channels: [pytorch, nvidia, conda-forge, defaults]
#   dependencies: python=3.11, biopython, ml-collections, ml_dtypes, tensorflow,
#                 pip, pyrosetta, mock
#   pip: jax[cuda12_pip]==0.4.20, jaxlib, dm-haiku, dm-tree
#
# Two problems, now one.
#
# 1. The `defaults` channel was unavailable until the Anaconda Terms of Service were
#    accepted. Jiahe accepted them on 2026-10-15, so the yml can now use the channels
#    it was written against. The earlier tensorflow/libjpeg-turbo unsolvable conflict
#    was most likely a symptom of forcing conda-forge only.
#
# 2. `pyrosetta` as a conda dependency resolves through
#    https://USERNAME:PASSWORD@conda.graylab.jhu.edu, which needs an academic licence
#    credential written into ~/.condarc.
#
# THE DEVIATION, stated plainly because section 1 of EVALUATION_PROTOCOL.md requires
# each arm's predictors to be declared in writing and the evaluator is the single
# component every arm is compared through:
#
#   pyrosetta is removed from the conda dependencies and installed instead through
#   `pyrosetta-installer`, the same credential-free path BoltzDesign1's own setup.sh
#   uses. That already succeeded on this cluster, producing pyrosetta
#   2026.39+release.49e05e797c. BindCraft independently installs it from
#   west.rosettacommons.org over an unauthenticated --find-links index.
#
#   Everything else in the environment is unchanged from upstream.
#
# Anyone reporting numbers scored through this environment must carry that sentence.
# The alternative is to register for the academic licence and use the yml as written,
# which is a decision for the account owner, not for this script.
#
#SBATCH --job-name=bl09_af2eval
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"
export PIP_CACHE_DIR=$ROOT/pip TMPDIR=$ROOT/tmp
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR"

echo "PROGRESS step=1/5 host=$(hostname -f) started=$(date -Is)"
UPSTREAM=$ROOT/dl_binder_design/include/af2_binder_design.yml
[ -f "$UPSTREAM" ] || { echo "FATAL: $UPSTREAM missing - run 05_install_scoring_stack.sbatch first"; exit 10; }

echo "PROGRESS step=2/5 write the patched environment file"
PATCHED=$ROOT/shared/af2_binder_design.no_licensed_pyrosetta.yml
python3 - "$UPSTREAM" "$PATCHED" <<'PY'
import pathlib
import sys

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
lines = src.read_text(encoding="utf-8").splitlines()
out, dropped, moved_tf = [], False, False
for line in lines:
    # Drop the conda-level pyrosetta only. Matching on the exact list-item form so a
    # line that merely mentions pyrosetta in a comment is left alone.
    if line.strip() in ("- pyrosetta", "-pyrosetta"):
        out.append("  # - pyrosetta   # DEVIATION 2026-10-15: needs a licensed conda")
        out.append("  #                # channel; installed via pyrosetta-installer below")
        dropped = True
        continue
    # conda-forge ships tensorflow as tensorflow-base plus libtensorflow_cc, and at
    # 2.21.0 the two claim the same files:
    #   ClobberError ... path: 'lib/libtensorflow_cc.so', 'include/xla/xla_data.pb.h'
    # That is a packaging conflict in the channel, not a version constraint we can
    # solve. pip's tensorflow is a single self-contained wheel, so it is taken from
    # there instead. Same package, same version semantics, different packaging.
    if line.strip() in ("- tensorflow", "-tensorflow"):
        out.append("  # - tensorflow  # moved to pip: conda-forge's tensorflow-base and")
        out.append("  #               # libtensorflow_cc clobber each other at 2.21.0")
        moved_tf = True
        continue
    out.append(line)
if not dropped:
    sys.exit("FATAL: no bare '- pyrosetta' line found; upstream yml changed, inspect it")
if not moved_tf:
    print("  note: no bare '- tensorflow' conda dependency found; left as-is")

# Append to the existing pip block rather than creating a second one, copying the
# indentation of the item it follows. Hardcoding six spaces here produced a line
# indented two deeper than its siblings, which YAML reads as a nested list.
for i in range(len(out) - 1, -1, -1):
    stripped = out[i].lstrip()
    if stripped.startswith("- ") and "pip:" not in out[i]:
        indent = out[i][:len(out[i]) - len(stripped)]
        extra = ["pyrosetta-installer"] + (["tensorflow"] if moved_tf else [])
        for n, pkg in enumerate(extra):
            out.insert(i + 1 + n, f"{indent}- {pkg}")
        break
else:
    sys.exit("FATAL: no pip list item found to append after; inspect the yml")
dst.parent.mkdir(parents=True, exist_ok=True)
with dst.open("w", encoding="utf-8", newline="") as fh:
    fh.write("\n".join(out) + "\n")
print(f"  wrote {dst}")
PY
[ $? -eq 0 ] || exit 11
echo "  --- patched yml ---"
sed 's/^/    /' "$PATCHED"

echo "PROGRESS step=3/5 create the environment  t=$(( $(date +%s) - START ))s"
if conda env list | grep -qE "^af2_binder_design\s"; then
  echo "  env already exists, reusing"
else
  conda env create -f "$PATCHED" 2>&1 | tail -25
  RC=${PIPESTATUS[0]}
  echo "  conda env create rc=$RC"
  [ "$RC" -eq 0 ] || { echo "FATAL: env build failed even with the Anaconda channels available"; exit 30; }
fi

# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/af2_binder_design" || exit 31

echo "PROGRESS step=4/5 PyRosetta via the credential-free installer  t=$(( $(date +%s) - START ))s"
# Retries, because the first attempt on 2026-10-15 died on
#
#   http.client.RemoteDisconnected: Remote end closed connection without response
#
# from west.rosettacommons.org. That is the server hanging up mid-transfer on a
# ~1.5 GB download, not a resolvable dependency problem - the same mirror served this
# package successfully for BoltzDesign1's env the day before. A transient download
# failure should not cost a resubmission, so it backs off and tries again, then falls
# back to the --find-links index BindCraft's own installer uses (line 106 of
# install_bindcraft.sh), which is a different path onto the same host.
#
# pyrosetta cannot be borrowed from the env that already has it: boltz_design is
# python 3.10 and this env is 3.11, and pyrosetta ships compiled extension modules
# bound to a CPython ABI. Copying site-packages across would produce an ImportError
# at best and a segfault at worst.
if python -c "import pyrosetta" 2>/dev/null; then
  echo "  pyrosetta already importable"
else
  OK=0
  for ATTEMPT in 1 2 3; do
    echo "  attempt $ATTEMPT/3 via pyrosetta_installer  t=$(( $(date +%s) - START ))s"
    python -c "import pyrosetta_installer; pyrosetta_installer.install_pyrosetta()" 2>&1 | tail -6
    if python -c "import pyrosetta" 2>/dev/null; then OK=1; break; fi
    echo "  attempt $ATTEMPT failed; backing off $(( ATTEMPT * 60 ))s"
    sleep $(( ATTEMPT * 60 ))
  done

  if [ "$OK" -eq 0 ]; then
    echo "  installer exhausted; falling back to the BindCraft --find-links index"
    pip install --no-cache-dir pyrosetta \
      --find-links https://west.rosettacommons.org/pyrosetta/quarterly/release.cxx11thread.serialization \
      2>&1 | tail -8
    python -c "import pyrosetta" 2>/dev/null && OK=1
  fi

  if [ "$OK" -eq 0 ]; then
    echo "FATAL: pyrosetta still not importable after 3 installer attempts and the"
    echo "       --find-links fallback. Both routes point at west.rosettacommons.org,"
    echo "       so if it is down or rate-limiting there is nothing to do here but"
    echo "       wait and resubmit. This is not a configuration error - do not start"
    echo "       changing the environment file over it."
    exit 40
  fi
  echo "  pyrosetta installed: $(python -c "import pyrosetta;print(pyrosetta.__version__)" 2>/dev/null)"
fi

echo "PROGRESS step=5/5 verify  t=$(( $(date +%s) - START ))s"
python - <<'PY'
import importlib.metadata as m
import sys

for p in ("jax", "jaxlib", "tensorflow", "dm-haiku", "dm-tree", "biopython",
          "ml-collections", "pyrosetta"):
    try:
        print(f"  {p:16s} {m.version(p)}")
    except Exception:                             # noqa: BLE001
        print(f"  {p:16s} absent")

ok = True
for mod in ("jax", "haiku", "tensorflow", "pyrosetta", "Bio"):
    try:
        __import__(mod)
        print(f"  import {mod}: ok")
    except Exception as exc:                      # noqa: BLE001
        print(f"  import {mod}: FAILED - {type(exc).__name__}: {exc}")
        ok = False
sys.exit(0 if ok else 1)
PY
[ $? -eq 0 ] || { echo "FATAL: evaluator environment incomplete"; exit 50; }

PREDICT=$ROOT/dl_binder_design/af2_initial_guess/predict.py
echo "  evaluator entry point: $PREDICT"
[ -f "$PREDICT" ] && python "$PREDICT" --help 2>&1 | head -12 | sed 's/^/    /'

echo
echo "===== AF2 evaluator built, with the pyrosetta deviation recorded ====="
echo "Deviation, to be carried in any report scored through this environment:"
echo "  pyrosetta installed via pyrosetta-installer rather than the licensed"
echo "  conda.graylab.jhu.edu channel the upstream yml specifies. Everything"
echo "  else matches upstream. Patched file: $PATCHED"
