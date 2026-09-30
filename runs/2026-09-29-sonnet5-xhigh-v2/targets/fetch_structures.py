#!/usr/bin/env python3
"""Retrieve structure files for all 19 targets in targets.yaml.

Primary source: the exact benchmark-construct PDB files bundled inside the Proteina-Complexa
repo itself (assets/target_data/{bindcraft_targets,alpha_proteo_targets}/*.pdb, referenced by its
own configs/targets/targets_dict.yaml at commit 33b76585). These are fetched via
raw.githubusercontent.com -- no full clone, no GPU needed -- and are what the rest of the pipeline
(baseline target configs, Proteina-Complexa's own targets_config) actually uses. See
targets.yaml's header comment and NOTES_DEVIATIONS.md for why these are authoritative over a
generic RCSB/AlphaFold-DB fetch (they resolve CbAgo, which has no AlphaFold DB entry at all, and
catch a real range discrepancy in HER2-AAV).

Secondary, for provenance/cross-checking only: independently fetch each target's raw RCSB PDB
(when AGENTS.md's table gives a PDB ID) or AlphaFold DB model (when it doesn't) into
targets/structures/cross_check/. Not used by any downstream config generator.

Run with: .venv/bin/python targets/fetch_structures.py
"""
from __future__ import annotations

import json
import pathlib

import requests
import yaml

HERE = pathlib.Path(__file__).parent
STRUCT_DIR = HERE / "structures"
BUNDLED_DIR = STRUCT_DIR / "proteina_complexa_bundled"
CROSS_CHECK_DIR = STRUCT_DIR / "cross_check"

PROTEINA_COMMIT = "33b76585801eb902802cc7410c85bc37ae81b346"
PROTEINA_RAW_BASE = (
    f"https://raw.githubusercontent.com/NVIDIA-BioNeMo/Proteina-Complexa/{PROTEINA_COMMIT}"
    "/assets/target_data"
)
RCSB_URL = "https://files.rcsb.org/download/{pdb_id}.pdb"
AFDB_API_URL = "https://alphafold.ebi.ac.uk/api/prediction/{accession}"


def fetch_bundled(bundled_rel_path: str, dest: pathlib.Path) -> bool:
    url = f"{PROTEINA_RAW_BASE}/{bundled_rel_path}"
    resp = requests.get(url, timeout=30)
    if resp.status_code != 200:
        print(f"  FAILED ({resp.status_code}): {url}")
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(resp.content)
    print(f"  [primary] saved {dest.relative_to(STRUCT_DIR)} ({len(resp.content)} bytes)")
    return True


def fetch_pdb_cross_check(pdb_id: str, dest: pathlib.Path) -> bool:
    resp = requests.get(RCSB_URL.format(pdb_id=pdb_id.upper()), timeout=30)
    if resp.status_code != 200:
        print(f"  [cross-check] FAILED ({resp.status_code}) fetching {pdb_id}")
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(resp.content)
    print(f"  [cross-check] saved {dest.relative_to(STRUCT_DIR)}")
    return True


def fetch_afdb_cross_check(uniprot: str, dest: pathlib.Path) -> bool:
    api_resp = requests.get(AFDB_API_URL.format(accession=uniprot), timeout=30)
    if api_resp.status_code != 200:
        print(f"  [cross-check] AFDB API {api_resp.status_code} for {uniprot} -- no model (expected for CbAgo)")
        return False
    entries = api_resp.json()
    if not entries:
        return False
    pdb_url = entries[0].get("pdbUrl")
    model_resp = requests.get(pdb_url, timeout=30)
    if model_resp.status_code != 200:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(model_resp.content)
    print(f"  [cross-check] saved {dest.relative_to(STRUCT_DIR)} (AFDB, mean pLDDT {entries[0].get('globalMetricValue')})")
    return True


def main() -> int:
    STRUCT_DIR.mkdir(parents=True, exist_ok=True)
    targets = yaml.safe_load((HERE / "targets.yaml").read_text())["targets"]

    n_primary_ok = 0
    for t in targets:
        name = t["name"]
        print(f"[{name}]")
        bundled_rel = t["bundled_file"]
        dest = BUNDLED_DIR / pathlib.Path(bundled_rel).name
        ok = dest.exists() or fetch_bundled(bundled_rel, dest)
        n_primary_ok += ok

        if "cross_check_pdb_id" in t:
            cc_dest = CROSS_CHECK_DIR / f"{t['cross_check_pdb_id'].upper()}.pdb"
            if not cc_dest.exists():
                fetch_pdb_cross_check(t["cross_check_pdb_id"], cc_dest)
        elif "cross_check_uniprot" in t:
            cc_dest = CROSS_CHECK_DIR / f"AF-{t['cross_check_uniprot']}.pdb"
            if not cc_dest.exists():
                fetch_afdb_cross_check(t["cross_check_uniprot"], cc_dest)

    print(f"\n=== Summary: {n_primary_ok}/{len(targets)} authoritative bundled structures on disk ===")
    return 0 if n_primary_ok == len(targets) else 1


if __name__ == "__main__":
    raise SystemExit(main())
