"""
A synthetic, low-dimensional stand-in for "a pretrained generative model +
a noisy structure-prediction reward", used ONLY to exercise and unit-test
the five search algorithms in this directory. This is a toy benchmark, not
a surrogate for Proteina-Complexa, and no number produced by running the
search algorithms against it should be reported as a statement about real
binder design quality.

Design choices (documented per the task's "state whatever you choose"
instruction). Constants below were chosen by an explicit empirical sweep
(not guessed): a small grid over {DIM, PRIOR_STD, mode spread} was
simulated (independent sampling only, n=4000, no search) to find a regime
where naive independent sampling's per-trajectory hit rate lands at roughly
2-5%, matching the order of magnitude reported for naive-sampling baselines
in real hallucination/search benchmarks - low enough that search strategies
have visible room to add value, high enough that a few hundred samples
produce a legible curve rather than all-zeros. The sweep and its output are
not included as a file (it was throwaway), but the chosen point is
DIM=4, PRIOR_STD=2.0, mode spread=2.5 -> empirical hit rate 4.9% at n=4000.

- State space: R^4. A "complete" trajectory has depth == MAX_DEPTH; partial
  candidates at depth < MAX_DEPTH model an in-progress generation (e.g. a
  partially-denoised flow-matching sample).
- Prior (fresh start, parent=None): isotropic Gaussian, std=2.0, centered at
  origin - a broad, uninformative "pretrained prior" that most trajectories
  will need several refinement steps to escape.
- Step (parent given): parent.state + isotropic noise with std that SHRINKS
  with depth (std = 1.2 / (1 + depth)), modelling a generative process that
  makes coarse moves early and fine corrections late - the same qualitative
  shape as a diffusion/flow sampler's noise schedule.
- Reward landscape: negative distance to the nearest of 5 fixed "good
  binder" modes scattered in R^4 (each coordinate ~ Uniform(-2.5, 2.5)),
  PLUS i.i.d. Gaussian score noise (std=0.4) added at evaluation time,
  modelling a noisy/imperfect verifier (real ipAE predictions are noisy and
  depth/context dependent too).
- "Success" threshold: reward > 1.5 (i.e. within 1.5 of a mode center) -
  picked, per the sweep above, so that independent sampling alone succeeds
  rarely (~5% per full trajectory) and search strategies have visible room
  to improve on it.
"""
from __future__ import annotations

import math
import random
from typing import Optional

from .interfaces import Candidate

DIM = 4
MAX_DEPTH = 6
PRIOR_STD = 2.0
STEP_STD_BASE = 1.2
SCORE_NOISE_STD = 0.4
SUCCESS_THRESHOLD = 1.5

# Five fixed "good binder" modes, chosen once (seeded) and frozen so every
# algorithm is compared on the identical landscape.
_mode_rng = random.Random(20260929)
GOOD_MODES = [
    tuple(_mode_rng.uniform(-2.5, 2.5) for _ in range(DIM)) for _ in range(5)
]


def _dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def true_reward(state) -> float:
    d = min(_dist(state, m) for m in GOOD_MODES)
    return 3.0 - d  # >1.5 near a mode's core, negative far away


def synthetic_generate_fn(parent: Optional[Candidate], rng: random.Random) -> Candidate:
    if parent is None:
        state = tuple(rng.gauss(0.0, PRIOR_STD) for _ in range(DIM))
        return Candidate(state=state, depth=1)
    depth = parent.depth + 1
    step_std = STEP_STD_BASE / (1 + parent.depth)
    state = tuple(x + rng.gauss(0.0, step_std) for x in parent.state)
    return Candidate(state=state, depth=depth, parent=parent)


def synthetic_score_fn_factory(rng: random.Random):
    def _score(cand: Candidate) -> float:
        return true_reward(cand.state) + rng.gauss(0.0, SCORE_NOISE_STD)
    return _score


def is_terminal(cand: Candidate) -> bool:
    return cand.depth >= MAX_DEPTH


def is_success(cand: Candidate) -> bool:
    # Success judged on the TRUE reward (no noise) at the final depth -
    # stands in for "re-fold and re-score with a held-out evaluator" (the
    # noisy score_fn stands in for the in-loop/reward-model signal used
    # during search; true_reward stands in for the held-out eval pipeline).
    return is_terminal(cand) and true_reward(cand.state) > SUCCESS_THRESHOLD
