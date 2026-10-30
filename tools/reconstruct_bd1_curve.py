#!/usr/bin/env python3
"""Reconstruct BoltzDesign1's success-vs-GPU-hours curve on TrkA from committed files.

Why this is possible without a rerun
------------------------------------
`tools/baselines/runs/20_run_baseline.sbatch` parks each invocation's output as
`design_$(printf '%02d' "$ATTEMPT")` (line 221), so a design's number *is* its
invocation number, and invocation order is time order. The ledger gives the total,
and the scored output gives which designs survived the collapse. Multiplying out
places every unique success on the GPU-hour axis.

What it assumes, and what it does not
-------------------------------------
Assumes invocations take roughly equal time. They do not exactly: the script's own
measurement note records 543-662 s per design. `sensitivity()` therefore reads the
curve at both ends of that interval as well as at the mean, and the answer this is
used for does not change across it.

Does NOT assume anything about *which* designs succeeded — that is read from the
cluster membership in `analysis/Analysis_of_AI_results.md`, which came from
`unique_successes.csv` files in the repo.

This is a reconstruction, not a measurement. The per-invocation timestamps exist —
`20_run_baseline.sbatch` writes `STAGE_TS CALL_start n=<n> ... <utc>` on every
iteration — but the `.out` logs were never committed. If those logs still exist on
the cluster, running this against them replaces the uniform-rate assumption with
measured positions, and that is strictly better.

Usage:  python reconstruct_bd1_curve.py
"""
from __future__ import annotations

# ---- inputs, each with the file it was read from -------------------------------

# runs/2026-10-14-baselines/results/TrkA/boltzdesign1/spend.txt
ELAPSED_S = 10201          # elapsed_seconds
N_DESIGNS = 16             # designs_parked  (invocations 17; the 17th was cut by B_max)
GPU_HOURS = 2.8336         # gpu_hours, single H200, single-tenant

# 20_run_baseline.sbatch, measurement note above the repeat loop
PER_CALL_OBSERVED = (543.0, 662.0)

# analysis/Analysis_of_AI_results.md, read from unique_successes.csv files
CLUSTERS = {
    "mpnn": [["design_02"],
             ["design_12"],
             ["design_01", "design_03", "design_04", "design_14", "design_15"]],
    "self": [["design_01", "design_03", "design_04", "design_05"]],
}

# runs/2026-10-14-baselines/analysis/TrkA_arms.csv — week-4 run, measured GPU-hours.
# (name, unique_mpnn, gpu_h_mpnn, unique_self, gpu_h_self)
SEARCH_ARM = [
    ("1 independent sampling",   8, 0.7634, 3, 0.7636),
    ("2 beam search",            5, 0.7105, 6, 0.7106),
    ("3 steered resampling (FK)", 8, 0.9443, 7, 0.9445),
    ("4 tree search (MCTS)",     6, 0.9041, 6, 0.9042),
    ("5 model-seeded refinement", 8, 0.9610, 5, 0.9611),
]

PER_CALL_MEAN = ELAPSED_S / N_DESIGNS


def _design_index(name: str) -> int:
    return int(name.split("_")[1])


def first_appearance() -> dict[str, list[int]]:
    """Invocation number at which each cluster first appears, ascending."""
    return {cat: sorted(min(_design_index(m) for m in cluster) for cluster in clusters)
            for cat, clusters in CLUSTERS.items()}


def unique_at(category: str, gpu_hours: float, per_call_s: float = PER_CALL_MEAN) -> int:
    """Unique successes on record once `gpu_hours` have been spent."""
    calls_done = gpu_hours * 3600.0 / per_call_s
    return sum(1 for n in first_appearance()[category] if n <= calls_done)


def checkpoints(b_max_gpu_hours: float = 3.0,
                fractions=(1 / 16, 1 / 8, 1 / 4, 1 / 2, 1.0)) -> list[dict]:
    """The EVALUATION_PROTOCOL.md section 2.4 grid."""
    return [{"fraction": f,
             "gpu_hours": round(f * b_max_gpu_hours, 4),
             "mpnn": unique_at("mpnn", f * b_max_gpu_hours),
             "self": unique_at("self", f * b_max_gpu_hours),
             "extrapolated": f * b_max_gpu_hours > GPU_HOURS}
            for f in fractions]


def matched_points() -> list[dict]:
    """Both arms read at the search arm's own measured spend, per method."""
    return [{"method": name,
             "gpu_hours_mpnn": hm, "complexa_mpnn": cm, "boltzdesign1_mpnn": unique_at("mpnn", hm),
             "gpu_hours_self": hs, "complexa_self": cs, "boltzdesign1_self": unique_at("self", hs)}
            for name, cm, hm, cs, hs in SEARCH_ARM]


def sensitivity() -> list[dict]:
    """Does the comparison survive the observed spread in per-invocation time?"""
    out = []
    for per in (PER_CALL_OBSERVED[0], PER_CALL_MEAN, PER_CALL_OBSERVED[1]):
        out.append({
            "per_call_s": round(per, 1),
            "boltzdesign1_mpnn_at_each_method": [unique_at("mpnn", h, per)
                                                 for _, _, h, _, _ in SEARCH_ARM],
            "design_12_lands_at_gpu_h": round(12 * per / 3600, 3),
        })
    return out


def main() -> None:
    print(f"per invocation: {PER_CALL_MEAN:.1f} s "
          f"(script's own observation: {PER_CALL_OBSERVED[0]:.0f}-{PER_CALL_OBSERVED[1]:.0f} s)")
    print(f"unique successes first appear at invocation: {first_appearance()}\n")

    print(f"{'method':<28}{'GPU-h':>8}{'Complexa':>10}{'BD1':>5}   "
          f"{'GPU-h':>8}{'Complexa':>10}{'BD1':>5}")
    print(f"{'':<28}{'(mpnn)':>8}{'':>10}{'':>5}   {'(self)':>8}")
    for r in matched_points():
        print(f"{r['method']:<28}{r['gpu_hours_mpnn']:>8.4f}{r['complexa_mpnn']:>10}"
              f"{r['boltzdesign1_mpnn']:>5}   {r['gpu_hours_self']:>8.4f}"
              f"{r['complexa_self']:>10}{r['boltzdesign1_self']:>5}")

    print("\nsensitivity to per-invocation time:")
    for s in sensitivity():
        print(f"  {s['per_call_s']:>6.1f} s/call -> {s['boltzdesign1_mpnn_at_each_method']}"
              f"   design_12 at {s['design_12_lands_at_gpu_h']} GPU-h")

    print(f"\nsection 2.4 checkpoints, B_max = 3.0 GPU-h:")
    for c in checkpoints():
        flag = "  (beyond measured 2.8336)" if c["extrapolated"] else ""
        print(f"  {c['fraction']:>6.4f}  {c['gpu_hours']:>6.4f} GPU-h   "
              f"mpnn {c['mpnn']}   self {c['self']}{flag}")


if __name__ == "__main__":
    main()
