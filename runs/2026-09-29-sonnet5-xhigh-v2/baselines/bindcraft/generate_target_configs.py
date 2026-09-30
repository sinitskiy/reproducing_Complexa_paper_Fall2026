#!/usr/bin/env python3
"""Generate BindCraft settings_target/*.json files for all 19 targets from targets/targets.yaml.

Real transformation of our own target data into BindCraft's exact real config schema (verified
against martinpacesa/BindCraft commit 7713aa0d, settings_target/PDL1.json):

    {
      "design_path": ...,
      "binder_name": ...,
      "starting_pdb": ...,
      "chains": "A",                    # comma-separated chain IDs BindCraft treats as target
      "target_hotspot_residues": "56",  # comma-separated residue numbers (chain-prefixed only
                                         # when the target config spans >1 chain)
      "lengths": [min, max],
      "number_of_final_designs": 100
    }

This runs now, no GPU needed -- it only needs the structure files already fetched by
targets/fetch_structures.py. For CbAgo (the one target with no structure file yet), this script
still emits a config with starting_pdb left as a TODO placeholder.
"""
from __future__ import annotations

import json
import pathlib
import re

import yaml

HERE = pathlib.Path(__file__).parent
TARGETS_YAML = HERE.parent.parent / "targets" / "targets.yaml"
BUNDLED_DIR = HERE.parent.parent / "targets" / "structures" / "proteina_complexa_bundled"
OUT_DIR = HERE / "target_configs"


def parse_chain_residue_ranges(spec: str) -> list[str]:
    """'A1-112' -> ['A']; 'V14-107,W14-107' -> ['V','W']; 'A96-174,A306-446' -> ['A'] (dedup).

    Falls back to ['A'] for non-standard specs like CD45's "d1 domain" -- every structure file we
    fetch (RCSB or AFDB) that lacks an explicit chain token here is a single-chain model, and
    RCSB/AFDB single-chain files are conventionally chain A.
    """
    chains = []
    for part in spec.split(","):
        m = re.match(r"([A-Za-z])\d", part.strip())
        if m and m.group(1) not in chains:
            chains.append(m.group(1))
    return chains or ["A"]


def structure_path_for(target: dict) -> str | None:
    p = BUNDLED_DIR / pathlib.Path(target["bundled_file"]).name
    return str(p.resolve()) if p.exists() else None


def hotspot_string(hotspots: list[str], chains: list[str]) -> str:
    """BindCraft wants bare residue numbers when the target is single-chain, and
    chain-prefixed tokens (as given, e.g. 'A45') when the target config spans >1 chain."""
    if not hotspots:
        return ""
    if len(chains) <= 1:
        return ",".join(h.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for h in hotspots)
    return ",".join(hotspots)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = yaml.safe_load(TARGETS_YAML.read_text())["targets"]

    for t in targets:
        name = t["name"]
        safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        chains = parse_chain_residue_ranges(t["chain_residues"])
        struct_path = structure_path_for(t)
        cfg = {
            "design_path": f"./bindcraft_runs/{safe_name}/",
            "binder_name": safe_name,
            "starting_pdb": struct_path or "TODO -- no structure file yet, see NOTES_DEVIATIONS.md",
            "chains": ",".join(chains),
            "target_hotspot_residues": hotspot_string(t.get("hotspots", []), chains),
            "lengths": t["binder_length_range"],
            "number_of_final_designs": 100,
        }
        out_path = OUT_DIR / f"{safe_name}.json"
        out_path.write_text(json.dumps(cfg, indent=4) + "\n")
        print(f"wrote {out_path.relative_to(HERE.parent.parent)}"
              + ("" if struct_path else "  [STRUCTURE MISSING]"))


if __name__ == "__main__":
    main()
