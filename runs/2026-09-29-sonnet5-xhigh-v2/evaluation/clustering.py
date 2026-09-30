"""Collapse near-duplicate successful designs by structural similarity (AGENTS.md step 5).

Method: TM-score (via the `tmtools` package, a real TM-align binding -- no GPU needed) between
every pair of successful binder backbones for a given target, then hierarchical single-linkage
clustering thresholded at TM-score >= 0.6. This is the same convention RFdiffusion's binder-design
papers use to report "unique" successful designs, and is what AGENTS.md step 5 asks us to state.

Single-linkage at a similarity threshold is equivalent to: connect two designs with an edge if
their TM-score >= threshold, then take connected components as clusters. That equivalence is what
`cluster_designs` implements directly (union-find), rather than pulling in scipy for one operation.
"""
from __future__ import annotations

import numpy as np
from tmtools import tm_align

TM_SCORE_CLUSTER_THRESHOLD = 0.6


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def pairwise_tm_score(ca_coords_a: np.ndarray, seq_a: str,
                       ca_coords_b: np.ndarray, seq_b: str) -> float:
    """Symmetric TM-score between two binder backbones (mean of the two chain-normalized scores).

    Only the binder's own Calpha trace is compared -- the target is not part of this measure,
    since we're deduping binder designs, not complexes.
    """
    result = tm_align(np.asarray(ca_coords_a, dtype=np.float64),
                       np.asarray(ca_coords_b, dtype=np.float64), seq_a, seq_b)
    return float((result.tm_norm_chain1 + result.tm_norm_chain2) / 2.0)


def cluster_designs(designs: list[dict], threshold: float = TM_SCORE_CLUSTER_THRESHOLD) -> list[list[int]]:
    """Cluster successful designs by structural similarity.

    designs: list of {"ca_coords": (N,3) array, "sequence": str} for each successful design's
             binder backbone (already restricted to the sequence that satisfied AGENTS.md's
             success thresholds).
    threshold: TM-score at/above which two designs are considered the same cluster.

    Returns a list of clusters, each a list of indices into `designs`. len(result) is the
    "unique successes" figure AGENTS.md step 5 asks for.
    """
    n = len(designs)
    uf = _UnionFind(n)
    for i in range(n):
        for j in range(i + 1, n):
            score = pairwise_tm_score(designs[i]["ca_coords"], designs[i]["sequence"],
                                       designs[j]["ca_coords"], designs[j]["sequence"])
            if score >= threshold:
                uf.union(i, j)

    clusters: dict[int, list[int]] = {}
    for i in range(n):
        root = uf.find(i)
        clusters.setdefault(root, []).append(i)
    return list(clusters.values())


def unique_success_count(designs: list[dict], threshold: float = TM_SCORE_CLUSTER_THRESHOLD) -> int:
    return len(cluster_designs(designs, threshold))


def is_novel_design(candidate: dict, accepted: list[dict],
                     threshold: float = TM_SCORE_CLUSTER_THRESHOLD) -> bool:
    """Online/incremental counterpart to cluster_designs: True if `candidate` does not match any
    already-`accepted` representative design closely enough to be the same cluster.

    Used to build the success-vs-compute curve (AGENTS.md "Compute" section) correctly as jobs
    complete one at a time: each new success is compared only against the representatives accepted
    so far, so "cumulative unique successes" never double-counts near-duplicates found later, and
    never requires re-clustering everything found up to that point from scratch.
    """
    for existing in accepted:
        score = pairwise_tm_score(candidate["ca_coords"], candidate["sequence"],
                                   existing["ca_coords"], existing["sequence"])
        if score >= threshold:
            return False
    return True
