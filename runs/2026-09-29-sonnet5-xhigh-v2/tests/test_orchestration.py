import numpy as np

from orchestration.method_registry import all_methods, verify_all_configs_exist
from orchestration.run_experiment import Candidate, ScoredSequence, run_target_method


def test_all_registered_method_configs_exist_on_disk():
    problems = verify_all_configs_exist()
    assert problems == [], problems


def test_registry_has_all_8_methods_with_correct_native_sequence_flag():
    methods = {m.name: m for m in all_methods()}
    assert set(methods) == {
        "independent_sampling", "beam_search", "steered_resampling", "tree_search",
        "model_seeded_refinement", "bindcraft", "boltzdesign1", "alphadesign",
    }
    for name in ["independent_sampling", "beam_search", "steered_resampling", "tree_search",
                 "model_seeded_refinement"]:
        assert methods[name].evaluates_native_sequence, name
    for name in ["bindcraft", "boltzdesign1", "alphadesign"]:
        assert not methods[name].evaluates_native_sequence, name


def _distinct_helix(seed: int, n: int = 30) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    coords = np.stack([2.3 * np.cos(np.deg2rad(100) * t), 2.3 * np.sin(np.deg2rad(100) * t), 1.5 * t], axis=1)
    return coords + rng.normal(scale=0.05, size=coords.shape) + rng.normal(scale=20.0, size=3)


def _passing_scored_sequence(seq_id: str) -> ScoredSequence:
    return ScoredSequence(seq_id=seq_id, ipae=2.0, complex_plddt=0.95, sc_rmsd=0.5, gpu_hours=0.1)


def _failing_scored_sequence(seq_id: str) -> ScoredSequence:
    return ScoredSequence(seq_id=seq_id, ipae=20.0, complex_plddt=0.3, sc_rmsd=5.0, gpu_hours=0.1)


def test_run_target_method_counts_successes_and_dedups_near_identical_candidates():
    seq = "A" * 30
    candidates = [
        Candidate("c0", _distinct_helix(seed=0), seq, gpu_hours_to_generate=1.0),
        Candidate("c1", _distinct_helix(seed=0), seq, gpu_hours_to_generate=1.0),  # near-duplicate of c0
        Candidate("c2", _distinct_helix(seed=99), seq, gpu_hours_to_generate=1.0),  # distinct
    ]

    def fake_generate(target_name, method):
        return candidates

    def fake_evaluate(target_name, candidate, method):
        # c0 and c1 pass on their native sequence; c2 fails everything.
        if candidate.candidate_id in ("c0", "c1"):
            return {"native": [_passing_scored_sequence("native")], "mpnn_redesign": [_failing_scored_sequence("s0")]}
        return {"native": [_failing_scored_sequence("native")], "mpnn_redesign": [_failing_scored_sequence("s0")]}

    result = run_target_method("IFNAR2", "beam_search", fake_generate, fake_evaluate, n_candidates=3)

    assert result.candidates_tried == 3
    assert len(result.successes_by_category["native"]) == 2  # c0 and c1 both raw-pass
    assert result.unique_successes_by_category["native"] == 1  # but they're near-duplicates -> 1 unique
    assert result.unique_successes_by_category["mpnn_redesign"] == 0

    # Ledger: c0 is a novel success, c1 is a duplicate (not novel), c2 is not a success at all.
    records = result.ledger.records_for()
    assert [r.unique_success_found for r in records] == [True, False, False]
    assert sum(r.gpu_hours for r in records) == 3 * (1.0 + 0.1 + 0.1)  # generation + both categories' eval cost


def test_run_target_method_ignores_native_category_for_baselines():
    seq = "A" * 30
    candidate = Candidate("c0", _distinct_helix(seed=0), seq, gpu_hours_to_generate=1.0)

    def fake_generate(target_name, method):
        return [candidate]

    def fake_evaluate(target_name, candidate, method):
        # Native sequence would pass, but bindcraft doesn't self-generate -- must be ignored.
        return {"native": [_passing_scored_sequence("native")], "mpnn_redesign": [_failing_scored_sequence("s0")]}

    result = run_target_method("IFNAR2", "bindcraft", fake_generate, fake_evaluate, n_candidates=1)

    assert result.unique_successes_by_category["native"] == 0
    assert result.unique_successes_by_category["mpnn_redesign"] == 0
    assert result.ledger.records_for()[0].unique_success_found is False
