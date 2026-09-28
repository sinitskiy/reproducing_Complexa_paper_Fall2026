"""
Emit the concrete `complexa design` command line for every (target, method)
cell of the Proteina-Complexa side of the study, plus a manifest the accounting
harness reads back.

All overrides are expressed as Hydra `++` overrides against
configs/search_binder_local_pipeline.yaml so the repo is never edited in place.

Usage:
  python scripts/gen_run_plan.py                 # writes runs/run_plan.sh + runs/manifest.json
  python scripts/gen_run_plan.py --gpus 8        # sets gen_njobs/eval_njobs
"""

import argparse
import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = "configs/search_binder_local_pipeline.yaml"

# Evaluation overrides required by the task, applied to every run.
SHARED = [
    # --- shared evaluation pipeline (section 4 of spec/experiment.yaml) ---
    "++metric.inverse_folding_model=protein_mpnn",   # repo default: soluble_mpnn
    "++metric.num_redesign_seqs=8",                  # repo default: 2
    "++metric.sequence_types=[self,mpnn]",           # repo default: [self]
    "++metric.binder_folding_method=colabdesign",
    "++metric.compute_binder_metrics=true",
    "++metric.compute_designability=true",
    "++metric.keep_folding_outputs=true",
    # --- reward: interface PAE only (already default, pinned explicitly) ---
    "++generation.reward_model.reward_models.af2folding.reward_weights.i_pae=-1.0",
    "++generation.reward_model.reward_models.af2folding.reward_weights.con=0.0",
    "++generation.reward_model.reward_models.af2folding.reward_weights.plddt=0.0",
    "++generation.reward_model.reward_models.af2folding.use_initial_guess=true",
    "++generation.reward_model.reward_models.af2folding.use_initial_atom_pos=false",
    "++generation.reward_model.reward_models.af2folding.num_recycles=3",
    "++generation.reward_model.reward_models.af2folding.use_multimer=true",
    # --- matched-budget evaluation cap ---
    "++generation.filter.filter_samples_limit=64",
    "++generation.filter.dedup_sequence=true",
    "++generation.search.step_checkpoints=[0,100,200,300,400]",
    "++generation.search.max_batch_size=16",
]


def method_overrides(method):
    """Per-method Hydra overrides. Mirrors spec/experiment.yaml section 2."""
    if method == "independent":
        # 3520 candidates: 220 dataloader samples x 16 replicas
        return [
            "++generation.search.algorithm=best-of-n",
            "++generation.search.best_of_n.replicas=16",
            "++generation.dataloader.dataset.nres.nsamples=220",
            "++generation.refinement.algorithm=null",
        ]
    if method == "beam":
        return [
            "++generation.search.algorithm=beam-search",
            "++generation.search.beam_search.beam_width=4",
            "++generation.search.beam_search.n_branch=4",
            "++generation.search.beam_search.keep_lookahead_samples=true",
            "++generation.search.beam_search.save_intermediate_states=false",
            "++generation.dataloader.dataset.nres.nsamples=55",
            "++generation.refinement.algorithm=null",
        ]
    if method == "fk_steering":
        return [
            "++generation.search.algorithm=fk-steering",
            "++generation.search.fk_steering.beam_width=4",
            "++generation.search.fk_steering.n_branch=4",
            "++generation.search.fk_steering.temperature=0.1",
            "++generation.search.fk_steering.keep_lookahead_samples=true",
            "++generation.dataloader.dataset.nres.nsamples=55",
            "++generation.refinement.algorithm=null",
        ]
    if method == "mcts":
        return [
            "++generation.search.algorithm=mcts",
            "++generation.search.mcts.n_simulations=20",
            "++generation.search.mcts.exploration_prob=0.5",
            "++generation.search.mcts.exploration_constant=1.0",
            "++generation.search.mcts.keep_lookahead_samples=true",
            "++generation.dataloader.dataset.nres.nsamples=44",
            "++generation.refinement.algorithm=null",
        ]
    if method == "refinement":
        # seed pool 1024 = 64 samples x 16 replicas, refine top 32
        return [
            "++generation.search.algorithm=best-of-n",
            "++generation.search.best_of_n.replicas=16",
            "++generation.dataloader.dataset.nres.nsamples=64",
            "++generation.refinement.algorithm=sequence_hallucination",
            "++generation.refinement.refine_targets=final",
            "++generation.refinement.save_pre_refinement=final",
            "++generation.refinement.enable_soft_optimization=false",
            "++generation.refinement.enable_greedy_optimization=true",
            "++generation.refinement.n_temp_iters=45",
            "++generation.refinement.n_hard_iters=5",
            "++generation.refinement.n_recycles=3",
            "++generation.refinement.n_greedy_iters=15",
            "++generation.refinement.greedy_percentage=1",
            "++generation.filter.filter_samples_limit=32",
        ]
    raise ValueError(method)


METHODS = ["independent", "beam", "fk_steering", "mcts", "refinement"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpus", type=int, default=1)
    ap.add_argument("--seed", type=int, default=5)
    args = ap.parse_args()

    spec = yaml.safe_load((ROOT / "spec" / "targets.yaml").read_text(encoding="utf-8"))
    runs_dir = ROOT / "runs"
    runs_dir.mkdir(exist_ok=True)

    lines = [
        "#!/usr/bin/env bash",
        "# Auto-generated by scripts/gen_run_plan.py -- do not edit by hand.",
        "# Run from the root of the Proteina-Complexa checkout, inside its uv env.",
        "set -euo pipefail",
        "",
        ": \"${COMPLEXA_OUT:=./study_out}\"",
        "",
    ]
    manifest = []

    for t in spec["targets"]:
        for m in METHODS:
            run_name = f"{t['name'].replace(' ', '_').replace('-', '_')}__{m}"
            ov = SHARED + method_overrides(m)

            # CD45: task says hotspot A1 is a formatting placeholder, not a real
            # hotspot, so we override the repo's hotspot_residues to empty.
            if t["name"] == "CD45":
                ov = ov + [
                    "'++generation.target_dict_cfg.05_CD45.hotspot_residues=[]'"
                ]

            cmd = (
                f"complexa design {CFG} \\\n"
                f"    ++run_name={run_name} \\\n"
                f"    ++generation.task_name={t['task_name']} \\\n"
                f"    ++seed={args.seed} \\\n"
                f"    ++gen_njobs={args.gpus} ++eval_njobs={args.gpus} \\\n"
                + "".join(f"    {o} \\\n" for o in ov)
            ).rstrip(" \\\n")

            lines += [f"# ---- {t['name']} / {m} ----", f'echo "[run] {run_name}"', cmd, ""]
            manifest.append({
                "run_name": run_name,
                "target": t["name"],
                "task_name": t["task_name"],
                "method": m,
                "overrides": ov,
            })

    (runs_dir / "run_plan.sh").write_text("\n".join(lines), encoding="utf-8")
    (runs_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote {runs_dir/'run_plan.sh'}  ({len(manifest)} runs)")
    print(f"wrote {runs_dir/'manifest.json'}")
    print(f"  {len(spec['targets'])} targets x {len(METHODS)} methods")


if __name__ == "__main__":
    raise SystemExit(main())
