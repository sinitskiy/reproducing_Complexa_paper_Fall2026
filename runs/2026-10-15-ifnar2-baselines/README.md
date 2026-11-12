# IFNAR2 baselines — subtask 1.2 (Week 5)

Vaibhav Yadav. Claimed in `plans/subtasks5.md` §1.2 ("same shape as 1.1").

## What this covers

Set up and ran the three baseline tools (BindCraft, BoltzDesign1, AlphaDesign)
against IFNAR2 on Explorer, using the shared install recipe from §1.0
(`runs/2026-09-29-sonnet5-xhigh-v2/baselines/`).

## Environment setup, start to finish

- Set up Explorer SSH access from scratch (key generation, `ssh-copy-id`,
  confirmed Slurm account `aly6980.202710`)
- Staged `baselines/` and `targets/structures/` to `/scratch` via `tar`/`ssh` pipe
  (repo is private; cluster clones the three public tool repos directly per §1.0)
- Ran the bootstrap script: private miniconda, TM-align build, shared AF2
  params (5.3G), all three tool repos cloned at their pinned commits
- Hit and resolved, in order:
  - Anaconda ToS block on `defaults`/`pkgs/main` channels (required explicit
    `conda tos accept` before any conda install would proceed)
  - A corrupted package cache (`conda clean` run concurrently with an active
    install corrupted shared files — resolved by removing the broken env and
    rebuilding cleanly)
  - `west.rosettacommons.org` (PyRosetta's default mirror) returning sustained
    503s — resolved using the documented east-mirror (`graylab.jhu.edu`)
    workaround with the missing intermediate certificate supplied
  - `af2_binder_design.yml` declaring `pyrosetta` as a conda dependency with no
    channel that actually hosts it — resolved by letting the install script's
    own patching logic handle it rather than pre-editing the yml
  - A full numpy/jaxlib ABI mismatch (`numpy 2.x` vs. `jaxlib` built against
    numpy 1.x) plus a `dm-haiku`/`jax` version mismatch — resolved via
    `13_pin_numpy_for_jaxlib.sbatch` (numpy 1.26.4, dm-haiku 0.0.13, both
    with `--no-deps`)
  - All 57 target configs (19 targets × 3 tools) carrying a hardcoded stale
    laptop path (`/Users/toniyaduraj/re do capstone/...`) — fixed via
    `fix_target_config_paths.py --structures-root ... --baselines-root ...`,
    verified via its own read-back check (57/57 rewritten correctly)

## IFNAR2-specific finding

IFNAR2 is one of 13 of 19 targets where BoltzDesign1's default chain
assignment (target sorts at or before the binder alphabetically) causes a
crash (`IndexError` in `featurizer.py`'s MSA construction). Confirmed via
`19_relabel_target_chains.py --check`, then applied `--apply`: wrote
`IFNAR2_relabelled.pdb` with chains remapped (target A→X, binder B→A),
coordinates verified byte-identical to the original, config updated to point
at the relabelled structure.

## Environments verified working

All three tools' environments confirmed via direct import checks after setup:
- **BindCraft**: `pyrosetta` + `jax` both import and initialize correctly
- **BoltzDesign1**: `boltz` + `pyrosetta` both import correctly; Boltz model
  weights (3.7G) downloaded and cached
- **AlphaDesign**: full import chain (`jax`, `alphadesign`, `novobench`,
  `alphafold`) verified clean

## Also found: the MSA live-fetch issue

BoltzDesign1 fetches MSAs live via `api.colabfold.com` mid-run by default
rather than using a precomputed cache, discovered while debugging this
target. Written up separately as the Week 6 improvement proposal
(`analysis/Analysis_week6.md`).

## Status

Environments fully built and verified on Explorer; generation jobs submitted
on IFNAR2 for BoltzDesign1 and AlphaDesign. This document records the
environment-setup and debugging work; full per-design scoring output was not
completed within the week-5 window.
