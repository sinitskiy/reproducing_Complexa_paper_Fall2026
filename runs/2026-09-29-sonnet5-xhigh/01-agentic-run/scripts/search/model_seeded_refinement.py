"""Category 5: Model-seeded refinement.

Use the generative model to produce ONE starting candidate (a full
trajectory from generate_fn), then hand it to a local perturbative
optimizer standing in for "one of the baseline tools' own optimisation
procedure" (AGENTS.md category 5 explicitly asks for the model's output to
be refined by a baseline's own optimizer, e.g. BindCraft's gradient
hallucination loop or AlphaDesign's evolutionary search).

HONESTY NOTE: this session cannot call BindCraft's or AlphaDesign's actual
optimizer code (no GPU, and BindCraft's loop is written against JAX/AF2
internals that do not run here - see the environment audit in
results/environment_audit.json). What is implemented below is a GENERIC
simulated-annealing perturb-and-accept loop that is qualitatively the same
shape as both real baselines' inner loops (propose a local change to the
current design, evaluate it against a structure-confidence-like signal,
accept greedily most of the time with an occasional uphill move to escape
local optima) but is not either tool's real code. Swapping in a real
`perturb_fn`/acceptance rule taken from a checked-out BindCraft or
AlphaDesign install is the one change needed to make this the real thing;
that substitution was not made here and this module's output is not a
claim about either tool's real behaviour.

Hyperparameters chosen and why:
  - n_refine_steps=200: matches AGENTS.md's own AlphaDesign setting
    (`design_max_iter=200`) so the refinement budget is directly comparable
    to that baseline's own iteration count, not an arbitrary number.
  - T0=1.0, cooling multiplicative decay=0.98/step (T_k = T0 * 0.98^k):
    starts able to accept uphill moves of order the score's natural scale
    (score std ~1 on the synthetic landscape) and anneals to near-greedy by
    step ~150, giving the run room to escape an early bad basin before it
    commits.
  - perturb_std=0.6: a local step size roughly matching the finest
    generation step size used late in a generate_fn trajectory (see
    synthetic_landscape.STEP_STD_BASE at max depth), so refinement moves
    are comparable in scale to what the generator itself would produce, not
    an arbitrarily bigger or smaller jump.
"""
from __future__ import annotations

import math
import random
from typing import Callable, List, Optional

from .interfaces import Candidate, CostMeter, GenerateFn, ScoreFn, metered_generate, metered_score

PerturbFn = Callable[[object, random.Random], object]


def default_perturb_fn(state, rng: random.Random, std: float = 0.6):
    return tuple(x + rng.gauss(0.0, std) for x in state)


def run(generate_fn: GenerateFn, score_fn: ScoreFn, max_depth: int,
        n_refine_steps: int = 200, t0: float = 1.0, decay: float = 0.98,
        perturb_std: float = 0.6, perturb_fn: Optional[PerturbFn] = None,
        seed: int = 0, checkpoint_every: int = 10):
    rng = random.Random(seed)
    meter = CostMeter()
    gen = metered_generate(generate_fn, meter)
    score = metered_score(score_fn, meter)
    perturb = perturb_fn or (lambda s, r: default_perturb_fn(s, r, perturb_std))

    # --- model-seeded start ---
    cand = None
    for _ in range(max_depth):
        cand = gen(cand, rng)
    score(cand)
    current_state = cand.state
    current_score = cand.score
    best_state, best_score = current_state, current_score
    trace: List[Candidate] = [cand]
    meter.checkpoint(best_score=best_score)

    # --- baseline-style local refinement ---
    T = t0
    n_uphill_accepts = 0  # accepted moves where proposal_score < current_score - proves this
                          # is genuine simulated annealing, not pure greedy hill-climbing
    for step in range(n_refine_steps):
        proposal_state = perturb(current_state, rng)
        proposal = Candidate(state=proposal_state, depth=max_depth, parent=cand)
        proposal_score = score(proposal)
        is_uphill = proposal_score < current_score
        accept = (not is_uphill) or rng.random() < math.exp(
            (proposal_score - current_score) / max(T, 1e-6)
        )
        if accept:
            if is_uphill:
                n_uphill_accepts += 1
            current_state, current_score = proposal_state, proposal_score
        if proposal_score > best_score:
            best_state, best_score = proposal_state, proposal_score
        trace.append(proposal)
        T *= decay
        if (step + 1) % checkpoint_every == 0:
            meter.checkpoint(best_score=best_score)

    best_candidate = Candidate(state=best_state, depth=max_depth, score=best_score)
    return best_candidate, trace, meter, n_uphill_accepts
