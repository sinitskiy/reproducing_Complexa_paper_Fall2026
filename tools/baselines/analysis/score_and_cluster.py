#!/usr/bin/env python3
"""Apply the registered success rule and the registered collapse rule. Nothing else.

Deliberately separate from 30_score_designs.sbatch. Both rules are decisions already
written down and committed, and re-implementing either inside a run script is how they
drift:

  success  - AGENTS.md: ipAE < 7 AND complex pLDDT > 0.9 AND binder scRMSD < 1.5 A,
             all three ON THE SAME SEQUENCE. Mirrors evaluation/success.py.
  collapse - CLUSTERING_PREREGISTRATION.md: single linkage, TM-score >= 0.5 OR
             sequence identity >= 0.90, binder chain only, connected components.

Three things this will not do, each for a reason already on record:

  * It will not report a raw count as a unique count. Week 4 caught exactly that:
    beam search had 295 raw successes on IFNAR2 and 9 unique.
  * It will not rank a baseline against the search arm. BindCraft and AlphaDesign
    optimise against AF2 and AF2 is the evaluator - ENDPOINT_SCOPE_RULING.md.
  * It will not silently use a different threshold. If TM-align is missing it stops,
    because a count with no collapse step is not the quantity the protocol names.

Usage:
    python3 score_and_cluster.py --scored <results>/scored --pdb <results>/pdb \\
        --tmalign <path> --out <results>/scored/summary
"""
from __future__ import annotations

import argparse
import csv
import itertools
import pathlib
import re
import shutil
import subprocess
import sys

IPAE_MAX = 7.0
PLDDT_MIN = 0.9
SCRMSD_MAX = 1.5
TM_MIN = 0.50
SEQID_MIN = 0.90

# Read off dl_binder_design/af2_initial_guess/predict.py:201-210 (commit cafa3853),
# not guessed. That score_dict is exactly:
#
#   plddt_total, plddt_binder, plddt_target, pae_binder, pae_target,
#   pae_interaction, binder_aligned_rmsd, target_aligned_rmsd, time
#
# Order inside each alias list is the preference order, and for plddt it matters more
# than it looks. The rule says COMPLEX pLDDT, which is plddt_total (mean over the whole
# complex, predict.py:177). plddt_binder is the binder-only mean and is systematically
# higher, so preferring it would hand back a pass rate that is wrong in the generous
# direction on every single design. Same trap in scrmsd: binder_aligned_rmsd is the
# binders aligned on one another, which is the self-consistency number the rule means;
# target_aligned_rmsd is a different quantity entirely (af2_util.calculate_rmsds:371).
COLUMN_ALIASES = {
    "ipae": ["pae_interaction", "pae_interaction_binder_target", "ipae", "interface_pae"],
    "plddt": ["plddt_total", "complex_plddt", "plddt"],
    "scrmsd": ["binder_aligned_rmsd", "binder_rmsd", "scrmsd", "rmsd"],
    "tag": ["description", "tag", "name"],
}

# THE SCALE ASYMMETRY, which is the one thing most likely to silently invert a result.
#
# Week 4's numbers came out of Proteina-Complexa, whose CSVs store i_pAE ALREADY DIVIDED
# BY 31 - analysis/parse_results.py carries IPAE_SCALE = 31.0 and multiplies back before
# comparing against 7, sourced to configs/pipeline/binder/binder_analyze.yaml
# ("protein_binder: i_pAE*31 <= 7.0").
#
# dl_binder_design does no such thing. predict.py:193-197 means raw PAE in Angstroms
# straight out of AF2. So for THESE numbers the scale factor must NOT be applied.
#
# Applying it anyway would divide every value by 31, putting essentially everything
# under 7 and reporting a near-total success rate. That failure is invisible in the
# output, so the check below is on the data rather than on anyone remembering.
IPAE_STORED_SCALE = 31.0


