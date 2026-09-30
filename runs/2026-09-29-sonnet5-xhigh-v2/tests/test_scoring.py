import numpy as np
import pytest

from evaluation.scoring import (
    complex_plddt,
    interface_pae,
    normalize_plddt_0_1,
    score_candidate,
    self_consistency_rmsd,
)


def test_normalize_plddt_handles_0_100_scale():
    assert normalize_plddt_0_1([90.0, 100.0, 50.0]) == pytest.approx([0.9, 1.0, 0.5])


def test_normalize_plddt_leaves_0_1_scale_alone():
    assert normalize_plddt_0_1([0.9, 1.0, 0.5]) == pytest.approx([0.9, 1.0, 0.5])


def test_complex_plddt_mean_and_normalization():
    assert complex_plddt([80.0, 100.0]) == pytest.approx(0.9)


def test_interface_pae_averages_both_cross_chain_blocks():
    # 2 binder residues, 2 target residues. Cross blocks are the off-diagonal 2x2 corners.
    pae = np.array([
        [0.0, 0.0, 10.0, 20.0],
        [0.0, 0.0, 30.0, 40.0],
        [10.0, 30.0, 0.0, 0.0],
        [20.0, 40.0, 0.0, 0.0],
    ])
    # binder->target block = [10,20,30,40], target->binder block = [10,30,20,40] (transpose)
    assert interface_pae(pae, binder_len=2) == pytest.approx(25.0)


def test_interface_pae_rejects_invalid_binder_len():
    pae = np.zeros((4, 4))
    with pytest.raises(ValueError):
        interface_pae(pae, binder_len=0)
    with pytest.raises(ValueError):
        interface_pae(pae, binder_len=4)


def test_self_consistency_rmsd_zero_for_identical_structure():
    coords = np.random.default_rng(0).normal(size=(30, 3))
    assert self_consistency_rmsd(coords, coords.copy()) == pytest.approx(0.0, abs=1e-8)


def test_self_consistency_rmsd_invariant_to_rigid_transform():
    rng = np.random.default_rng(1)
    coords = rng.normal(size=(30, 3))
    theta = 0.7
    rot = np.array([
        [np.cos(theta), -np.sin(theta), 0],
        [np.sin(theta), np.cos(theta), 0],
        [0, 0, 1],
    ])
    transformed = coords @ rot.T + np.array([5.0, -3.0, 2.0])
    assert self_consistency_rmsd(coords, transformed) == pytest.approx(0.0, abs=1e-6)


def test_self_consistency_rmsd_nonzero_for_perturbed_structure():
    rng = np.random.default_rng(2)
    coords = rng.normal(size=(30, 3))
    perturbed = coords + rng.normal(scale=2.0, size=coords.shape)
    assert self_consistency_rmsd(coords, perturbed) > 1.0


def test_score_candidate_bundles_all_three_metrics():
    rng = np.random.default_rng(3)
    binder_len = 5
    total_len = 8
    plddt = rng.uniform(80, 100, size=total_len)
    pae = rng.uniform(0, 5, size=(total_len, total_len))
    designed = rng.normal(size=(binder_len, 3))
    refolded = designed + rng.normal(scale=0.1, size=(binder_len, 3))
    scores = score_candidate(plddt, pae, binder_len, designed, refolded)
    assert set(scores) == {"ipae", "complex_plddt", "sc_rmsd"}
    assert 0.0 <= scores["complex_plddt"] <= 1.0
    assert scores["ipae"] >= 0.0
    assert scores["sc_rmsd"] >= 0.0
