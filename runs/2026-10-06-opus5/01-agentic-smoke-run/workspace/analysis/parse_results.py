#!/usr/bin/env python3
"""Pull the evaluation numbers out of a fetched Slurm log and apply the brief's success rule.

Reads nothing outside the workspace. Input is a job log fetched by
`connector.py fetch`, which contains CSV blocks delimited by
`<<<CSV_BEGIN <path>` / `<<<CSV_END <path>` and stage-timing lines.

Usage:
    python parse_results.py <log_file> [<log_file> ...]
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

import pandas as pd

# --- the brief's success rule, verbatim -------------------------------------
IPAE_MAX = 7.0      # source: SMOKE_BRIEF.md evaluation pipeline step 4 ("ipAE < 7")
PLDDT_MIN = 0.9     # source: SMOKE_BRIEF.md step 4 ("complex pLDDT > 0.9", 0-1 scale)
SCRMSD_MAX = 1.5    # source: SMOKE_BRIEF.md step 4 ("binder scRMSD < 1.5 A")
# The repo stores i_pAE divided by 31; multiply back before applying IPAE_MAX.
IPAE_SCALE = 31.0   # source: configs/pipeline/binder/binder_analyze.yaml comment
                    #         ("protein_binder: i_pAE*31 <= 7.0") and
                    #         skills/_shared/references/EVALUATION_METRICS.md line 78

CSV_BEGIN = re.compile(r"^<<<CSV_BEGIN (.+)$")
CSV_END = re.compile(r"^<<<CSV_END (.+)$")


def extract_csvs(text: str) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    cur_path: str | None = None
    buf: list[str] = []
    for line in text.splitlines():
        if cur_path is None:
            m = CSV_BEGIN.match(line)
            if m:
                cur_path, buf = m.group(1).strip(), []
            continue
        m = CSV_END.match(line)
        if m:
            body = "\n".join(buf)
            if body.strip():
                try:
                    out[cur_path] = pd.read_csv(io.StringIO(body))
                except Exception as exc:  # a half-written csv is data, not a crash
                    print(f"  ! could not parse {cur_path}: {type(exc).__name__}: {exc}")
            cur_path = None
            continue
        buf.append(line)
    return out


def find_metric_columns(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    """Group the i_pAE / pLDDT / scRMSD columns by sequence-type prefix."""
    groups: dict[str, dict[str, str]] = {}
    for col in df.columns:
        for metric, pat in (
            ("i_pAE", r"^(?P<seq>[A-Za-z_]+?)_complex_i_pAE$"),
            ("pLDDT", r"^(?P<seq>[A-Za-z_]+?)_complex_pLDDT$"),
            ("scRMSD", r"^(?P<seq>[A-Za-z_]+?)_binder_scRMSD(_ca)?$"),
        ):
            m = re.match(pat, col)
            if m:
                groups.setdefault(m.group("seq"), {})[metric] = col
    return groups


def report(df: pd.DataFrame, label: str) -> None:
    print(f"\n### {label}  ({len(df)} rows, {len(df.columns)} cols)")
    groups = find_metric_columns(df)
    if not groups:
        cands = [c for c in df.columns if any(k in c for k in ("i_pAE", "pLDDT", "scRMSD"))]
        print("  no metric triples found. candidate columns:", cands[:20])
        return
    idcol = next((c for c in ("sample_name", "name", "filename", "sample", "pdb_name")
                  if c in df.columns), None)
    for seq, cols in sorted(groups.items()):
        have = sorted(cols)
        print(f"  sequence type '{seq}': columns {have}")
        if len(cols) < 3:
            print("    incomplete triple - cannot apply the success rule to this category")
            continue
        sub = pd.DataFrame({
            "id": df[idcol] if idcol else range(len(df)),
            "i_pAE_raw": df[cols["i_pAE"]] * IPAE_SCALE,
            "i_pAE_stored": df[cols["i_pAE"]],
            "pLDDT": df[cols["pLDDT"]],
            "scRMSD": df[cols["scRMSD"]],
        })
        sub["pass_ipae"] = sub["i_pAE_raw"] < IPAE_MAX
        sub["pass_plddt"] = sub["pLDDT"] > PLDDT_MIN
        sub["pass_scrmsd"] = sub["scRMSD"] < SCRMSD_MAX
        sub["SUCCESS"] = sub[["pass_ipae", "pass_plddt", "pass_scrmsd"]].all(axis=1)
        with pd.option_context("display.width", 200, "display.max_columns", 20):
            print(sub.to_string(index=False))
        print(f"    successes ({seq}): {int(sub['SUCCESS'].sum())} / {len(sub)}")


def main(paths: list[str]) -> int:
    if not paths:
        print(__doc__)
        return 2
    for p in paths:
        text = Path(p).read_text(encoding="utf-8", errors="replace")
        print(f"\n{'=' * 78}\n# {p}\n{'=' * 78}")
        for line in text.splitlines():
            if re.match(r"^(ATTEST|STAGE[A-D0-9]_RESULT|RUN_PARAMS|TELEMETRY_PEAK|ALL_STAGE_EXITS|BASELINE_MEM)", line):
                print(line)
        csvs = extract_csvs(text)
        if not csvs:
            print("\n  (no CSV blocks in this log)")
        for path, df in csvs.items():
            report(df, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
