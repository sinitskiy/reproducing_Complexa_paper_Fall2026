"""
Transparent compute model for the 19-target x 8-method comparison.

Cost formulas are taken from the Proteina-Complexa source, not guessed:

  best-of-n      src/proteinfoundation/search/best_of_n_search.py
                 N*R trajectories, each scored once.
  beam-search    src/proteinfoundation/search/beam_search.py (module docstring)
                 per step: N*W*B lookahead rollouts-to-completion + reward;
                 S = len(step_checkpoints)-1 steps; finals = N*W.
                 reward calls = N*W*B*S
  fk-steering    src/proteinfoundation/search/fk_steering.py
                 "identical to beam search ... only difference is selection".
                 reward calls = N*W*B*S
  mcts           src/proteinfoundation/search/mcts_search.py (algorithm comment)
                 per step checkpoint, n_simulations rollouts + reward.
                 reward calls = N*n_sim*S
  refinement     configs/pipeline/binder/binder_generate.yaml refinement block
                 ColabDesign sequence hallucination, counted in AF2-equivalents.

The dominant unit of cost is one AF2-Multimer forward pass with initial guess
and 3 recycles ("AF2 call"). Generation (flow matching, 400 steps of a 160M
model) is counted separately because for the lookahead-based searches it is
comparable to the AF2 call, not negligible.

Usage: python scripts/compute_model.py
"""

import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# Hardware timing anchors
# ---------------------------------------------------------------------------
# AF2-Multimer, initial guess, 3 recycles, L=300 residue complex.
# Anchored on the repo's own statement (README "What's New in 1.1.0") that after
# the model-cache fix each sample costs ~1-5 s on their GPUs; we take 4 s at
# L=300 on an A100-80GB as a mid estimate.
AF2_SECONDS_AT_300 = 4.0
AF2_REF_LEN = 300

# Flow-matching sampling: 400 integration steps of the 160M model.
# A full trajectory at L=300; lookahead rollouts average ~half a trajectory.
FLOW_FULL_TRAJ_SECONDS_AT_300 = 14.0

# Relative throughput vs A100-80GB for this mixed JAX(AF2)+PyTorch workload.
DEVICES = {
    "A100-80GB":        {"rel_speed": 1.00, "vram_gb": 80},
    "H100-80GB":        {"rel_speed": 1.85, "vram_gb": 80},
    "RTX 4060 Laptop":  {"rel_speed": 0.095, "vram_gb": 8},
}

# Peak VRAM for AF2-Multimer w/ initial guess + 3 recycles, approx linear-quadratic
# blend in L. Calibrated so L=300 ~ 9 GB, which is the regime where 8 GB cards
# start failing on multimer.
def af2_vram_gb(L):
    return 1.5 + 0.018 * L + 3.2e-5 * L * L


def af2_seconds(L, rel_speed):
    return AF2_SECONDS_AT_300 * (L / AF2_REF_LEN) ** 2 / rel_speed


def flow_seconds(L, rel_speed, fraction=1.0):
    return FLOW_FULL_TRAJ_SECONDS_AT_300 * fraction * (L / AF2_REF_LEN) ** 2 / rel_speed


# ---------------------------------------------------------------------------
# Matched-compute protocol (see spec/experiment.yaml for rationale)
# ---------------------------------------------------------------------------
BUDGET_AF2_EQ = 4096      # total AF2-equivalents per (target, method)
N_EVAL = 64               # designs carried into full evaluation per (target, method)
SEQS_PER_DESIGN = 9       # 8 ProteinMPNN redesigns + 1 native self sequence
S_STEPS = 4               # step_checkpoints [0,100,200,300,400] -> 4 search steps


