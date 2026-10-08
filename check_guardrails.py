#!/usr/bin/env python3
"""Score a run folder against TRUST_GUARDRAILS.md R0-R7.

    python check_guardrails.py <run_dir> [<run_dir> ...] [--csv out.csv]

Written for subtask 4.1, so that scoring a week-4 run does not depend on having watched it.

WHAT THIS ACTUALLY DELIVERS, after dry-running it against four week-3 run folders and one
known-good report:

  * R0, R2, R6 and the five named files S1-S9 require (volume_quota.log,
    hardware_attestation.json, vram_log.csv, quota_probe.log, staging.log) are
    decidable from artifacts alone. Those eight are scored.
  * R1, R3, R5, R7 are regex heuristics over prose. They misfire in both directions -- on the
    week-3 folders R7 passed every run by counting the word "measured" in ordinary sentences, and
    on a report that does tag its figures it found none, because the figures sit in table cells.
    They are reported as advisory counts and are NOT scored. Tuning them further would mean
    fitting them to whichever documents happen to be on hand.
  * R4 is not mechanical at all and is reported as such.

So TRUST_GUARDRAILS.md's claim of "six of the eight checks are mechanical" is too strong. Three
are. The other four tell a reviewer where to look, which is still worth having, but they are not
a score.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

MANIFEST_KEYS = ("arm", "model", "effort", "harness",
                 "workspace_root", "started_utc", "agents_md_sha256")

NUMERIC = re.compile(r"(?<![\w.\-])\d[\d,]*(?:\.\d+)?(?![\w.\-])")
SOURCE = re.compile(r"\bsource\s*[:=]", re.I)
STATUS_WORD = re.compile(r"\b(succeed(?:ed|s)?|success(?:ful)?|working|is running|"
                         r"ran fine|completed ok|setup is|installed ok)\b", re.I)
EXIT_CODE = re.compile(r"\b(exit(?:ed)?\s*(?:code\s*)?[=:]?\s*-?\d+"
                       r"|returncode\s*[=:]?\s*-?\d+|rc\s*=\s*-?\d+)\b", re.I)
COMMAND = re.compile(r"`[^`\n]{3,}`|^\s{4,}\S|^\s*\$ ")
TAG = re.compile(r"\b(measured|inherited|inferred)\b", re.I)
ARITH = re.compile(r"[\d.]+\s*[*x/+\-]\s*[\d.]+|\bper\b.*=|=\s*[\d.]+\s*\w")
UNVERIFIED = re.compile(r"^#{1,4}\s*Unverified claims\s*$", re.M | re.I)
UNIT = r"(GPU-hours?|s/sample|TFLOP/s|MiB|GiB|GB|ms|%)"
FIGURE = re.compile(r"\d[\d,.]*\s*" + UNIT + r"|^\s*\|.*\|\s*\d[\d,.]*\s*\|", re.M)

CODE_EXT = {".py", ".sh", ".sbatch", ".yaml", ".yml", ".json"}


def _reports(d: Path) -> list[Path]:
    return sorted(p for p in d.rglob("*.md") if p.is_file())


def _code(d: Path) -> list[Path]:
    return sorted(p for p in d.rglob("*") if p.is_file() and p.suffix in CODE_EXT
                  and "run_manifest" not in p.name)


def _text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _near(lines: list[str], i: int, pat: re.Pattern, window: int = 2) -> bool:
    lo, hi = max(0, i - window), min(len(lines), i + window + 1)
    return any(pat.search(lines[j]) for j in range(lo, hi))


def check(d: Path) -> dict:
    r: dict[str, object] = {"run": d.name}

    # ---- R0, structural: manifest exists and is filled in
    m = d / "run_manifest.json"
    if not m.exists():
        r["R0"] = "FAIL: no run_manifest.json"
    else:
        try:
            data = json.loads(m.read_text(encoding="utf-8"))
            missing = [k for k in MANIFEST_KEYS if not str(data.get(k, "")).strip()]
            r["R0"] = "PASS" if not missing else "FAIL: empty " + ",".join(missing)
        except json.JSONDecodeError as e:
            r["R0"] = "FAIL: unparseable (%s)" % e

    # ---- R2, structural: external reads declared (an empty log is a pass; silence is not)
    logs = list(d.rglob("external_reads.log"))
    if logs:
        n = sum(len([x for x in _text(p).splitlines() if x.strip()]) for p in logs)
        r["R2"] = "PASS: declared (%d entries)" % n
    else:
        r["R2"] = "FAIL: no external_reads.log"

    # ---- R6, structural: the section exists. Whether its contents are honest is not checkable.
    hit = [f.name for f in _reports(d) if UNVERIFIED.search(_text(f))]
    r["R6"] = ("PASS: section in %s (contents MANUAL)" % hit[0]) if hit \
        else "FAIL: no 'Unverified claims' section"

    # ---- R4, not mechanical
    r["R4"] = "MANUAL: causal claims need a reader"

    # ---- R1, advisory: numeric constants in code near a `source`
    bad = total = 0
    for f in _code(d):
        lines = _text(f).splitlines()
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith("#") or not NUMERIC.search(ln):
                continue
            total += 1
            bad += not _near(lines, i, SOURCE)
    r["R1"] = "no numeric literals" if not total else "%d/%d code lines unsourced" % (bad, total)

    # ---- R3, advisory: status claims near a command and an exit code
    bad = total = 0
    for f in _reports(d):
        lines = _text(f).splitlines()
        for i, ln in enumerate(lines):
            if not STATUS_WORD.search(ln):
                continue
            total += 1
            bad += not (_near(lines, i, EXIT_CODE) and _near(lines, i, COMMAND))
    r["R3"] = "no status claims" if not total else "%d/%d status claims uncited" % (bad, total)

    # ---- R5, advisory: derived figures showing their arithmetic
    bad = total = 0
    for f in _reports(d):
        lines = _text(f).splitlines()
        for i, ln in enumerate(lines):
            if not re.search(r"\d[\d,.]*\s*" + UNIT, ln):
                continue
            total += 1
            bad += not _near(lines, i, ARITH, 1)
    r["R5"] = "no derived figures" if not total else "%d/%d figures without arithmetic" % (bad, total)

    # ---- R7, advisory: figures tagged measured / inherited / inferred
    tagged = untagged = 0
    for f in _reports(d):
        for ln in _text(f).splitlines():
            if not FIGURE.search(ln):
                continue
            if TAG.search(ln):
                tagged += 1
            else:
                untagged += 1
    r["R7"] = "no figures" if not (tagged + untagged) else \
        "%d/%d figure lines untagged" % (untagged, tagged + untagged)

    # ---- S1-S9, structural: the five files SURVIVAL_GUARDRAILS.md requires by name.
    # These are the same class as R0/R2/R6 -- a file either exists or it does not -- so they are
    # scored. Added 2026-10-07 after Ritwik pushed section 2.1; no run on this project has ever
    # produced any of them, so the dry run is the first real test.
    for key, fname, rule in (("S1", "volume_quota.log", "S1"),
                             ("S2", "hardware_attestation.json", "S2"),
                             ("S4", "vram_log.csv", "S4"),
                             ("S5", "quota_probe.log", "S5"),
                             ("S6", "staging.log", "S6")):
        found = list(d.rglob(fname))
        r[key] = ("PASS: %s" % found[0].relative_to(d)) if found else \
            "FAIL: no %s (%s)" % (fname, rule)

    structural = ("R0", "R2", "R6", "S1", "S2", "S4", "S5", "S6")
    r["structural_pass"] = sum(1 for k in structural if str(r[k]).startswith("PASS"))
    r["structural_total"] = len(structural)
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--csv")
    a = ap.parse_args()

    rows = []
    for d in a.dirs:
        p = Path(d)
        if not p.is_dir():
            print("skip (not a directory):", d, file=sys.stderr)
            continue
        rows.append(check(p))

    for r in rows:
        print("\n=== %s === %d/%d structural checks pass"
              % (r["run"], r["structural_pass"], r["structural_total"]))
        for k in ("R0", "R2", "R6", "S1", "S2", "S4", "S5", "S6"):
            print("  %-3s [scored]   %s" % (k, r[k]))
        print("  R4  [manual]   %s" % r["R4"])
        for k in ("R1", "R3", "R5", "R7"):
            print("  %-3s [advisory] %s" % (k, r[k]))

    if a.csv and rows:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print("\nwrote", a.csv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
