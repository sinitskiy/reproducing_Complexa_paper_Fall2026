#!/usr/bin/env python3
"""Run BindCraft on one target, using this repo's pinned commit and no-MPNN advanced settings.

Not executable on this machine (no CUDA GPU) -- BindCraft's own `bindcraft.py` calls
`check_jax_gpu()` at import time and exits immediately if no GPU is found. Written and ready to
run as-is once pointed at a GPU box with BindCraft installed (see README.md in this directory for
the exact install command and commit pin).
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
ADVANCED_SETTINGS = HERE / "advanced_hardtarget_no_mpnn.json"
FILTERS = HERE / "filters_default.json"


def run(bindcraft_repo: pathlib.Path, target_name: str) -> subprocess.CompletedProcess:
    target_config = HERE / "target_configs" / f"{target_name}.json"
    if not target_config.exists():
        raise FileNotFoundError(
            f"{target_config} -- run generate_target_configs.py first")

    cmd = [
        "python", str(bindcraft_repo / "bindcraft.py"),
        "--settings", str(target_config),
        "--filters", str(FILTERS),
        "--advanced", str(ADVANCED_SETTINGS),
    ]
    print("Would run:", " ".join(cmd))
    return subprocess.run(cmd, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bindcraft-repo", type=pathlib.Path, required=True,
                         help="Path to a local clone of martinpacesa/BindCraft at commit 7713aa0")
    parser.add_argument("--target", required=True,
                         help="Target name matching a file in target_configs/ (without .json)")
    args = parser.parse_args()
    run(args.bindcraft_repo, args.target)