def method_costs(L):
    """Return per-(target,method) cost in (af2_calls, flow_seconds_equivalent_trajectories)."""
    eval_calls = N_EVAL * SEQS_PER_DESIGN
    search_budget = BUDGET_AF2_EQ - eval_calls          # 4096 - 576 = 3520

    m = {}

    # 1. Independent sampling: N*R = search_budget full trajectories, 1 AF2 each.
    m["independent"] = {
        "search_af2_calls": search_budget,
        "full_trajectories": search_budget,
        "finals_generated": search_budget,
        "params": {"replicas_total": search_budget},
    }

    # 2. Beam search: W=4, B=4, S=4 -> 64 reward calls per dataloader sample.
    W, B = 4, 4
    per_n = W * B * S_STEPS
    N = search_budget // per_n
    m["beam"] = {
        "search_af2_calls": N * per_n,
        # each lookahead is a rollout to completion from the current checkpoint,
        # averaging ~half a trajectory
        "full_trajectories": N * per_n * 0.5,
        "finals_generated": N * W,
        "params": {"N": N, "beam_width": W, "n_branch": B, "S": S_STEPS},
    }

    # 3. FK steering: same shape as beam, soft selection.
    m["fk_steering"] = dict(m["beam"])
    m["fk_steering"]["params"] = {**m["beam"]["params"], "temperature": 0.1}

    # 4. MCTS: n_sim=20 simulations per checkpoint.
    n_sim = 20
    per_n_mcts = n_sim * S_STEPS
    N_m = search_budget // per_n_mcts
    m["mcts"] = {
        "search_af2_calls": N_m * per_n_mcts,
        "full_trajectories": N_m * per_n_mcts * 0.5,
        "finals_generated": N_m,
        "params": {"N": N_m, "n_simulations": n_sim, "S": S_STEPS,
                   "exploration_prob": 0.5, "exploration_constant": 1.0},
    }

    # 5. Model-seeded refinement: seed with best-of-n, refine top-k with
    #    ColabDesign sequence hallucination (BindCraft's own optimizer).
    seed_n = 1024
    refine_k = 32
    per_refine = (search_budget - seed_n) / refine_k       # ~78 AF2-eq each
    m["refinement"] = {
        "search_af2_calls": seed_n + refine_k * per_refine,
        "full_trajectories": seed_n,
        "finals_generated": refine_k,
        "params": {"seed_pool": seed_n, "refine_top_k": refine_k,
                   "af2_eq_per_refinement": round(per_refine, 1)},
    }

    # Baselines: matched to the same total budget, all AF2-hallucination loops.
    for b in ("bindcraft", "boltzdesign1", "alphadesign"):
        m[b] = {
            "search_af2_calls": search_budget,
            "full_trajectories": 0,        # no generative prior sampling
            "finals_generated": N_EVAL,
            "params": {"matched_budget_af2_eq": search_budget},
        }

    for k in m:
        m[k]["eval_af2_calls"] = min(m[k]["finals_generated"], N_EVAL) * SEQS_PER_DESIGN
    return m


def main():
    spec = yaml.safe_load((ROOT / "spec" / "targets.yaml").read_text(encoding="utf-8"))
    val = json.loads((ROOT / "results" / "target_validation.json").read_text(encoding="utf-8"))
    sizes = {v["name"]: v["max_complex_residues"] for v in val if v.get("status") == "OK"}

    print("=" * 108)
    print("PER-METHOD COST STRUCTURE (per target, matched budget "
          f"{BUDGET_AF2_EQ} AF2-equivalents)")
    print("=" * 108)
    mc = method_costs(300)
    print(f"{'method':14s} {'searchAF2':>10s} {'trajs':>9s} {'finals':>8s} "
          f"{'evalAF2':>8s} {'total':>8s}  params")
    for k, v in mc.items():
        tot = v["search_af2_calls"] + v["eval_af2_calls"]
        print(f"{k:14s} {v['search_af2_calls']:10.0f} {v['full_trajectories']:9.0f} "
              f"{v['finals_generated']:8.0f} {v['eval_af2_calls']:8.0f} {tot:8.0f}  "
              f"{v['params']}")

    print()
    print("=" * 108)
    print("WALL-CLOCK ESTIMATE, FULL STUDY (19 targets x 8 methods)")
    print("=" * 108)

    rows = []
    for dev, info in DEVICES.items():
        total_s = 0.0
        for t in spec["targets"]:
            L = sizes.get(t["name"])
            if L is None:
                continue
            mcl = method_costs(L)
            for k, v in mcl.items():
                total_s += (v["search_af2_calls"] + v["eval_af2_calls"]) * af2_seconds(L, info["rel_speed"])
                total_s += v["full_trajectories"] * flow_seconds(L, info["rel_speed"], 1.0)
        rows.append((dev, total_s / 3600.0, info))
        print(f"{dev:18s} {total_s/3600.0:12,.0f} GPU-hours   "
              f"({total_s/3600.0/24/365:6.2f} GPU-years on 1 device)")

    print()
    print("=" * 108)
    print("VRAM FEASIBILITY (AF2-Multimer, initial guess, 3 recycles)")
    print("=" * 108)
    print(f"{'target':16s} {'maxL':>6s} {'estVRAM_GB':>11s}  fits 8GB?")
    n_fit = 0
    for t in spec["targets"]:
        L = sizes.get(t["name"])
        if L is None:
            continue
        v = af2_vram_gb(L)
        ok = v < 7.2   # 8 GB card, ~0.8 GB reserved by display/OS
        n_fit += ok
        print(f"{t['name']:16s} {L:6d} {v:11.1f}  {'yes' if ok else 'NO'}")
    print(f"\n{n_fit}/19 targets fit in 8 GB VRAM")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
