# §2.4 — Preflight / environment checks: the attestation-capture gap

## What already exists (built by Venkat for §1/§1.4)
- `agenticAI_with_GPUs/compute/preflight_login.sh` — real, working login-node survey
  (partitions, QOS, storage, egress, toolchain). Prints to stdout only.
- `agenticAI_with_GPUs/compute/probe_gpu.sbatch` — real, working GPU probe (nvidia-smi,
  torch/CUDA check, timed matmul). Prints to stdout only.
- `runs/2026-10-07-opus5/.../jobs/gpu01_attest.sbatch` — a more complete per-run attestation,
  used for the actual Oct 7 full run (job 10891301). Builds a real Python dict and prints it
  as JSON via `json.dumps`.

## The gap
None of these three scripts write their output to a dedicated, structured file. The only
record of gpu01_attest's real JSON output is two near-duplicate markdown tables, hand-
transcribed into `RUN_REPORT.md` and `findings_so_far.md`. The raw Slurm `.out` log for job
10891301 was never preserved under version control. This means:

- Jiahe's `TRUST_GUARDRAILS.md` R0 (`run_manifest.json`) deliberately omits hardware fields,
  explicitly deferring to preflight/§2.4 -- but nothing currently produces a file R0 could
  reference.
- R1 ("every constant carries its source") is satisfied in prose, but not in a form any
  future script could consume without re-parsing markdown.

## Fix delivered here
`gpu_attestation.json` in this run's folder, hand-reconstructed from the verified prose
report (source field cites exactly where each value came from, since no raw log survives).
Going forward, `gpu01_attest.sbatch` should redirect its JSON block to a dedicated
`gpu_attestation_<job_id>.json` via `tee`, so this reconstruction step is never needed again --
one-line fix, suggested diff:

```diff
  print(json.dumps(d, indent=2))
+ with open(f"gpu_attestation_{os.environ['SLURM_JOB_ID']}.json", "w") as f:
+     json.dump(d, f, indent=2)
```

## Verification of the data reconstructed here
Cross-checked against both RUN_REPORT.md and findings_so_far.md independently -- all fields
agree between the two, which is evidence (not proof) that neither transcription introduced
an error, since they'd need to agree by coincidence otherwise.

## Tool provided for future runs: `compute_attestation_extract.py`

A script is included at the repo root (`compute_attestation_extract.py`) that parses a
`gpu01_attest.sbatch` `.out` log and extracts its embedded JSON block into a standalone,
machine-readable file — `gpu_attestation.json` — plus the Slurm job ID, host, and partition
pulled from the same log's allocation header.

**This was not run against this run's data**, since job 10891301's raw `.out` log was never
preserved under version control (see above — `gpu_attestation.json` for this run was instead
hand-reconstructed from the verified markdown tables in `RUN_REPORT.md` and
`findings_so_far.md`). It is provided for future runs, once `gpu01_attest.sbatch` is updated
to actually commit its `.out` log, or once the suggested `tee`-to-file fix above is applied.

Usage once a real log is available:

```bash
python3 ../tools/compute_attestation_extract.py <path_to_gpu01_attest_out_log> gpu_attestation.json
```
