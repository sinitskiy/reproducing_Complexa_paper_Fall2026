import numpy as np

from evaluation.clustering import cluster_designs, pairwise_tm_score, unique_success_count


def _helix_ca_trace(n: int, seed: int = 0, noise: float = 0.0) -> np.ndarray:
    """A toy alpha-helix-like CA trace (rise 1.5A, twist 100deg/residue) plus optional noise."""
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    radius = 2.3
    rise = 1.5
    twist = np.deg2rad(100)
    coords = np.stack([radius * np.cos(twist * t), radius * np.sin(twist * t), rise * t], axis=1)
    if noise:
        coords = coords + rng.normal(scale=noise, size=coords.shape)
    return coords


def _rigid_transform(coords: np.ndarray, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    theta = rng.uniform(0, 2 * np.pi)
    rot = np.array([
        [np.cos(theta), -np.sin(theta), 0],
        [np.sin(theta), np.cos(theta), 0],
        [0, 0, 1],
    ])
    shift = rng.normal(scale=10.0, size=3)
    return coords @ rot.T + shift


def test_pairwise_tm_score_high_for_near_identical_structures():
    # NOTE: TM-score's length-dependent d0 normalization is much less forgiving for very short
    # chains, so this uses a longer toy helix (40 residues) to get a clean, realistic margin
    # rather than tuning the threshold to an artifact of a too-short synthetic test structure.
    base = _helix_ca_trace(40, seed=0)
    near_dup = _rigid_transform(_helix_ca_trace(40, seed=0, noise=0.1), seed=1)
    seq = "A" * 40
    score = pairwise_tm_score(base, seq, near_dup, seq)
    assert score > 0.9


def test_pairwise_tm_score_low_for_dissimilar_structures():
    rng = np.random.default_rng(42)
    struct_a = _helix_ca_trace(20, seed=0)
    struct_b = rng.normal(scale=15.0, size=(20, 3))  # unstructured random cloud
    seq = "A" * 20
    score = pairwise_tm_score(struct_a, seq, struct_b, seq)
    assert score < 0.6


def test_cluster_designs_groups_near_duplicates_and_separates_distinct():
    seq = "A" * 40
    base = _helix_ca_trace(40, seed=0)
    designs = [
        {"ca_coords": base, "sequence": seq},
        {"ca_coords": _rigid_transform(_helix_ca_trace(40, seed=0, noise=0.1), seed=1), "sequence": seq},
        {"ca_coords": _rigid_transform(_helix_ca_trace(40, seed=0, noise=0.1), seed=2), "sequence": seq},
        {"ca_coords": np.random.default_rng(99).normal(scale=15.0, size=(40, 3)), "sequence": seq},
    ]
    clusters = cluster_designs(designs, threshold=0.6)
    sizes = sorted(len(c) for c in clusters)
    assert sizes == [1, 3]  # the 3 near-duplicate helices collapse into one cluster
    assert unique_success_count(designs, threshold=0.6) == 2
