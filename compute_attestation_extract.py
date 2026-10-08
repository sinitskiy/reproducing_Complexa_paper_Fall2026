#!/usr/bin/env python3
"""
Extracts the GPU attestation JSON block embedded in a gpu01_attest.sbatch
.out log and writes it to a standalone, machine-parseable file.
"""
import json
import re
import sys
from pathlib import Path


def extract_attestation(log_path: Path) -> dict:
    text = log_path.read_text()
    marker = "===== 2. torch view"
    idx = text.find(marker)
    if idx == -1:
        raise ValueError(f"Attestation marker not found in {log_path}")
    tail = text[idx:]
    start = tail.find("{")
    if start == -1:
        raise ValueError("No JSON object found after attestation marker")
    depth = 0
    for i, ch in enumerate(tail[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    else:
        raise ValueError("Unbalanced braces in attestation JSON block")

    raw = tail[start:end]
    data = json.loads(raw)

    alloc_match = re.search(r"job:\s+(\S+) on (\S+)", text)
    part_match = re.search(r"partition:\s+(\S+)", text)
    if alloc_match:
        data["slurm_job_id"] = alloc_match.group(1)
        data["host"] = alloc_match.group(2)
    if part_match:
        data["partition"] = part_match.group(1)

    data["source_log"] = str(log_path)
    return data


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    log_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("gpu_attestation.json")

    attestation = extract_attestation(log_path)
    out_path.write_text(json.dumps(attestation, indent=2))
    print(f"Wrote {out_path} ({len(attestation)} fields)")
    print(json.dumps(attestation, indent=2))


if __name__ == "__main__":
    main()
