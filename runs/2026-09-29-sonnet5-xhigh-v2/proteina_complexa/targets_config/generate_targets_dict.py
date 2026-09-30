#!/usr/bin/env python3
"""Generate a Proteina-Complexa targets_dict.yaml fragment for all 19 targets.

Schema verified against the real file at the pinned commit
(configs/targets/targets_dict.yaml, NVIDIA-BioNeMo/Proteina-Complexa @ 33b76585):

    target_dict_cfg:
      <task_name>:
        source: <string>
        target_filename: <string, no extension>
        target_path: <path to the .pdb, relative to the Proteina-Complexa repo root>
        target_input: <chain+residue spec, e.g. "A1-150" or "C23-101,C111-268">
        hotspot_residues: [<chain+residue tokens>]
        binder_length: [min, max]
        pdb_id: <lowercase PDB id, or null>

We use our own task_name per target (rather than the repo's own overlapping/variant entries,
e.g. IL7RA has base/_FIX/_REPACK versions in the real file) so every stage of this pipeline
(baseline configs, Proteina-Complexa configs, results/ logs) refers to the same 19 target names.
target_path points at the exact same benchmark-construct file already fetched into
targets/structures/proteina_complexa_bundled/ by targets/fetch_structures.py -- copy or symlink
that directory to <proteina_complexa_repo>/assets/target_data/pipeline_targets/ before running,
or adjust target_path to wherever the files live on the GPU machine.

Runs now, no GPU needed.
"""
from __future__ import annotations

import pathlib
import re

import yaml

HERE = pathlib.Path(__file__).parent
TARGETS_YAML = HERE.parent.parent / "targets" / "targets.yaml"
OUT_PATH = HERE / "targets_dict.yaml"

# Relative to <proteina_complexa_repo>/assets/target_data/pipeline_targets/
TARGET_DATA_SUBDIR = "pipeline_targets"


def main() -> None:
    targets = yaml.safe_load(TARGETS_YAML.read_text())["targets"]
    target_dict_cfg = {}

    for t in targets:
        name = t["name"]
        safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        filename = pathlib.Path(t["bundled_file"]).stem
        pdb_id = t.get("cross_check_pdb_id")
        target_dict_cfg[safe_name] = {
            "source": "capstone_pipeline",
            "target_filename": filename,
            "target_path": f"./assets/target_data/{TARGET_DATA_SUBDIR}/{filename}.pdb",
            "target_input": t["chain_residues"],
            "hotspot_residues": t.get("hotspots", []),
            "binder_length": t["binder_length_range"],
            "pdb_id": pdb_id.lower() if pdb_id else None,
        }

    OUT_PATH.write_text(yaml.dump({"target_dict_cfg": target_dict_cfg}, sort_keys=False,
                                   default_flow_style=None))
    print(f"wrote {OUT_PATH.relative_to(HERE.parent.parent)} with {len(target_dict_cfg)} targets")


if __name__ == "__main__":
    main()
