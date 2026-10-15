#!/bin/bash
# Step 3: AlphaDesign. The hard one. Do not make this anyone's first attempt.
#
# Why it is hard, from reading alpha-design's setup.py at the pinned commit:
#
#   install_requires=[
#     "alphafold @ git+https://github.com/google-deepmind/alphafold.git@v2.3.1",
#     "jax[cuda12]",          <-- no upper bound
#     "matplotlib", "lark-parser"
#   ]
#
# DeepMind's AlphaFold 2.3.1 is a 2023 source tree that assumes a container, and
# the unpinned jax[cuda12] resolves to a JAX far newer than that code expects. Week
# 4 already lost a build to exactly this class of problem: installing atomworks
# after the env was built clobbered a pinned jax 0.4.29 and needed a repair job
# (runs/2026-10-07-opus5/.../jobs/cpu08_repair_env.sbatch). Here the pin does not
# even exist to clobber.
#
# So this script installs in a deliberate order and pins JAX *after* the dependency
# resolver has had its way, then verifies. If the import chain fails, it says so and
# exits rather than leaving a half-built env that fails on a GPU node later.
#
# novobench is cloned by 00_bootstrap and installed here. Our week-3 baseline notes
# omit it; alpha-design's own README lists it as a required second checkout.
#
#SBATCH --job-name=bl03_alphadesign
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
export TMPDIR=$ROOT/tmp PIP_CACHE_DIR=$ROOT/pip
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR"

echo "PROGRESS step=1/6 host=$(hostname -f) started=$(date -Is)"
[ -x "$CONDA_ROOT/bin/conda" ] || { echo "FATAL: run 00_bootstrap.sbatch first"; exit 10; }
for d in alpha-design novobench; do
  [ -d "$ROOT/$d" ] || { echo "FATAL: $ROOT/$d missing - 00_bootstrap did not finish"; exit 11; }
done
echo "  alpha-design at $(git -C "$ROOT/alpha-design" rev-parse HEAD)"
echo "  novobench    at $(git -C "$ROOT/novobench" rev-parse HEAD)"

echo "PROGRESS step=2/6 create env  t=$(( $(date +%s) - START ))s"
if [ -d "$CONDA_ROOT/envs/alphadesign" ]; then
  echo "  env exists, reusing"
else
  # --override-channels -c conda-forge on purpose. Miniconda 26.7.1 refuses to use
  # repo.anaconda.com/pkgs/{main,r} until their Terms of Service are accepted
  # (CondaToSNonInteractiveError, hit on the first attempt 2026-10-14). Accepting a
  # ToS is the account owner's call, not a script's; conda-forge carries everything
  # needed here and the question does not arise. ~/.condarc is also set to
  # channels: [conda-forge] with strict priority, which fixes the two upstream
  # installers that call `conda create` themselves.
  conda create --name alphadesign --override-channels -c conda-forge python=3.10 -y >/dev/null \
    || { echo "FATAL: conda create failed"; exit 20; }
fi
# shellcheck disable=SC1091
source "$CONDA_ROOT/bin/activate" "$CONDA_ROOT/envs/alphadesign" || exit 21
python --version

echo "PROGRESS step=3/6 what the setup.py actually asks for  t=$(( $(date +%s) - START ))s"
sed -n '/install_requires/,/]/p' "$ROOT/alpha-design/setup.py"

echo "PROGRESS step=4/6 install alpha-design and novobench  t=$(( $(date +%s) - START ))s"
pip install -q -e "$ROOT/alpha-design" 2>&1 | tail -20
RC=${PIPESTATUS[0]}
echo "  alpha-design rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: alpha-design install failed - this is the AlphaFold 2.3.1 git dependency"; exit 40; }

pip install -q -e "$ROOT/novobench" 2>&1 | tail -20
RC=${PIPESTATUS[0]}
echo "  novobench rc=$RC"
[ "$RC" -eq 0 ] || { echo "FATAL: novobench install failed"; exit 41; }

echo "PROGRESS step=5/6 pin JAX after the resolver  t=$(( $(date +%s) - START ))s"
# Installed last on purpose. setup.py's unpinned jax[cuda12] will have pulled
# whatever is current; 0.4.29+cuda12 is the version week 4 settled on for this
# cluster's driver and is the one combination known to work here. Pinning before
# the editable installs would just get clobbered by them, which is precisely the
# week-4 cpu08 failure.
pip install -q "jaxlib==0.4.29+cuda12.cudnn91" \
  -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -6
echo "  jaxlib rc=${PIPESTATUS[0]}"
pip install -q "jax[cuda12]==0.4.29" \
  -f https://storage.googleapis.com/jax-releases/jax_cuda_releases.html 2>&1 | tail -6
echo "  jax rc=${PIPESTATUS[0]}"

echo "PROGRESS step=6/6 verify the import chain  t=$(( $(date +%s) - START ))s"
python - <<'PY'
import importlib.metadata as m
import sys
for pkg in ("alpha-design", "novobench", "alphafold", "jax", "jaxlib", "lark-parser", "matplotlib"):
    try:
        print(f"  {pkg:14s} {m.version(pkg)}")
    except Exception as exc:                      # noqa: BLE001
        print(f"  {pkg:14s} ABSENT ({type(exc).__name__})")

ok = True
for mod in ("jax", "alphadesign", "novobench"):
    try:
        __import__(mod)
        print(f"  import {mod}: ok")
    except Exception as exc:                      # noqa: BLE001
        print(f"  import {mod}: FAILED - {type(exc).__name__}: {exc}")
        ok = False
sys.exit(0 if ok else 1)
PY
IMPORT_RC=$?

# The AF2 parameters alpha-design wants are the ones 00_bootstrap already fetched.
# download_params.sh pulls the identical file to ./params, so do not run it.
AF2_DIR=$ROOT/shared/af2_params
echo "  AF_PARAMS=$AF2_DIR ($(ls "$AF2_DIR" 2>/dev/null | wc -l) files)"
echo "  Pass it as --param_path $AF2_DIR ; do NOT run download_params.sh, it re-downloads 5.3 GB."

if [ "$IMPORT_RC" -ne 0 ]; then
  echo
  echo "===== AlphaDesign env is INCOMPLETE after $(( $(date +%s) - START ))s ====="
  echo "Report this rather than working around it: a half-built env fails on a GPU"
  echo "node and burns an allocation. Section 1 can proceed with BindCraft and"
  echo "BoltzDesign1 while this is sorted out; AlphaDesign produces almost no unique"
  echo "successes in the source paper's own Figure 7, so it is the cheapest to defer."
  exit 60
fi

echo
echo "===== AlphaDesign installed in $(( $(date +%s) - START ))s ====="
echo "Next: sbatch 04_record_versions.sbatch"
