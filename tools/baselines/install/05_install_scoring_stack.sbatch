#!/bin/bash
# Step 5: the scoring stack. Without this, §1 produces designs that cannot be turned
# into comparable numbers.
#
# Found missing on 2026-10-14 by reading what the week-3 evaluation wrappers actually
# call. Neither repository appears in subtasks5.md, in the baseline READMEs, or in any
# install step anyone has written:
#
#   evaluation/af2_initial_guess_eval.py  ->  nrbennet/dl_binder_design
#       af2_initial_guess/predict.py, which IS the "AlphaFold2-based predictor with
#       target templating and initial-guess initialization" AGENTS.md step 2 requires.
#
#   evaluation/mpnn_redesign.py           ->  dauparas/ProteinMPNN  @ 8907e667
#       for step 1's eight redesigned binder sequences per candidate.
#
# The AF2 parameters are already in place: 00_bootstrap's shared download includes all
# five params_model_*_multimer_v3.npz, which is what AF2-multimer needs.
#
# This step is still environment build, so §2.2 excludes it from the compute budget.
#
#SBATCH --job-name=bl05_scoring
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

echo "PROGRESS step=1/5 host=$(hostname -f) started=$(date -Is)"
[ -x "$CONDA_ROOT/bin/conda" ] || { echo "FATAL: run 00_bootstrap.sbatch first"; exit 10; }
[ -s "$ROOT/shared/af2_params/params_model_1_multimer_v3.npz" ] \
  || { echo "FATAL: AF2 multimer parameters missing from shared/af2_params"; exit 11; }

clone_at() {
  local url=$1 dir=$2 commit=$3
  if [ ! -d "$ROOT/$dir/.git" ]; then
    git clone --quiet "$url" "$ROOT/$dir" || { echo "FATAL: clone $dir failed"; return 1; }
  fi
  git -C "$ROOT/$dir" fetch --quiet --all
  if [ "$commit" != "HEAD" ]; then
    git -C "$ROOT/$dir" checkout --quiet "$commit" \
      || { echo "FATAL: $dir has no commit $commit"; return 1; }
  fi
  echo "  $dir at $(git -C "$ROOT/$dir" rev-parse HEAD)"
}

echo "PROGRESS step=2/5 clone ProteinMPNN  t=$(( $(date +%s) - START ))s"
# Pin from mpnn_redesign.py's own docstring: "verified: latest release v1.0.1,
# commit 8907e667". Weights ship in the repo, so no separate download.
clone_at https://github.com/dauparas/ProteinMPNN.git ProteinMPNN 8907e667 || exit 20
for w in vanilla_model_weights ca_model_weights soluble_model_weights; do
  n=$(ls "$ROOT/ProteinMPNN/$w" 2>/dev/null | wc -l)
  printf "    %-24s %s files\n" "$w" "$n"
done

echo "PROGRESS step=3/5 clone dl_binder_design  t=$(( $(date +%s) - START ))s"
# No pinned commit on record anywhere, so this takes the default branch tip and
# records what it got. Whoever reviews this should pin it properly; an unpinned
# evaluator is exactly the thing EVALUATION_PROTOCOL.md section 1 wants declared.
clone_at https://github.com/nrbennet/dl_binder_design.git dl_binder_design HEAD || exit 21
echo "  NOTE: dl_binder_design is NOT pinned. Record the commit above and pin it."

echo "PROGRESS step=4/5 AF2 environment for the evaluator  t=$(( $(date +%s) - START ))s"
ENV_YML=$ROOT/dl_binder_design/include/af2_binder_design.yml
[ -f "$ENV_YML" ] || { echo "FATAL: $ENV_YML missing - upstream layout changed"; exit 30; }
grep -nE "^name:|^ *- python|cuda|jax" "$ENV_YML" | head -8 | sed 's/^/    /'
if conda env list | grep -qE "^af2_binder_design\s"; then
  echo "  env already exists, reusing"
else
  conda env create -f "$ENV_YML" 2>&1 | tail -20
  RC=${PIPESTATUS[0]}
  echo "  conda env create rc=$RC"
  [ "$RC" -eq 0 ] || { echo "FATAL: AF2 evaluator environment build failed"; exit 31; }
fi

# dl_binder_design expects the AF2 weights under af2_initial_guess/model_weights.
# Symlink rather than copy: one 5.3 GB set, shared with the generators.
WEIGHTS_DIR=$ROOT/dl_binder_design/af2_initial_guess/model_weights
if [ -e "$WEIGHTS_DIR" ] && [ ! -L "$WEIGHTS_DIR" ]; then
  echo "  $WEIGHTS_DIR exists and is not a symlink; leaving it alone"
else
  ln -sfn "$ROOT/shared" "$WEIGHTS_DIR"
  echo "  $WEIGHTS_DIR -> $ROOT/shared  (expects params/ inside; check upstream layout)"
fi

echo "PROGRESS step=5/5 verify  t=$(( $(date +%s) - START ))s"
python3 - <<PY
import pathlib, sys
root = pathlib.Path("$ROOT")
checks = {
    "ProteinMPNN/protein_mpnn_run.py": root / "ProteinMPNN/protein_mpnn_run.py",
    "ProteinMPNN helper_scripts":      root / "ProteinMPNN/helper_scripts",
    "dl_binder_design predict.py":     root / "dl_binder_design/af2_initial_guess/predict.py",
    "AF2 multimer params":             root / "shared/af2_params/params_model_1_multimer_v3.npz",
    "week-3 evaluation wrappers":      root / "evaluation/af2_initial_guess_eval.py",
}
ok = True
for label, path in checks.items():
    present = path.exists()
    ok &= present
    print(f"  {label:<34} {'present' if present else 'MISSING'}")
sys.exit(0 if ok else 1)
PY
[ $? -eq 0 ] || { echo "FATAL: scoring stack incomplete"; exit 40; }

echo
echo "===== scoring stack installed in $(( $(date +%s) - START ))s ====="
echo
echo "REMAINING, and it is not a command:"
echo "  dl_binder_design has no pinned commit anywhere in this project. Section 1 of"
echo "  EVALUATION_PROTOCOL.md requires each arm to declare its in-loop predictors in"
echo "  writing before runs begin, and the evaluator is the one thing every arm is"
echo "  compared through. Pin it, record the commit, and put it in the brief."
