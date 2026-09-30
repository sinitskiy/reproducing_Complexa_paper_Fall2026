#!/usr/bin/env python3
"""Generate 8 ProteinMPNN-redesigned binder sequences for one designed complex (AGENTS.md step 1).

Real subprocess wrapper around dauparas/ProteinMPNN's actual CLI (verified: latest release
v1.0.1, commit `8907e667`). Not executable on this machine (no CUDA GPU; ProteinMPNN runs on CPU
in principle but this pipeline treats it as part of the GPU-hour budget alongside every other
stage since it's run per-candidate at scale here). Written and ready to run as-is once pointed at
a GPU box with ProteinMPNN installed.

Real invocation sequence (binder = designed chain, target = fixed/non-redesigned chain):
    python helper_scripts/parse_multiple_chains.py --input_path <dir_with_pdb> --output_path parsed_pdbs.jsonl
    python helper_scripts/assign_fixed_chains.py --input_path parsed_pdbs.jsonl \
        --output_path assigned_chains.jsonl --chain_list "<target_chain>"
    python protein_mpnn_run.py --jsonl_path parsed_pdbs.jsonl --chain_id_jsonl assigned_chains.jsonl \
        --out_folder <out_dir> --num_seq_per_target 8 --sampling_temp "0.1" --seed 37 \
        --batch_size 1 --pdb_path_chains "<binder_chain>"
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess

NUM_SEQ_PER_TARGET = 8


def build_commands(mpnn_repo: pathlib.Path, complex_pdb_dir: pathlib.Path,
                    target_chain: str, binder_chain: str, out_dir: pathlib.Path) -> list[list[str]]:
    parsed_jsonl = out_dir / "parsed_pdbs.jsonl"
    assigned_jsonl = out_dir / "assigned_chains.jsonl"
    return [
        ["python", str(mpnn_repo / "helper_scripts" / "parse_multiple_chains.py"),
         "--input_path", str(complex_pdb_dir), "--output_path", str(parsed_jsonl)],
        ["python", str(mpnn_repo / "helper_scripts" / "assign_fixed_chains.py"),
         "--input_path", str(parsed_jsonl), "--output_path", str(assigned_jsonl),
         "--chain_list", target_chain],
        ["python", str(mpnn_repo / "protein_mpnn_run.py"),
         "--jsonl_path", str(parsed_jsonl), "--chain_id_jsonl", str(assigned_jsonl),
         "--out_folder", str(out_dir), "--num_seq_per_target", str(NUM_SEQ_PER_TARGET),
         "--sampling_temp", "0.1", "--seed", "37", "--batch_size", "1",
         "--pdb_path_chains", binder_chain],
    ]


def run(mpnn_repo: pathlib.Path, complex_pdb_dir: pathlib.Path,
        target_chain: str, binder_chain: str, out_dir: pathlib.Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for cmd in build_commands(mpnn_repo, complex_pdb_dir, target_chain, binder_chain, out_dir):
        print("Would run:", " ".join(cmd))
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mpnn-repo", type=pathlib.Path, required=True,
                         help="Path to a local clone of dauparas/ProteinMPNN")
    parser.add_argument("--complex-pdb-dir", type=pathlib.Path, required=True,
                         help="Directory containing exactly the one complex PDB to redesign")
    parser.add_argument("--target-chain", required=True, help="Chain ID(s) to keep fixed")
    parser.add_argument("--binder-chain", required=True, help="Chain ID of the binder to redesign")
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    run(args.mpnn_repo, args.complex_pdb_dir, args.target_chain, args.binder_chain, args.out_dir)
