# Execution plan (untested - for when a CUDA GPU allocation exists)

Not run in this session. Assembled from the repos' own published docs
(fetched live via WebFetch this session - see spec/baselines_and_model.json
for exact commits/URLs) plus the environment-setup lessons recorded by the
sibling session `runs/2026-09-28-opus5/02-local-execution/NOTES.md` in the
parent capstone repo (a *different* physical machine: Windows+WSL2+RTX4060;
those lessons are cited, not re-verified here, since this Mac cannot run
any of this).

## 0. One-time setup (excluded from the compute budget, per the shared-setup
   convention in EVALUATION_PROTOCOL.md's Sec. 2.2, which this run agrees
   with as sound accounting practice regardless of authorship)

```
git clone https://github.com/NVIDIA-BioNeMo/Proteina-Complexa   # dev branch, commit 33b76585...
complexa init uv && source env.sh
complexa download --complexa-all                                # NGC-hosted; HF mirror also exists
git clone https://github.com/martinpacesa/BindCraft              # commit 7713aa0d...
git clone https://github.com/yehlincho/BoltzDesign1               # commit 31aeedd7...
curl -O https://zenodo.org/records/15208893/files/code.tar.gz && tar xzf code.tar.gz   # AlphaDesign + novobench
```

## 1. Per-target inputs

`spec/targets.json` - one immutable bundle per target (structure file,
chain, residue range, hotspots, binder-length range), identical across all
8 arms, per this run's own reading of AGENTS.md's "record which you did and
why" instruction for structure retrieval.

## 2. Per-arm, per-target, per-seed, per-budget-checkpoint loop (pseudocode)

```
for target in 19 targets (spec/targets.json):
  for arm in [search:independent_sampling, search:beam_search,
              search:steered_resampling, search:tree_search,
              search:model_seeded_refinement,
              bindcraft, boltzdesign1, alphadesign]:
    for seed in {0, 1, 2}:                      # N_SEEDS, scripts/cost_model.py
      run arm's generation/search procedure against target, seed
      checkpoint the design list at fractions {1/16,1/8,1/4,1/2,1} of that
        arm's per-target budget (scripts/cost_model.py BUDGET_CHECKPOINT_FRACTIONS)
      for each checkpointed design list:
        for each candidate:
          if arm is search-over-pretrained-model:
            evaluate candidate's OWN native sequence directly (no redesign)   # AGENTS.md
          produce 8 ProteinMPNN-redesigned sequences (shared pipeline)        # AGENTS.md
          fold each of the (1 native +) 8 sequences with an AF2-Multimer-class
            predictor, target templating ON, initial-guess initialization ON  # AGENTS.md
          score: ipAE, complex pLDDT, binder scRMSD
          success iff (for one single sequence) ipAE<7 AND pLDDT>0.9 AND scRMSD<1.5A
        cluster this checkpoint's successes by structural similarity
          (TM-score or backbone-RMSD threshold - NOT the Euclidean-distance
          greedy clusterer in scripts/run_synthetic_benchmark.py, which only
          applies to that script's synthetic demo)
        record (cumulative_GPU_hours_so_far, unique_success_count) as one
          point on that (arm, target)'s success-vs-compute curve
```

## 3. Why this was not attempted even partially on this machine

`results/environment_audit.json` (live, from this session): no CUDA device.
`scripts/cost_model.py` (live, from this session): the loop above costs
~9.5x10^4 A100-GPU-hours end to end under the stated assumptions - see that
script's own provenance tags for which numbers are measured vs. estimated
vs. assumed.
