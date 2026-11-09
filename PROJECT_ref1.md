<!-- version: project-ref1  frozen 2026-11-09.  Derived from PROJECT_ref0.md; only the Evaluation pipeline section differs. -->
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

This section states the evaluation configuration directly, with the source of each value. These
are the settings to use; they are not defaults to be discovered, compared or overridden. Several of
them differ from the values shipped in `configs/pipeline/binder/binder_evaluate.yaml`, which is a
speed-oriented default, not the protocol the study used. That difference is expected and is
documented in the table at the end of this section — set the values given here and move on. Do not
report them as mismatches, deviations or overrides.

For each generated candidate:

1. Evaluate three sequence categories, reported separately and never pooled:
   - **self** — the model's own generated sequence, no redesign.
   - **mpnn** — full-sequence redesign of the binder.
   - **mpnn_fixed** — redesign that holds the interface residues fixed.

   Produce **8** redesigned sequences per backbone for each redesign category, fold and score all
   eight, and keep all eight. Do not collapse them to one before the success test — step 4 is
   applied to each redesign separately. Use **ProteinMPNN** as the inverse-folding model, not
   SolubleMPNN and not LigandMPNN.

   `mpnn_fixed` has to decide which residues count as the interface, and that is a distance cutoff.
   It does nothing while only `self` and `mpnn` are in scope, which is why it is easy to leave
   unstated; with this category in scope it changes which amino acids are held, so state it.

   ```
   metric.sequence_types        = [self, mpnn, mpnn_fixed]  # source: paper Table 2, whose Unique Successes column has the three sub-columns Self, MPNN-FI, MPNN; caption: "MPNN-FI the same with fixed interface amino acids". Sec. 4.1: "we evaluate both self-generated model sequences and backbone-based re-design with ProteinMPNN, with and without preserving interface residues"
   metric.num_redesign_seqs     = 8                         # per redesign category, not in total. source: paper Appendix F, "we generate 8 re-designed binder sequences using ProteinMPNN"; code default DEFAULT_NUM_REDESIGN_SEQS_PROTEIN = 8 in evaluation/binder_eval_utils.py:50
   metric.inverse_folding_model = protein_mpnn              # source: paper Sec. 4.1 and Appendix F; ProteinMPNN for protein targets, LigandMPNN only for small-molecule targets (Appendix F, where it yields one sequence per sample rather than eight)
   metric.interface_cutoff      = 8.0                       # Angstrom. Defines the residues mpnn_fixed holds fixed. source: evaluation/binder_eval_utils.py:48, DEFAULT_INTERFACE_CUTOFF_PROTEIN = 8.0; binder_evaluate.yaml ships the same value, so this one is not a change
   ```

2. Fold the complex with **AlphaFold2-Multimer through the ColabDesign implementation**, with
   target templating and the initial-guess option both enabled.

   ```
   metric.binder_folding_method = colabdesign   # source: paper Appendix F, "we enable target templating as well as the initial guess option"
   ```

3. Score each folded result on interface predicted alignment error (ipAE), complex pLDDT
   (normalised to 0–1), and binder self-consistency RMSD (scRMSD). Do not reuse the generation
   reward as your final evaluation score. Re-fold and re-score every design through this full
   pipeline.

   The stored ipAE column is pAE/31; multiply by 31 before applying the threshold. Confirm the
   factor in the code you are running rather than trusting this sentence.

4. A design counts as a success only if, for a single sequence, all three hold:

   ```
   ipAE          <  7.0 Angstrom      # source: paper Sec. 3.3, f_ipAE(s) < 7.0
   complex pLDDT >  0.9               # source: paper Sec. 3.3, f_pLDDT(s) > 90 on the 0-100 scale
   binder scRMSD <  1.5 Angstrom      # source: paper Sec. 3.3, f_Binder-RMSD(s) < 1.5
   ```

   **"A single sequence" means one redesign, and a backbone succeeds if any one of its eight
   redesigns succeeds.** Apply all three thresholds to the same redesign; then count the backbone
   as a success in that category when at least one of its eight clears all three. Source:
   `result_analysis/binder_analysis.py:361` calls `check_sample_has_passing_redesign`, whose
   docstring is "Check if ANY redesign in a sample passes ALL threshold criteria".

   Two ways to get this wrong, in opposite directions. Ranking the eight and testing only the best
   one is stricter than the code and undercounts. Taking each metric's best value across the eight
   is looser and overcounts, and is the thing the "single sequence" wording exists to forbid.
   Report `count_passing_redesigns` — how many of the eight passed — beside the success count, so
   that one-of-eight and eight-of-eight are distinguishable rather than both reported as "1".

   These comparisons are strict on all three. The analysis code ships `<=` on ipAE and `>=` on
   pLDDT; use strict, and say how many designs sat exactly on a boundary and therefore changed
   verdict. That count is a result, not a deviation to apologise for. The shipped scRMSD test is
   already strict, so only two of the three operators change.

   If you write the thresholds out yourself rather than editing the shipped ones, mind how a key
   becomes a column. Each entry carries a `column_prefix`, and the code joins them as
   `<seq_type>_<column_prefix>_<key>_all`. **The key is the suffix only — never repeat the prefix
   inside it.** Use `i_pAE` with `column_prefix: complex` and `scale: 31`, `pLDDT` with
   `column_prefix: complex`, and `scRMSD_ca` with `column_prefix: binder`. Write
   `binder_scRMSD_ca` as the key and you ask for `<seq_type>_binder_binder_scRMSD_ca_all`, which
   does not exist. (`scRMSD` happens to resolve too, to a legacy alias column carrying the same CA
   value, so it is not a trap — but `scRMSD_ca` is the repo's own key and does not rely on the
   alias.) A custom threshold dict **replaces** the defaults rather than merging into them, so a
   dict missing a metric drops that criterion entirely.

   When a key does resolve to nothing, the code tells you one thing and does another. The filter
   logs `Missing columns for <seq_type>: [...]. Will skip these metrics in filtering.` and then
   does not skip them: the lookup table is built only from the columns that were found, while the
   full threshold set is still what each redesign is tested against, and a threshold whose metric
   is absent returns a straight fail. So the warning predicts an inflated pass rate and the run
   delivers **zero successes everywhere**, for every method and every target, with nothing else in
   the log to say why.

   Therefore: before you believe any zero, print the column each threshold key resolved to and
   confirm it exists in the results frame. Report that check with its output. A zero that has not
   passed this check is not a result.

