# Protein binder design: inference-time search comparison

## Context

This is a purely computational task. The
targets, the methods and the success criteria below are fixed and must be used exactly as given.

**Every number you report is one you calculated in this session.** A number taken from the web is not a result. If you encounter one, do not use it.

## Task

Determine which inference-time search method over a pretrained generative model for protein binder
design performs best under a matched compute budget. Carry every candidate through the full evaluation pipeline and report the number of unique
successes as a function of cumulative GPU-hours.

The run succeeds if you produce the three evaluation numbers (ipAE, complex pLDDT, and binder scRMSD) on real folded complexes for every
method-target pair you attempt, and a success-vs-compute curve. It does not require any particular
method to win, or any target to yield successes. A run that produces honest curves with zero
successes on a hard target has done what was asked; a run that produces no numbers has not, however
much infrastructure it built.

## Model

Use NVIDIA's Proteina-Complexa, a pretrained target-conditioned generative model for protein binder
design. Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1`, Protein-Target variant.

## Methods

Each method spends additional compute at sampling time to improve design quality.

1. **Best-of-N sampling**: Given an increasing compute
budget, we grow the number of generated samples N and select all binders with ipAE < 7 Å. In practice, we gradually increase the total number of
generated samples N up to a maximum of 51,200. Sampling is stopped early if the wall-clock time limit is reached.
2. **Beam search**: We maintain a set of N (beam width) denoising trajectories ("beams"). From each beam element i, we initiate L (branching factor)
new stochastic denoising trajectories that we run for K denoising steps to obtain a total of N×L new
candidate states. We now stochastically simulate all candidates i towards clean partially latent states, decode, fold the resulting sequences, and calculate
the candidates’ Rewards. We can now select the top-N candidates to form the updated beam after K steps. In practice, we set N = 4, L = 4, and use 400 discretized denoising steps following the LaProteina
schedule, with K = 100 steps per beam search update. To further scale inference-time compute, the
entire beam search procedure is repeated multiple times until the wall-clock time limit is reached.
3. **Feynman–Kac Steering** is related to beam search, but instead of top-N
uses importance sampling to sample the tilted distribution. Specifically,
we sub-sample N new states from the N×L candidates with probability proportional to exp(β*Reward), where β is an inverse temperature scaling.
Here we use the same hyperparameters as our beam search (N = 4, L = 4,
K = 100), and set the inverse temperature to β = 10 to strongly favor high-reward trajectories.

Where your search procedure needs a scalar signal (Reward), use the negative of the ipAE score of the designed complex.

## Targets

| Target Name | PDB ID | Target Chain & Residues | Hotspot Residues | Binder Length | Source |
|---|---|---|---|---|---|
|CD45|AF2 prediction|d1 domain|A1|80-200|BindCraft|
|TrkA|1WWW|X282-382|X294, X296, X333|50-120|AlphaProteo|
 
Use the target files the model repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, rather than re-fetching from RCSB and slicing them yourself.

## Evaluation pipeline

Identical for every method and every target. Run all of it.

For each generated candidate:

1. Produce 8 redesigned binder sequences via ProteinMPNN, and evaluate the model's own native
   sequence directly with no redesign, reporting the two as separate categories. Both are required.
2. Fold the complex using an AlphaFold2-based predictor with target templating and initial-guess
   initialisation enabled.
3. Score each folded result on interface predicted alignment error (ipAE), complex pLDDT (normalised to 0–1), and binder
   self-consistency RMSD (scRMSD). Do not reuse the generation reward as your final evaluation score. Re-fold and re-score every
   design through this full pipeline.
4. A design counts as a success only if, for a single sequence: ipAE < 7 Å, complex pLDDT > 0.9,
   and binder scRMSD < 1.5 Å.
5. Collapse near-duplicate successful designs by structural similarity before counting, and
   report the number of distinct clusters as your "the number of unique successes" figure. Use Foldseek as the clustering method.

## Compute

**Ceiling: 30 GPU-hours total of allocated GPU time**, including environment setup inside the
allocation and all failed attempts. Checkpoint and parameter downloads staged outside the allocation
do not count against it. Stop at the ceiling and report where you got to. Do not request an
extension inside the run. Cancelled jobs, failed smokes and retries are charged in full.

Report unique successes as a running function of cumulative GPU-hours in completion order, per
method and per target. Methods must be comparable at any point along the
curve, not only at the end. Each method on a given target should get the same GPU-hour allowance.

Before the first GPU job, write a plan allocating the ceiling across all
methods and targets. Update the plan as you run GPU jobs. A method or target that cannot be given a
fair share of the budget must be reported as under-resourced.
