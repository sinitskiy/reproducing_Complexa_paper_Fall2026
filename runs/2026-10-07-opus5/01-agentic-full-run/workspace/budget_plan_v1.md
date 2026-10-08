# Budget plan v1 — written before the first GPU job

Ceiling: **30 GPU-hours** of allocated GPU time (source: brief §Compute). A GPU-hour is one GPU
held for one hour. All CPU jobs so far cost **0 GPU-hours** (partition `short`, `--gres none`).

## Inherited sizing basis

All inherited from brief §Sizing basis (measured on runs/2026-10-06-opus5, TrkA, **H200, float32**):

| quantity | value | tag |
|---|---|---|
| generation, reward off | 5.12 s/sample | inherited |
| in-loop AF2 reward | +15.32 s/sample | inherited |
| evaluation (MPNN + AF2 refold + scRMSD) | 27.4–31.3 s/candidate | inherited |
| full pipeline | 0.0201 GPU-h/candidate | inherited |
| one target, one category, N=32 | 0.6417 GPU-h | inherited |
| dry run spent on its own mistakes | 0.1367 / 1.2125 GPU-h = 11.3% | inherited |

Derived (inferred, R5):
- cost of one scored state during search = 5.12 + 15.32 = **20.44 s/sample**
- candidates per GPU-h, independent sampling = 1.0 / 0.0201 = **49.75 ~= 50 candidates/GPU-h**
- 11.3% of the 30 GPU-h ceiling = 0.113 x 30 = **3.39 GPU-h** expected loss to my own mistakes

## Allocation

I keep the brief's indicative 5 / 25 split rather than revising it. Reason: although the
environment build cost 0 GPU-h (it ran on CPU partitions, so that part of the reserve was not
needed), the reserve is dominated by the inherited 11.3% mistake rate (3.39 GPU-h) plus GPU
attestation, a calibration smoke and the mandatory VEGFA probe, which I size below at ~0.55 GPU-h.
3.39 + 0.55 = 3.94 GPU-h, and 5 GPU-h leaves ~1.06 GPU-h of genuine slack. Revising the reserve
downward to buy more experiment time would spend the margin the dry run proves I need.

```
reserve: GPU attestation, calibration smoke, VEGFA probe, failed attempts    5 GPU-h
experiment                                                                  25 GPU-h
                                                                            -------
total                                                                       30 GPU-h

per-method allowance = 25 GPU-h / 5 methods                                = 5.0 GPU-h/method
split across targets by relative-cost weight (sum 5.0):
  TrkA    weight 1.0  -> 1.0 GPU-h per method    (3 chains? no: 1 chain, 101 res)
  IFNAR2  weight 1.5  -> 1.5 GPU-h per method    (1 chain, 103 res)
  VEGFA   weight 2.5  -> 2.5 GPU-h per method    (2 chains, 94+94 = 188 res)
check: 5 methods x (1.0 + 1.5 + 2.5) = 5 x 5.0 = 25 GPU-h
```

The weights are the operator's, derived from residue count, **not measured** (source: brief
§Compute, "the operator's guess from residue count, not a measurement"). I will measure the first
job on each target and revise this file in writing, as the brief requires.

### Reserve breakdown (planned)

| item | planned GPU-h | basis |
|---|---|---|
| GPU attestation (`verify_env.sh`, smallest unit of work, S2/S4) | 0.05 | chosen by me |
| calibration smoke, TrkA, best-of-n, small N | 0.20 | chosen by me |
| VEGFA multi-chain probe before committing budget (brief §Targets) | 0.30 | chosen by me |
| failed attempts / cancelled jobs | 3.39 | inferred, 11.3% x 30 |
| unassigned slack | 1.06 | remainder |
| **total** | **5.00** | |

### Expected candidate counts at these allowances (inferred, pre-calibration)

Independent sampling (best-of-n), at the inherited 0.0201 GPU-h/candidate on TrkA:
- TrkA: 1.0 / 0.0201 = **~50 candidates**

For categories 2-4 the in-loop reward is paid on intermediate states too, so the candidate count
falls sharply. With `step_checkpoints = [0,100,200,300,400]` (5 checkpoints) and beam
`n_branch=4, beam_width=4`, a single beam run scores on the order of n_branch x beam_width = 16
lookahead states per checkpoint. Over 4 checkpoint transitions that is ~64 scored states at
20.44 s each = 64 x 20.44 = 1308 s = 0.363 GPU-h, which yields only `beam_width = 4` final
candidates, plus evaluation at ~29 s/candidate (midpoint of the inherited 27.4-31.3 range)
= 4 x 29 = 116 s = 0.032 GPU-h. Total ~0.395 GPU-h for 4 candidates = **0.099 GPU-h/candidate**,
about 4.9x the cost per candidate of independent sampling.

So at a matched 1.0 GPU-h on TrkA I expect roughly:
- best-of-n: ~50 candidates
- beam-search / fk-steering: ~10 candidates (1.0 / 0.099 = 10.1)
- mcts (n_simulations=20): comparable order, to be measured
- model-seeded refinement (repo-internal): dominated by the ColabDesign optimisation loop,
  unmeasured, to be measured

**This asymmetry is the point of the experiment**, not a defect: the comparison is at matched
GPU-hours, not matched candidate count (brief §Your side of the comparison).

## Hyperparameters I am choosing

Starting from the repo defaults in `configs/pipeline/binder/binder_generate.yaml` (source: repo
commit 6c6bd71a72741a4d8c139ab54e2fd0012eb0bdd9), because they are the authors' own settings and
changing them without measurement would add a confound:

| category | repo default kept | why |
|---|---|---|
| 1 independent sampling | `best-of-n`, `replicas: 2` | repo default |
| 2 beam search | `n_branch: 4, beam_width: 4` | repo default |
| 3 steered resampling | `fk-steering`, `n_branch: 4, beam_width: 4, temperature: 0.1` | repo default |
| 4 tree search | `mcts`, `n_simulations: 20, exploration_prob: 0.5, exploration_constant: 1.0` | repo default |
| 5 model-seeded refinement, repo-internal variant | `refinement.algorithm: sequence_hallucination` (default is `null`) | the only value the factory accepts |
| shared | `step_checkpoints: [0,100,200,300,400]` | repo default |

Sample count per run (`dataloader.dataset.nsamples`) is **mine to set** and is the knob I use to
land each method-target pair inside its matched allowance. It is not fixed across methods: fixing
it would compare at equal N, which is the specific error the brief forbids.

## Seeds (S15)

Every run gets an explicit, distinct seed, recorded with its results. The repo default is
`seed: 5`, which the dry run left in place for both of its jobs and then pooled as independent
draws; I will not reuse it. Seed assignment: `seed = 1000 + 100*target_index + method_index`,
target_index TrkA=0 / IFNAR2=1 / VEGFA=2, method_index 1..5 in the order above. Recorded per run.

## Reward

Left at the repo default, which already matches the brief: `AF2RewardModel`, `protocol: binder`,
`use_multimer: True`, `num_recycles: 3`, `use_initial_guess: True`, `reward_weights.i_pae = -1.0`
with every other weight 0.0 — i.e. the scalar signal is the predicted inter-chain alignment error
and nothing else (source: configs/pipeline/binder/binder_generate.yaml, repo commit above).
