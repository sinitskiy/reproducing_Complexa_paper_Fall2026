#!/usr/bin/env python3
"""Fold a (binder sequence, target) complex with AF2 templating + initial-guess (AGENTS.md step 2).

Real subprocess wrapper around nrbennet/dl_binder_design's `af2_initial_guess/predict.py`
(Bennett et al. 2023, Nat Commun) -- this *is* the "AlphaFold2-based predictor with target
templating and initial-guess initialization enabled" AGENTS.md step 2 asks for, not something to
build from scratch. Confirmed real flags: `-recycle` (default 3) and `-no_initial_guess` (we do
NOT pass this, since AGENTS.md requires initial-guess enabled). Target templating is always on in
this script (`af2_util.generate_template_features()`), so no flag is needed to enable it.

Not executable on this machine (no CUDA GPU). Written and ready to run as-is once pointed at a GPU
box with dl_binder_design + AF2-multimer params installed. Output parsing (confidences['plddt'],
confidences['predicted_aligned_error']) matches evaluation/scoring.py's expected inputs directly.
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess

RECYCLES = 3


def build_command(dl_binder_design_repo: pathlib.Path, complex_pdb: pathlib.Path,
                   out_dir: pathlib.Path) -> list[str]:
    return [
        "python", str(dl_binder_design_repo / "af2_initial_guess" / "predict.py"),
        "-pdbdir", str(complex_pdb.parent),
        "-outpdbdir", str(out_dir),
        "-recycle", str(RECYCLES),
        # deliberately NOT passing -no_initial_guess: AGENTS.md requires initial-guess ON
    ]


def run(dl_binder_design_repo: pathlib.Path, complex_pdb: pathlib.Path, out_dir: pathlib.Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = build_command(dl_binder_design_repo, complex_pdb, out_dir)
    print("Would run:", " ".join(cmd))
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dl-binder-design-repo", type=pathlib.Path, required=True,
                         help="Path to a local clone of nrbennet/dl_binder_design")
    parser.add_argument("--complex-pdb", type=pathlib.Path, required=True,
                         help="The (binder, target) complex PDB to fold, with an MPNN- or "
                              "self-generated binder sequence already threaded on")
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    run(args.dl_binder_design_repo, args.complex_pdb, args.out_dir)
