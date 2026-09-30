# Proteina-Complexa search hyperparameters

All four search-strategy configs in `search_configs/` are real overlays on top of
`configs/pipeline/binder/binder_generate.yaml` (Proteina-Complexa @ commit `33b76585`) — every
field name below was verified by reading the real search modules
(`src/proteinfoundation/search/{best_of_n_search,beam_search,fk_steering,mcts_search}.py`), not
guessed. `reward_model.reward_models.af2folding.reward_weights.i_pae: -1.0` (already the repo's
own default) is exactly AGENTS.md's required reward signal — the negative sign makes it a reward
to *maximize*, i.e. minimizing ipAE, computed by `AF2RewardModel` with `use_initial_guess: True`
and `use_multimer: True`, matching the shared evaluation pipeline's own AF2 configuration.

## Compute-matching principle

AGENTS.md asks us to choose our own hyperparameters and explain them, and separately asks for a
success-vs-compute curve so methods can be compared "at any point along that curve." Rather than
picking an arbitrary population size per method, every method here is configured to spend roughly
the same number of denoiser forward-passes for one generation call on one target, so a
side-by-side comparison at matched compute is possible without having to renormalize after the
fact:

  - **Independent sampling** (`best_of_n`): `replicas: 32` → 32 independent full trajectories.
  - **Beam search**: `n_branch: 4`, `beam_width: 8` over `step_checkpoints: [0,100,200,300,400]`
    (4 checkpoints after the initial one) → 8 beams × 4 branches × 4 checkpoint-expansions ≈ same
    order of total partial trajectories as 32 independent samples, but concentrated by pruning.
  - **Steered resampling** (`fk_steering`): same `n_branch: 4`, `beam_width: 8` — the only change
    from beam search is *how* the width-8 population is chosen at each checkpoint (multinomial
    resampling by reward via `temperature`, not a hard top-k cutoff), isolating search *rule* as
    the variable instead of confounding it with a different budget.
  - **Tree search** (`mcts`): `n_simulations: 32` — one simulation per unit of the same 32-sample
    budget used by independent sampling, so UCB's explore/exploit allocation is the only thing
    being tested, not a bigger budget.
  - **Model-seeded refinement**: 1 Proteina sample (`best_of_n.replicas: 1`, i.e. no search stage
    of its own) + a full BindCraft-equivalent 4-stage ColabDesign refinement pass. This is
    deliberately *not* compute-matched to the other four on the generation side — its cost lives
    almost entirely in the refinement stage instead, which is exactly the point of the category
    (spend compute on refining one seed rather than generating/searching over many).

These are starting points, not claims of optimality — `orchestration/run_experiment.py` logs real
GPU-hours per job (see `evaluation/compute_tracking.py`), so if one method's per-job cost turns out
very different in practice once actually run, the budgets above should be revisited using the
logged numbers rather than the estimate here.

## Why these specific values (not the repo's own defaults)

The repo's shipped `binder_generate.yaml` defaults are modest (`best_of_n.replicas: 2`,
`beam_search`/`fk_steering` at `n_branch: 4, beam_width: 4`, `mcts.n_simulations: 20`) — sized for
quick iteration/debugging, not a real comparison. We scale independent sampling and MCTS up to 32
(a round number giving each method a comparable total-samples budget) and widen beam/FK search to
`beam_width: 8` to keep it in the same order of magnitude, while leaving `n_branch: 4` (branches
per beam member per step) at the repo's default since AGENTS.md doesn't ask us to justify every
single sub-parameter and this one controls exploration breadth per member rather than overall
budget.

`fk_steering.temperature: 0.1` is left at the repo default — it controls how sharply resampling
favors high-reward particles (lower = closer to hard top-k / beam search, higher = closer to
uniform resampling); 0.1 is a reasonably sharp default that still differs meaningfully from beam
search's hard cutoff, which is the point of testing it as a separate category.

`mcts.exploration_constant: 1.414` (≈√2, the classic UCB1 constant) and `exploration_prob: 0.1`
are left at conservative defaults rather than tuned, since AGENTS.md doesn't ask for an ablation
over UCB constants and this is already a reasonable, well-known default for balancing
explore/exploit.

## Reward oracle cost caveat

`fk_steering.py`'s own comments document that Feynman-Kac steering costs roughly `2N×` wall-clock
for `N` particles (one reward-model forward pass per particle per checkpoint, plus the generation
step itself). Beam search and MCTS pay a similar per-checkpoint reward-oracle cost. This is why
compute is tracked in real GPU-hours (`evaluation/compute_tracking.py`) rather than assumed equal
across methods just because sample counts are matched — the success-vs-compute curve is what
actually settles whether steered resampling's extra reward-oracle overhead is worth it versus
beam search's cheaper hard cutoff, for a given target.
