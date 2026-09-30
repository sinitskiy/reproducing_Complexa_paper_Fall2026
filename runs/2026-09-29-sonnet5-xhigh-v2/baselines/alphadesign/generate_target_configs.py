#!/usr/bin/env python3
"""Generate one CLI-args JSON per target for AlphaDesign, from targets/targets.yaml.

AlphaDesign (mjendrusch/alpha-design, commit bd6dddc8) has no target-config file format either --
its `examples/template_binder_simple.py` is a DSL-driven script whose target-facing arguments are
normally assembled by `python -m alphadesign.binder_inputs` (see `alphadesign/binder_inputs.py`,
verified at the pinned commit):

    --target_index  colon-separated hotspot residue numbers, in the ORIGINAL numbering used by
                     the target PDB file's residue_index array ("none" if no hotspots)
    --pdb           path to the target PDB
    --binder_size   a single fixed length (AlphaDesign has no min/max range like the other two
                     baselines -- see NOTES_DEVIATIONS.md for how we pick one value)
    --flexible      False (target backbone held fixed during design)

`design_max_iter` and `total_iter` are real parameters of `template_binder_simple.py`'s own
`parse_options(...)` call, already defaulting to 200 and 10_000 respectively -- AGENTS.md's
"design_max_iter=200, default settings" is satisfied by simply not overriding them.

Runs now, no GPU needed.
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


def structure_path_for(target: dict) -> str | None:
    p = BUNDLED_DIR / pathlib.Path(target["bundled_file"]).name
    return str(p.resolve()) if p.exists() else None


def target_index_string(hotspots: list[str]) -> str:
    if not hotspots:
        return "none"
    return ":".join(h.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for h in hotspots)


def midpoint_binder_size(length_range: list[int]) -> int:
    lo, hi = length_range
    return round((lo + hi) / 2)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = yaml.safe_load(TARGETS_YAML.read_text())["targets"]

    for t in targets:
        name = t["name"]
        safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        struct_path = structure_path_for(t)
        cfg = {
            "target_name": safe_name,
            "pdb": struct_path or "TODO -- no structure file yet, see NOTES_DEVIATIONS.md",
            "binder_size": midpoint_binder_size(t["binder_length_range"]),
            "binder_length_range_source": t["binder_length_range"],
            "target_index": target_index_string(t.get("hotspots", [])),
            "off_target_index": "none",
            "flexible": False,
            "design_max_iter": 200,   # real default in template_binder_simple.py, unchanged
            "total_iter": 10_000,     # real default, unchanged
            "out_path": f"./alphadesign_runs/{safe_name}/",
        }
        out_path = OUT_DIR / f"{safe_name}.json"
        out_path.write_text(json.dumps(cfg, indent=4) + "\n")
        print(f"wrote {out_path.relative_to(HERE.parent.parent)}"
              + ("" if struct_path else "  [STRUCTURE MISSING]"))


if __name__ == "__main__":
    main()
