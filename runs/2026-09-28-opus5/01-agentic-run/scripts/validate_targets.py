"""
Validate the 19-target spec against the coordinate files bundled in the
Proteina-Complexa repo.

For every target this checks, directly against the PDB coordinates:
  1. the file exists and parses
  2. every chain named in target_input is present
  3. every residue range in target_input is actually populated, and reports how
     many residues in the requested range are missing from the coordinates
  4. every hotspot residue exists in the structure, is on the right chain, and
     is solvent-exposed enough to be a plausible interface residue
  5. the resulting target size (used later for AF2 memory/compute estimates)

This runs on CPU with no model weights and is the part of the study that can be
fully executed in the current environment.

Usage:  python scripts/validate_targets.py
"""

import json
import pathlib
import sys
import warnings

import yaml
from Bio.PDB import PDBParser, ShrakeRupley
from Bio.PDB.Polypeptide import is_aa

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = ROOT / "spec" / "targets.yaml"
STRUCT_ROOT = ROOT / "repos" / "Proteina-Complexa" / "assets" / "target_data"

# Max side-chain relative SASA below which we consider a residue buried.
# Tripeptide Gly-X-Gly reference areas (Tien et al. 2013, theoretical).
MAX_ASA = {
    "ALA": 129.0, "ARG": 274.0, "ASN": 195.0, "ASP": 193.0, "CYS": 167.0,
    "GLN": 225.0, "GLU": 223.0, "GLY": 104.0, "HIS": 224.0, "ILE": 197.0,
    "LEU": 201.0, "LYS": 236.0, "MET": 224.0, "PHE": 240.0, "PRO": 159.0,
    "SER": 155.0, "THR": 172.0, "TRP": 285.0, "TYR": 263.0, "VAL": 174.0,
}
BURIED_RSA = 0.05  # below this a hotspot is suspicious


def parse_target_input(spec_str):
    """'A96-174,A306-446' -> [('A',96,174), ('A',306,446)]; 'A1-112' -> [('A',1,112)]"""
    segs = []
    for part in spec_str.split(","):
        part = part.strip()
        chain = part[0]
        lo, hi = part[1:].split("-")
        segs.append((chain, int(lo), int(hi)))
    return segs


def parse_hotspot(h):
    return h[0], int(h[1:])


def load_structure(path):
    return PDBParser(QUIET=True).get_structure("t", str(path))[0]


def residue_index(model):
    """(chain_id, resseq) -> residue, amino acids only."""
    idx = {}
    for ch in model:
        for res in ch:
            if is_aa(res, standard=False):
                idx[(ch.id, res.id[1])] = res
    return idx


def relative_sasa(model):
    """(chain,resseq) -> relative SASA of the residue."""
    sr = ShrakeRupley()
    sr.compute(model, level="R")
    out = {}
    for ch in model:
        for res in ch:
            if is_aa(res, standard=False):
                ref = MAX_ASA.get(res.get_resname())
                if ref:
                    out[(ch.id, res.id[1])] = res.sasa / ref
    return out


def main():
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    targets = spec["targets"]

    rows = []
    problems = []

    for t in targets:
        name = t["name"]
        path = STRUCT_ROOT / t["file"]
        rec = {"name": name, "task_name": t["task_name"], "file": t["file"]}

        if not path.exists():
            rec["status"] = "MISSING_FILE"
            problems.append(f"{name}: coordinate file not found: {path}")
            rows.append(rec)
            continue

        model = load_structure(path)
        idx = residue_index(model)
        chains_present = sorted({c for c, _ in idx})
        rec["chains_in_file"] = chains_present

        segs = parse_target_input(t["target_input"])
        want, missing = 0, 0
        seg_report = []
        for ch, lo, hi in segs:
            n = hi - lo + 1
            miss = [r for r in range(lo, hi + 1) if (ch, r) not in idx]
            want += n
            missing += len(miss)
            seg_report.append(
                {"segment": f"{ch}{lo}-{hi}", "requested": n, "missing": len(miss)}
            )
            if ch not in chains_present:
                problems.append(
                    f"{name}: chain {ch} named in target_input is absent "
                    f"(file has {chains_present})"
                )
        rec["segments"] = seg_report
        rec["target_residues_requested"] = want
        rec["target_residues_missing"] = missing
        rec["target_residues_resolved"] = want - missing

        # hotspots
        rsa = relative_sasa(model) if t["hotspots"] else {}
        hs_report = []
        for h in t["hotspots"]:
            ch, num = parse_hotspot(h)
            present = (ch, num) in idx
            entry = {"hotspot": h, "present": present}
            if not present:
                problems.append(f"{name}: hotspot {h} not found in {t['file']}")
            else:
                res = idx[(ch, num)]
                entry["resname"] = res.get_resname()
                r = rsa.get((ch, num))
                entry["rel_sasa"] = None if r is None else round(r, 3)
                if r is not None and r < BURIED_RSA:
                    entry["flag"] = "BURIED"
                    problems.append(
                        f"{name}: hotspot {h} ({res.get_resname()}) is buried "
                        f"(relative SASA {r:.3f} < {BURIED_RSA}) - unlikely interface residue"
                    )
                # hotspot must lie inside the target construct
                inside = any(
                    c == ch and lo <= num <= hi for c, lo, hi in segs
                )
                entry["inside_target_input"] = inside
                if not inside:
                    problems.append(
                        f"{name}: hotspot {h} lies OUTSIDE target_input "
                        f"{t['target_input']}"
                    )
            hs_report.append(entry)
        rec["hotspots"] = hs_report
        rec["binder_length"] = t["binder_length"]
        # worst-case complex size drives AF2 memory
        rec["max_complex_residues"] = rec["target_residues_resolved"] + t["binder_length"][1]
        rec["status"] = "OK"
        rows.append(rec)

    out = ROOT / "results" / "target_validation.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    # ---- console summary ----
    print(f"{'target':16s} {'task_name':16s} {'chains':10s} "
          f"{'resolved':>8s} {'miss':>5s} {'maxcplx':>8s}  hotspots")
    print("-" * 100)
    for r in rows:
        if r["status"] != "OK":
            print(f"{r['name']:16s} {r['status']}")
            continue
        hs = ",".join(
            f"{h['hotspot']}({h.get('resname','?')}"
            + (f",rsa={h['rel_sasa']}" if h.get("rel_sasa") is not None else "")
            + (",BURIED" if h.get("flag") == "BURIED" else "")
            + ")"
            for h in r["hotspots"]
        ) or "-none-"
        print(f"{r['name']:16s} {r['task_name']:16s} "
              f"{','.join(r['chains_in_file']):10s} "
              f"{r['target_residues_resolved']:8d} {r['target_residues_missing']:5d} "
              f"{r['max_complex_residues']:8d}  {hs}")

    print()
    print(f"targets validated: {sum(1 for r in rows if r['status']=='OK')}/{len(rows)}")
    print(f"largest complex (target+max binder): "
          f"{max(r.get('max_complex_residues',0) for r in rows)} residues")
    if problems:
        print(f"\n{len(problems)} issue(s) found:")
        for p in problems:
            print(f"  - {p}")
    else:
        print("\nno issues found")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
