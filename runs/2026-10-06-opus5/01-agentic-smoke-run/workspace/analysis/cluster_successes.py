#!/usr/bin/env python3
"""Collapse near-duplicate successful designs by structural similarity.

Method (chosen by me; the brief requires only that the method and threshold be
stated): pairwise binder-only CA RMSD after optimal Kabsch superposition of the
two binder chains, then single-linkage agglomeration at a fixed cutoff. Pairs of
different binder length are treated as non-matching (infinite distance), which is
correct for this task because binder length is part of the design.

Foldseek/MMseqs would be the repo's own route, but neither binary ships with the
public UV build (env/build_uv_env.sh: "Foldseek and MMseqs2 are not included in
the public build"), so this does the collapsing with numpy instead.

    python cluster_successes.py <pdb_dir> [--cutoff 2.0] [--chain B]
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

CUTOFF_A = 2.0      # source: chosen by me, no external source. 2.0 A CA-RMSD is the
                    # repo's own designability cutoff (binder_analyze.yaml comments:
                    # "Default threshold: 2.0 Angstrom"), reused here as the
                    # "same fold, same pose" radius for collapsing duplicates.
BINDER_CHAIN = "B"  # source: src/proteinfoundation/utils/colabdesign_utils.py::run_af_eval
                    # default argument binder_chain="B"


def ca_coords(path: Path, chain: str) -> np.ndarray:
    xs = []
    for line in path.read_text().splitlines():
        if line.startswith("ATOM") and line[12:16].strip() == "CA" and line[21] == chain:
            xs.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
    return np.asarray(xs, dtype=float)


def kabsch_rmsd(p: np.ndarray, q: np.ndarray) -> float:
    pc, qc = p - p.mean(0), q - q.mean(0)
    v, _, wt = np.linalg.svd(pc.T @ qc)
    d = np.sign(np.linalg.det(v @ wt))
    rot = v @ np.diag([1.0, 1.0, d]) @ wt
    diff = pc @ rot - qc
    return float(np.sqrt((diff ** 2).sum() / len(pc)))


def single_linkage(n: int, dist: dict[tuple[int, int], float], cutoff: float) -> list[list[int]]:
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for (i, j), d in dist.items():
        if d <= cutoff:
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[max(ri, rj)] = min(ri, rj)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return [sorted(v) for v in groups.values()]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    d = Path(argv[0])
    cutoff = float(argv[argv.index("--cutoff") + 1]) if "--cutoff" in argv else CUTOFF_A
    chain = argv[argv.index("--chain") + 1] if "--chain" in argv else BINDER_CHAIN
    files = sorted(d.glob("*.pdb"))
    if len(files) < 2:
        print(f"{len(files)} successful design(s) in {d}: fewer than two, so clustering "
              f"was NOT exercised. Not reporting a cluster count.")
        return 0

    coords = [ca_coords(f, chain) for f in files]
    print(f"binder chain '{chain}' CA counts: "
          + ", ".join(f"{f.name[:46]}..={len(c)}" for f, c in zip(files, coords)))
    dist: dict[tuple[int, int], float] = {}
    print(f"\npairwise binder CA-RMSD (A), Kabsch-superposed, cutoff {cutoff} A:")
    for i, j in itertools.combinations(range(len(files)), 2):
        if len(coords[i]) != len(coords[j]):
            dist[(i, j)] = float("inf")
            print(f"  {i}-{j}: inf (binder lengths differ: {len(coords[i])} vs {len(coords[j])})")
            continue
        r = kabsch_rmsd(coords[i], coords[j])
        dist[(i, j)] = r
        print(f"  {i}-{j}: {r:.3f}")

    clusters = single_linkage(len(files), dist, cutoff)
    print(f"\nclusters at {cutoff} A single-linkage: {len(clusters)}")
    for k, c in enumerate(clusters, 1):
        print(f"  cluster {k}: " + ", ".join(files[i].name for i in c))
    print(f"\nUNIQUE SUCCESSES = {len(clusters)} "
          f"(from {len(files)} successful sequences)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