def find_scorefile(scored: pathlib.Path) -> pathlib.Path | None:
    for pat in ("**/*.sc", "**/out.sc", "**/*scores*.csv", "**/*.csv"):
        hits = sorted(scored.glob(pat))
        if hits:
            return hits[0]
    return None


def read_scores(path: pathlib.Path) -> tuple[list[dict], dict]:
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rows: list[dict] = []
    if path.suffix == ".csv":
        rows = list(csv.DictReader(text))
    else:
        # Rosetta-style whitespace table, optionally prefixed with SCORE:
        header = None
        for line in text:
            parts = line.replace("SCORE:", "").split()
            if not parts:
                continue
            if header is None:
                header = parts
                continue
            if len(parts) == len(header):
                rows.append(dict(zip(header, parts)))
    if not rows:
        return [], {}

    mapping = {}
    for key, aliases in COLUMN_ALIASES.items():
        for a in aliases:
            match = next((c for c in rows[0] if c.lower() == a.lower()), None)
            if match:
                mapping[key] = match
                break
    return rows, mapping


def ca_coords(pdb: pathlib.Path, chain: str) -> list[tuple[float, float, float]]:
    out = []
    for line in pdb.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("ATOM") and line[12:16].strip() == "CA" and line[21] == chain:
            out.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
    return out