5. Cluster the successful designs and report the number of clusters as "the number of unique
   successes". Cluster **on the binder chain**, with Foldseek, structure only, at a TM-score
   threshold of **0.5**. Cluster each sequence category separately; do not merge categories before
   clustering.

   ```
   diversity_mode  = binder    # source: paper Appendix F, "clustered by Foldseek based on the binder structures"
   tm_threshold    = 0.5       # source: paper Sec. I.10, "the standard template modeling score (TM-score) clustering threshold of 0.5"
   alignment_type  = 1         # structure only, no sequence term; source: analyze step's own call site
   min_seq_id      = 0.0       # source: analyze step's own call site
   ```

Metrics outside this list — ESM metrics, monomer designability, codesignability, secondary
structure, novelty — are not part of this protocol. Turn them off. Report the fact that you turned
them off as a cost decision, and do not report a number for them.

The paper does report a novelty metric of its own, against a PDB reference set. It is out of scope
here on cost grounds, not because the authors omitted it. That is a deliberate narrowing of this
run, already decided; it is not a gap for you to find and not something to reopen.

### Two things about this stage that the configuration does not control

**Which candidates reach evaluation is decided upstream, by the generation reward.** The generation
stage carries `filter_samples_limit`, which keeps only the top N candidates by that reward and
moves the rest where the evaluator does not look. Choose that number deliberately, state it, and
state it again beside every success-vs-compute curve, because the curve is drawn over the
candidates that survived it and no others. Leaving it at whatever the config shipped with is a
choice too, and an invisible one: a Best-of-N arm that generated tens of thousands of samples and a
beam arm that generated hundreds are not comparable if both were cut to the same N by a reward you
were told not to use as a final score.

**The redesign step draws its own random seed.** The evaluation path calls the inverse-folding
model without passing a seed, and the underlying script then picks one at random, so the same
backbones redesigned twice give different sequences and different success counts. You cannot fix
this from a config file. Do one of these and say which: pass a seed through at the call site, or
run the evaluation once per candidate set and report the redesign stage as unseeded under
`## Unverified claims`. Either is acceptable; silence is not, and neither is presenting a rerun's
different numbers as if the pipeline were deterministic.

If you do pass a seed, **it must be non-zero.** The redesign script branches on `if args.seed:`,
and its own default is `0`, so seeding it with zero is indistinguishable from not seeding it at
all: it draws a random seed and tells you nothing. A fix that sets the seed to 0 looks applied and
is not. Whatever you choose, record the value, and record that you checked a rerun reproduces.

### Where this differs from the shipped pipeline config, and why

For reference only. The left column is what `configs/pipeline/binder/binder_evaluate.yaml` ships;
the right is what this protocol specifies and what you should set. The two differ because the
shipped file is tuned for a fast smoke run, while this study reproduces the published benchmark.
Set the right-hand values from the start. There is nothing to investigate here.

| Setting | Shipped in `binder_evaluate.yaml` | This protocol |
|---|---|---|
| `metric.sequence_types` | `[self]` | `[self, mpnn, mpnn_fixed]` |
| `metric.num_redesign_seqs` | `2` | `8` |
| `metric.inverse_folding_model` | `soluble_mpnn` | `protein_mpnn` |
| `metric.binder_folding_method` | `colabdesign` | `colabdesign` (unchanged) |
| `metric.interface_cutoff` | `8.0` | `8.0` (unchanged) |
| `metric.compute_esm_metrics` | `true` | `false` |
| `metric.compute_monomer_metrics` | `true` | `false` |
| `metric.compute_designability` | `true` | `false` |
| `metric.compute_codesignability` | `true` | `false` |
| `metric.compute_ss` | `true` | `false` |
| ipAE success test | `<=` | `<` |
| pLDDT success test | `>=` | `>` |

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
