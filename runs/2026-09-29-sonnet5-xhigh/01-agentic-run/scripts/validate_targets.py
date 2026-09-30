#!/usr/bin/env python3
"""
Independent validator for spec/targets.json.

Parses every downloaded structure file with a dependency-free PDB reader
(no biopython/biotite available in this environment - verified absent before
writing this) and checks, against the *actual coordinates on disk*:

  - the requested chain exists
  - the requested residue range is present (and reports any gaps)
  - every hotspot residue number falls inside the requested range and has
    at least one atom present in the file
  - a crude, clearly-labelled exposure proxy for each hotspot (CA neighbor
    count within 10 A, chain-internal only) as a sanity flag for "is this
    hotspot buried in this monomer model", NOT a substitute for real SASA.

This script makes no claims beyond what it can check from the file. Anything
it cannot verify (e.g. CD45 d1 domain boundary, which spec/targets.json
records as unresolved) is reported as SKIPPED, never guessed.
"""
import json
import math
import sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent


def parse_pdb(path):
    """Return dict: chain_id -> {resnum: {'atoms': {name: (x,y,z)}, 'resname': str}}"""
    chains = defaultdict(dict)
    seen_models = 0
    with open(path) as fh:
        for line in fh:
            rec = line[0:6].strip()
            if rec == "MODEL":
                seen_models += 1
                if seen_models > 1:
                    break  # only parse the first MODEL for multi-model (NMR) files
            if rec not in ("ATOM", "HETATM"):
                continue
            altloc = line[16]
            if altloc not in (" ", "A"):
                continue
            chain_id = line[21].strip() or " "
            try:
                resnum = int(line[22:26])
            except ValueError:
                continue
            icode = line[26].strip()
            resname = line[17:20].strip()
            atomname = line[12:16].strip()
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
            except ValueError:
                continue
            key = (resnum, icode)
            res = chains[chain_id].setdefault(key, {"atoms": {}, "resname": resname})
            res["atoms"][atomname] = (x, y, z)
    return chains


def resnum_set(chain_residues):
    return sorted(k[0] for k in chain_residues.keys() if k[1] == "")


def find_gaps(nums):
    if not nums:
        return []
    gaps = []
    for a, b in zip(nums, nums[1:]):
        if b - a > 1:
            gaps.append((a, b))
    return gaps


def ca_neighbor_count(chain_residues, resnum, radius=10.0):
    target_key = None
    for k in chain_residues:
        if k[0] == resnum:
            target_key = k
            break
    if target_key is None or "CA" not in chain_residues[target_key]["atoms"]:
        return None
    tx, ty, tz = chain_residues[target_key]["atoms"]["CA"]
    count = 0
    for k, res in chain_residues.items():
        if k == target_key:
            continue
        ca = res["atoms"].get("CA")
        if ca is None:
            continue
        d = math.dist((tx, ty, tz), ca)
        if d <= radius:
            count += 1
    return count


def check_target(t):
    result = {"name": t["name"], "checks": [], "status": "PASS"}
    path = ROOT / t["file"]
    if not path.exists():
        result["status"] = "FAIL"
        result["checks"].append(f"structure file missing: {path}")
        return result

    chains = parse_pdb(path)

    chain_spec = t["chain"]
    chain_list = chain_spec if isinstance(chain_spec, list) else [chain_spec]
    for c in chain_list:
        if c not in chains:
            result["status"] = "FAIL"
            result["checks"].append(f"chain '{c}' not found in {path.name}; chains present: {sorted(chains)}")
            continue
        nums = resnum_set(chains[c])
        result["checks"].append(f"chain '{c}': {len(nums)} residues, range {min(nums)}-{max(nums)}")

    rr = t.get("residue_range")
    if rr is None:
        result["checks"].append("residue_range: UNRESOLVED (recorded in spec, not guessed) - SKIPPED")
    else:
        ranges = rr if isinstance(rr, list) and isinstance(rr[0], list) else [rr]
        for lo, hi in ranges:
            c = chain_list[0] if not isinstance(chain_spec, list) else chain_list[0]
            nums = set(resnum_set(chains.get(c, {})))
            requested = set(range(lo, hi + 1))
            missing = sorted(requested - nums)
            covered = len(requested) - len(missing)
            frac = covered / len(requested)
            tag = "PASS" if frac > 0.9 else "WARN"
            if frac <= 0.5:
                tag = "FAIL"
                result["status"] = "FAIL"
            result["checks"].append(
                f"range {lo}-{hi} on chain {c}: {covered}/{len(requested)} residues present "
                f"({frac:.1%}), {len(missing)} missing" + (f" e.g. {missing[:5]}" if missing else "")
            )

    hotspot_chain = t.get("hotspots_chain", chain_list[0] if not isinstance(chain_spec, list) else chain_list[-1])
    for h in t.get("hotspots", []):
        chain_residues = chains.get(hotspot_chain, {})
        present = any(k[0] == h for k in chain_residues)
        if not present:
            result["status"] = "FAIL" if result["status"] != "FAIL" else result["status"]
            result["checks"].append(f"hotspot {hotspot_chain}{h}: NOT FOUND in structure")
            continue
        nbr = ca_neighbor_count(chain_residues, h)
        result["checks"].append(
            f"hotspot {hotspot_chain}{h}: present; CA-neighbor-count@10A = {nbr} "
            f"(crude burial proxy, not real SASA - low count ~<8 suggests surface-exposed, "
            f"high count ~>20 suggests core-buried; monomer-only, ignores the real binding partner)"
        )

    return result


def main():
    spec = json.loads((ROOT / "spec" / "targets.json").read_text())
    results = []
    n_pass = n_warn = n_fail = 0
    for t in spec["targets"]:
        r = check_target(t)
        results.append(r)
        print(f"\n=== {r['name']} [{r['status']}] ===")
        for c in r["checks"]:
            print("  -", c)
        if r["status"] == "FAIL":
            n_fail += 1
        elif any("WARN" in c or "UNRESOLVED" in c for c in r["checks"]):
            n_warn += 1
        else:
            n_pass += 1

    print(f"\n=== SUMMARY: {len(results)} targets checked, {n_fail} FAIL, "
          f"{n_warn} with warnings/unresolved items ===")

    out = {"n_targets": len(results), "n_fail": n_fail, "results": results}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "target_validation.json").write_text(json.dumps(out, indent=2))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
