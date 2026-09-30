#!/usr/bin/env python3
"""Generate one CLI-args JSON per target for BoltzDesign1, from targets/targets.yaml.

BoltzDesign1 (yehlincho/BoltzDesign1, commit 31aeedd7) is pure argparse -- there is no target
config file format of its own. This script just captures, per target, the exact CLI arguments
run_boltzdesign1.py will pass to `boltzdesign.py` (verified against the real argparse block in
that file at the pinned commit): --target_name, --target_type, --input_type, --pdb_path,
--pdb_target_ids, --binder_id, --constraint_target, --contact_residues, --length_min/--length_max.

Runs now, no GPU needed.
"""
from __future__ import annotations

import json
import pathlib
import re
import string

import yaml

HERE = pathlib.Path(__file__).parent
TARGETS_YAML = HERE.parent.parent / "targets" / "targets.yaml"
BUNDLED_DIR = HERE.parent.parent / "targets" / "structures" / "proteina_complexa_bundled"
OUT_DIR = HERE / "target_configs"


def parse_chains(spec: str) -> list[str]:
    chains = []
    for part in spec.split(","):
        m = re.match(r"([A-Za-z])\d", part.strip())
        if m and m.group(1) not in chains:
            chains.append(m.group(1))
    return chains or ["A"]


def structure_path_for(target: dict) -> str | None:
    p = BUNDLED_DIR / pathlib.Path(target["bundled_file"]).name
    return str(p.resolve()) if p.exists() else None


def pick_binder_chain(target_chains: list[str]) -> str:
    for letter in string.ascii_uppercase:
        if letter not in target_chains:
            return letter
    raise RuntimeError("exhausted chain letters")


def hotspot_chain(hotspots: list[str], default_chain: str) -> str:
    """Which chain the hotspot residues actually live on (may differ from chains[0], e.g. VEGFA's
    homodimer has hotspots only on chain W even though chain V is listed first)."""
    letters = {h[0] for h in hotspots if h and h[0].isalpha()}
    if len(letters) > 1:
        raise ValueError(f"hotspots span multiple chains, unsupported by BoltzDesign1 constraint_target: {hotspots}")
    return next(iter(letters), default_chain)


def contact_residue_numbers(hotspots: list[str]) -> str:
    return ",".join(h.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for h in hotspots)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = yaml.safe_load(TARGETS_YAML.read_text())["targets"]

    for t in targets:
        name = t["name"]
        safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        chains = parse_chains(t["chain_residues"])
        struct_path = structure_path_for(t)
        hotspots = t.get("hotspots", [])
        cfg = {
            "target_name": safe_name,
            "target_type": "protein",
            "input_type": "pdb",
            "pdb_path": struct_path or "TODO -- no structure file yet, see NOTES_DEVIATIONS.md",
            "pdb_target_ids": ",".join(chains),
            "binder_id": pick_binder_chain(chains),
            "use_msa": True,  # AGENTS.md: use_msa=true for protein targets
            "constraint_target": hotspot_chain(hotspots, chains[0]) if hotspots else "",
            "contact_residues": contact_residue_numbers(hotspots),
            "length_min": t["binder_length_range"][0],
            "length_max": t["binder_length_range"][1],
            # Shared-pipeline requirement: disable BoltzDesign1's own post-generation stages.
            "run_boltz_design": True,
            "run_ligandmpnn": False,
            "run_alphafold": False,
            "run_rosetta": False,
        }
        out_path = OUT_DIR / f"{safe_name}.json"
        out_path.write_text(json.dumps(cfg, indent=4) + "\n")
        print(f"wrote {out_path.relative_to(HERE.parent.parent)}"
              + ("" if struct_path else "  [STRUCTURE MISSING]"))


if __name__ == "__main__":
    main()
