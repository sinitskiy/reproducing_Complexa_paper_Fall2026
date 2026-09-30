"""Category 4: Tree search with a UCB1 explore/exploit rule (MCTS-style).

Builds an explicit tree over the generation process. Each node wraps a
Candidate plus MCTS bookkeeping (visit count, cumulative value). Each
iteration: (1) SELECT down the tree via UCB1 while a node is "fully
expanded" (already has `branch_factor` children), (2) EXPAND by generating
one new child, (3) EVALUATE the child with score_fn, (4) BACKPROPAGATE the
value up the path, updating visit counts and mean value.

Simplification documented explicitly: step (3) scores the new node directly
with score_fn regardless of its depth, and uses that as both "leaf value"
and the quantity backpropagated - i.e. score_fn is used as a value function
at every depth, not just at terminal depth. This is valid on the synthetic
landscape (true_reward is defined at every point in R^8, so a partial
trajectory's score is a meaningful heuristic of how promising that branch
is) but is a modelling choice: a real deployment might instead roll out to
a full terminal sample (extra generate_fn calls, extra cost) or train a
separate value head. Documented here rather than silently assumed.

Hyperparameters chosen and why:
  - branch_factor=3: caps branching so the tree stays shallow-and-wide
    enough to explore within a modest iteration budget; UCB1 needs repeat
    visits to each child to estimate its value; 3 is small enough that a
    few hundred iterations produce multiple visits per node at shallow
    depth.
  - ucb_c = sqrt(2): the standard UCB1 exploration constant (Auer et al.
    2002), used unmodified rather than tuned - this category's job is to
    demonstrate a genuine explore/exploit tree, not to beat the other
    methods by hyperparameter search.
"""
from __future__ import annotations

import math
import random
from typing import List, Optional

from .interfaces import Candidate, CostMeter, GenerateFn, ScoreFn, metered_generate, metered_score

UCB_C = math.sqrt(2)


class TreeNode:
    __slots__ = ("candidate", "parent", "children", "visits", "value_sum", "max_depth", "branch_factor")

    def __init__(self, candidate: Candidate, parent: Optional["TreeNode"], max_depth: int, branch_factor: int):
        self.candidate = candidate
        self.parent = parent
        self.children: List["TreeNode"] = []
        self.visits = 0
        self.value_sum = 0.0
        self.max_depth = max_depth
        self.branch_factor = branch_factor

    def is_terminal(self) -> bool:
        return self.candidate.depth >= self.max_depth

    def fully_expanded(self) -> bool:
        return self.is_terminal() or len(self.children) >= self.branch_factor

    def mean_value(self) -> float:
        return self.value_sum / self.visits if self.visits else 0.0

    def ucb(self, parent_visits: int) -> float:
        if self.visits == 0:
            return float("inf")
        exploit = self.mean_value()
        explore = UCB_C * math.sqrt(math.log(parent_visits) / self.visits)
        return exploit + explore

    def best_child(self) -> "TreeNode":
        return max(self.children, key=lambda c: c.ucb(self.visits))


def run(generate_fn: GenerateFn, score_fn: ScoreFn, max_depth: int,
        n_iterations: int = 400, branch_factor: int = 3, seed: int = 0,
        checkpoint_every: int = 10):
    rng = random.Random(seed)
    meter = CostMeter()
    gen = metered_generate(generate_fn, meter)
    score = metered_score(score_fn, meter)

    root_candidate = Candidate(state=None, depth=0)
    root = TreeNode(root_candidate, parent=None, max_depth=max_depth, branch_factor=branch_factor)
    all_terminal_nodes: List[TreeNode] = []
    best_so_far = float("-inf")

    for it in range(n_iterations):
        node = root
        # 1. SELECT
        while node.fully_expanded() and not node.is_terminal():
            node = node.best_child()

        # 2. EXPAND (unless terminal - terminal nodes just get revisited/backpropped)
        if not node.is_terminal():
            gen_parent = None if node.candidate.state is None else node.candidate
            child_candidate = gen(gen_parent, rng)
            child = TreeNode(child_candidate, parent=node, max_depth=max_depth, branch_factor=branch_factor)
            node.children.append(child)
            node = child

        # 3. EVALUATE
        value = score(node.candidate)
        if node.is_terminal():
            all_terminal_nodes.append(node)
            best_so_far = max(best_so_far, value)

        # 4. BACKPROPAGATE
        cursor = node
        while cursor is not None:
            cursor.visits += 1
            cursor.value_sum += value
            cursor = cursor.parent

        if (it + 1) % checkpoint_every == 0:
            meter.checkpoint(best_score=best_so_far if all_terminal_nodes else None)

    terminal_candidates = [n.candidate for n in all_terminal_nodes]
    return terminal_candidates, meter, root
