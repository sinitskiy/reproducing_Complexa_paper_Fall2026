#!/usr/bin/env python3
"""Run AlphaDesign on one target: binder_inputs -> template_binder_simple.py, redesign skipped.

Not executable on this machine (no CUDA GPU; the DSL's `oracle = AlphaFold(...)` needs one).
Written and ready to run as-is once pointed at a GPU box with AlphaDesign installed (see
README.md for the exact source and commit pin -- there is no pip/conda package, this is a
source checkout run in-place).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent


def build_commands(alphadesign_repo: pathlib.Path, target_name: str) -> tuple[list[str], list[str]]:
    cfg_path = HERE / "target_configs" / f"{target_name}.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"{cfg_path} -- run generate_target_configs.py first")
    cfg = json.loads(cfg_path.read_text())

    # Step 1: alphadesign.binder_inputs prints the --sequence/--init_sequence/--pdb/--flexible/
    # --target_index/--off_target_index argument string for template_binder_simple.py.
    binder_inputs_cmd = [
        "python", "-m", "alphadesign.binder_inputs",
        "--target_path", cfg["pdb"],
        "--binder_size", str(cfg["binder_size"]),
        "--target_index", cfg["target_index"],
        "--off_target_index", cfg["off_target_index"],
        "--flexible", str(cfg["flexible"]),
    ]

    # Step 2: template_binder_simple.py consumes that argument string plus our own overrides.
    # design_max_iter/total_iter are left at AlphaDesign's real defaults (200 / 10_000).
    design_cmd_template = [
        "python", str(alphadesign_repo / "examples" / "template_binder_simple.py"),
        "{binder_input_args}",
        "--design_max_iter", str(cfg["design_max_iter"]),
        "--total_iter", str(cfg["total_iter"]),
        "--out_path", cfg["out_path"],
    ]
    return binder_inputs_cmd, design_cmd_template


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--alphadesign-repo", type=pathlib.Path, required=True,
                         help="Path to a local clone of mjendrusch/alpha-design at commit bd6dddc8")
    parser.add_argument("--target", required=True,
                         help="Target name matching a file in target_configs/ (without .json)")
    args = parser.parse_args()
    binder_inputs_cmd, design_cmd_template = build_commands(args.alphadesign_repo, args.target)

    print("Step 1 (assemble target args):", " ".join(binder_inputs_cmd))
    result = subprocess.run(binder_inputs_cmd, check=True, capture_output=True, text=True,
                             cwd=args.alphadesign_repo)
    binder_input_args = result.stdout.strip()

    design_cmd = design_cmd_template[:1] + binder_input_args.split() + design_cmd_template[2:]
    print("Step 2 (design, no redesign stage):", " ".join(design_cmd))
    subprocess.run(design_cmd, check=True, cwd=args.alphadesign_repo)

    # Deliberately NOT running `python -m alphadesign.redesign` here -- that is AlphaDesign's
    # own ADM-based sequence-redesign stage, disabled per AGENTS.md in favor of the shared
    # ProteinMPNN redesign pipeline (evaluation/mpnn_redesign.py).
