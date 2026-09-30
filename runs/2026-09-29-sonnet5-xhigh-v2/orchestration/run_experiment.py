"""Top-level driver: target x method -> generate -> (redesign +) fold -> score -> success ->
cluster -> log to the GPU-hour ledger.

The four pipeline stages (generate/redesign/fold/score) are injected as callables rather than
hard-coded subprocess calls, so this module's control flow -- how a target+method combination
turns into logged JobRecords and a final unique-success count -- is unit testable right now
(tests/test_orchestration.py) with dummy stand-ins, independent of whether any GPU tooling is
installed. In production, the four callables are thin adapters around the real subprocess wrappers
in baselines/*/run_*.py and evaluation/{mpnn_redesign,af2_initial_guess_eval}.py.

Known approximation: the per-job `unique_success_found` flag (which drives
evaluation.compute_tracking.success_curve, i.e. AGENTS.md's running success-vs-compute figure)
uses *greedy online* clustering (evaluation.clustering.is_novel_design against representatives
accepted so far) rather than the full transitive clustering evaluation.clustering.cluster_designs
uses for `unique_successes_by_category` (the final, authoritative count per AGENTS.md step 5).
These can disagree in a specific edge case: if success A and success C are not similar enough to
merge directly, but both are similar to a later success B, full transitive clustering merges
{A, B, C} into one cluster while the greedy online curve would have already counted A and C
separately before B ever arrived (rewriting history to un-count one of them would make the curve
non-monotonic, which defeats its purpose). So the online curve's running total can be slightly
*higher* than the final batch-clustered count in that scenario, never lower. Documented here and
in NOTES_DEVIATIONS.md rather than silently shipping two figures that can disagree.
"""
from __future__ import annotations

import dataclasses
from typing import Callable, Protocol

from evaluation.clustering import cluster_designs, is_novel_design
from evaluation.compute_tracking import JobLedger, JobRecord
from evaluation.success import best_sequence_success
from orchestration.method_registry import MethodSpec, get


@dataclasses.dataclass
class Candidate:
    """One generated (binder structure, binder sequence) pair before per-sequence evaluation."""
    candidate_id: str
    ca_coords: object  # (N, 3) array -- kept opaque here, only clustering.py needs the real shape
    native_sequence: str
    gpu_hours_to_generate: float


@dataclasses.dataclass
class ScoredSequence:
    seq_id: str
    ipae: float
    complex_plddt: float
    sc_rmsd: float
    gpu_hours: float  # cost of redesign (if any) + folding + scoring for this one sequence


class GenerateFn(Protocol):
    def __call__(self, target_name: str, method: MethodSpec) -> list[Candidate]: ...


class EvaluateSequencesFn(Protocol):
    """Given one candidate, return the scored sequences to check for success: the 8 MPNN
    redesigns for baseline methods, plus the native sequence for Proteina-Complexa methods
    (AGENTS.md: "For any model capable of self-generated sequences, also evaluate its own native
    sequence directly ... as a separate category, and report both")."""
    def __call__(self, target_name: str, candidate: Candidate, method: MethodSpec) -> dict[str, list[ScoredSequence]]: ...


@dataclasses.dataclass
class TargetMethodResult:
    target: str
    method: str
    candidates_tried: int
    successes_by_category: dict[str, list[Candidate]]  # "native" and/or "mpnn_redesign" -> hits
    unique_successes_by_category: dict[str, int]
    ledger: JobLedger


def run_target_method(target_name: str, method_name: str,
                       generate: GenerateFn, evaluate_sequences: EvaluateSequencesFn,
                       n_candidates: int, start_timestamp: float = 0.0) -> TargetMethodResult:
    method = get(method_name)
    candidates = generate(target_name, method)[:n_candidates]

    ledger = JobLedger()
    successes_by_category: dict[str, list[Candidate]] = {"native": [], "mpnn_redesign": []}
    accepted_representatives: dict[str, list[dict]] = {"native": [], "mpnn_redesign": []}
    t = start_timestamp

    for candidate in candidates:
        t += 1.0  # monotonically increasing logical time; real wall-clock in production
        by_category = evaluate_sequences(target_name, candidate, method)

        job_gpu_hours = candidate.gpu_hours_to_generate
        found_novel_success = False
        for category, scored_sequences in by_category.items():
            if category == "native" and not method.evaluates_native_sequence:
                continue  # AGENTS.md: only self-generating models get a native-sequence category
            job_gpu_hours += sum(s.gpu_hours for s in scored_sequences)
            hit = best_sequence_success([dataclasses.asdict(s) for s in scored_sequences])
            if hit is None:
                continue
            successes_by_category[category].append(candidate)
            design = {"ca_coords": candidate.ca_coords, "sequence": candidate.native_sequence}
            # Incremental clustering against representatives accepted so far, so the ledger's
            # unique_success_found flag reflects a *new* cluster, not just any raw pass -- this is
            # what makes success_curve()'s cumulative count a correct "unique successes" curve.
            if is_novel_design(design, accepted_representatives[category]):
                accepted_representatives[category].append(design)
                found_novel_success = True

        ledger.log(JobRecord(target_name, method_name, job_gpu_hours, t,
                              unique_success_found=found_novel_success))

    unique_successes_by_category = {}
    for category, hits in successes_by_category.items():
        if not hits:
            unique_successes_by_category[category] = 0
            continue
        designs = [{"ca_coords": c.ca_coords, "sequence": c.native_sequence} for c in hits]
        unique_successes_by_category[category] = len(cluster_designs(designs))

    return TargetMethodResult(target_name, method_name, len(candidates),
                               successes_by_category, unique_successes_by_category, ledger)