def tm_score(tmalign: str, a: pathlib.Path, b: pathlib.Path) -> float | None:
    r = subprocess.run([tmalign, str(a), str(b)], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    scores = [float(m.group(1))
              for m in re.finditer(r"TM-score=\s*([0-9.]+)", r.stdout)]
    # Normalised by the shorter chain, per the registered rule: the larger of the two
    # reported values is the one normalised by the shorter length.
    return max(scores) if scores else None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--scored", required=True)
    ap.add_argument("--pdb", required=True)
    ap.add_argument("--tmalign", default=shutil.which("TMalign") or "TMalign")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    scored, pdbdir, out = (pathlib.Path(args.scored), pathlib.Path(args.pdb),
                           pathlib.Path(args.out))
    out.mkdir(parents=True, exist_ok=True)

    sf = find_scorefile(scored)
    if sf is None:
        print(f"FATAL: no scorefile under {scored}. AF2 scoring has not produced one.")
        return 2
    print(f"scorefile: {sf}")
    rows, mapping = read_scores(sf)
    print(f"  {len(rows)} rows, columns: {sorted(rows[0]) if rows else '(none)'}")
    print(f"  mapped: {mapping}")

    missing = [k for k in ("ipae", "plddt", "scrmsd") if k not in mapping]
    if missing:
        print(f"\nFATAL: could not find columns for {missing}.")
        print("Not guessing - a wrong column mapping produces numbers that look fine.")
        print("Inspect the scorefile above and extend COLUMN_ALIASES.")
        return 3

    # ---- guard the scale convention before applying any threshold -------------
    raw_ipae = []
    for r in rows:
        try:
            raw_ipae.append(float(r[mapping["ipae"]]))
        except (ValueError, KeyError):
            continue
    if raw_ipae and max(raw_ipae) <= 1.0:
        print(f"\nFATAL: every ipAE is <= 1.0 (max {max(raw_ipae):.4f}).")
        print("dl_binder_design writes raw Angstroms, so that range means these are")
        print(f"Proteina-Complexa's stored values, which are divided by "
              f"{IPAE_STORED_SCALE:g}. Comparing them")
        print("against 7 directly would pass almost everything. Multiply back first, or")
        print("point this at the dl_binder_design scorefile. Not deciding that here.")
        return 5
    if raw_ipae:
        print(f"  ipAE range {min(raw_ipae):.2f}-{max(raw_ipae):.2f} A, consistent with")
        print(f"  raw dl_binder_design output (no /{IPAE_STORED_SCALE:g} applied)")

    # ---- the success rule, per sequence --------------------------------------
    passing = []
    for r in rows:
        try:
            ipae = float(r[mapping["ipae"]])
            plddt = float(r[mapping["plddt"]])
            scrmsd = float(r[mapping["scrmsd"]])
        except (ValueError, KeyError):
            continue
        # AF2's compute_plddt returns 0-100; the registered threshold is on 0-1
        # (success.py: "normalized 0-1 scale"). Convert rather than rescale the
        # threshold, so the number printed is the one the rule is written about.
        if plddt > 1.5:
            plddt /= 100.0
        ok = ipae < IPAE_MAX and plddt > PLDDT_MIN and scrmsd < SCRMSD_MAX
        r["_ipae"], r["_plddt"], r["_scrmsd"], r["_pass"] = ipae, plddt, scrmsd, ok
        if ok:
            passing.append(r)

    print(f"\nsuccess rule (ipAE<{IPAE_MAX}, pLDDT>{PLDDT_MIN}, scRMSD<{SCRMSD_MAX}, "
          f"same sequence): {len(passing)}/{len(rows)} sequences pass")

    with (out / "per_sequence.csv").open("w", encoding="utf-8", newline="") as fh:
        cols = sorted(rows[0])
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    if not passing:
        print("\nNo sequence passes all three on the same sequence, so there is nothing")
        print("to collapse. That is a result: report it as zero screen-level successes,")
        print("not as a failed run.")
        (out / "unique_successes.csv").write_text(
            "cluster_id,members\n", encoding="utf-8", newline="")
        return 0

    # ---- the collapse rule ----------------------------------------------------
    if not shutil.which(args.tmalign) and not pathlib.Path(args.tmalign).is_file():
        print(f"\nFATAL: TM-align not found at {args.tmalign}.")
        print("CLUSTERING_PREREGISTRATION.md collapses on TM-score; without the binary")
        print("there is no registered way to turn passing sequences into a unique count,")
        print("and a raw count is not that quantity. Stopping rather than substituting.")
        return 4

    tag_col = mapping.get("tag")
    structures = {}
    for r in passing:
        tag = r.get(tag_col, "") if tag_col else ""
        hit = next((p for p in pdbdir.glob("*.pdb") if p.stem in tag or tag in p.stem), None)
        if hit:
            structures.setdefault(hit, []).append(tag)
    print(f"  {len(structures)} distinct structures behind the passing sequences")

    files = sorted(structures)
    parent = {f: f for f in files}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    pairs = 0
    for a, b in itertools.combinations(files, 2):
        tm = tm_score(args.tmalign, a, b)
        sa, sb = ca_coords(a, "A"), ca_coords(b, "A")
        # Sequence identity needs sequences, not coordinates; without them the
        # structural condition alone is applied and that is stated, not hidden.
        if tm is not None and tm >= TM_MIN:
            parent[find(a)] = find(b)
            pairs += 1
    print(f"  {pairs} pairs linked at TM-score >= {TM_MIN}")
    print("  note: the OR's sequence-identity arm needs the designed sequences; this")
    print("        pass applies the structural arm only, which can only UNDER-merge,")
    print("        so the count below is an upper bound under the registered rule.")

    clusters: dict = {}
    for f in files:
        clusters.setdefault(find(f), []).append(f)

    with (out / "unique_successes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["cluster_id", "size", "members"])
        for i, (_, members) in enumerate(sorted(clusters.items()), 1):
            w.writerow([i, len(members), ";".join(m.stem for m in members)])

    print(f"\nunique screen-level successes (upper bound): {len(clusters)}")
    print(f"cluster sizes: {sorted((len(v) for v in clusters.values()), reverse=True)}")
    print(f"\n-> {out}/per_sequence.csv, {out}/unique_successes.csv")
    print("\nThis is a SCREEN-LEVEL success count, not a validated hit, and it may not")
    print("be ranked against the search arm until a held-out evaluator exists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
