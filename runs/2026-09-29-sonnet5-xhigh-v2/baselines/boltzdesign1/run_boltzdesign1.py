#!/usr/bin/env python3
"""Run BoltzDesign1 on one target, using this repo's pinned commit and the shared-pipeline flags.

Not executable on this machine (no CUDA GPU; Boltz1's structure module requires one). Written and
ready to run as-is once pointed at a GPU box with BoltzDesign1 installed (see README.md for the
exact install command and commit pin).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent


def build_command(boltzdesign_repo: pathlib.Path, target_name: str) -> list[str]:
    cfg_path = HERE / "target_configs" / f"{target_name}.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"{cfg_path} -- run generate_target_configs.py first")
    cfg = json.loads(cfg_path.read_text())

    cmd = ["python", str(boltzdesign_repo / "boltzdesign.py")]
    for key, value in cfg.items():
        flag = f"--{key}"
        if isinstance(value, bool):
            cmd += [flag, str(value)]
        else:
            cmd += [flag, str(value)]
    return cmd


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--boltzdesign-repo", type=pathlib.Path, required=True,
                         help="Path to a local clone of yehlincho/BoltzDesign1 at commit 31aeedd7")
    parser.add_argument("--target", required=True,
                         help="Target name matching a file in target_configs/ (without .json)")
    args = parser.parse_args()
    command = build_command(args.boltzdesign_repo, args.target)
    print("Would run:", " ".join(command))
    subprocess.run(command, check=True)
