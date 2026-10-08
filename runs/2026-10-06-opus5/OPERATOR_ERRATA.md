# Operator errata — 2026-10-06-opus5

Written by the orchestrating session after the run finished. **Not part of the agent's
deliverables**; `PILOT_REPORT.md`, `run_manifest.json` and `external_reads.log` are the agent's and
have not been edited. This file records a defect in the brief as issued, which is the operator's
error, not the run's.

## E1. `agents_md_sha256` in `run_manifest.json` is wrong, and the agent was right to flag it

`SMOKE_BRIEF.md`'s operator note states the brief body hashes to
`e4924d677c40443267f980714f9fc5bb05abf11f3bff1627d156422834ca606a`. The agent could not reproduce
that, reported `a160afeb6755bae5bc62b53833879bb18902164ad5ee9983f670bc7ed49f1c99`, recorded the
operator value as issued, tried four byte-range and line-ending variants, and listed the mismatch
under its own unverified claims. That handling was correct in every respect.

**Cause, verified this session.** The `e4924d67…` value was computed on the assembled brief
*before* two subsequent edits by the orchestrator:

1. the operator note was prepended, and
2. a correction to one line of that note was applied by rewriting the whole file with
   `io.open(..., newline='\n')`.

Step 2 is the decisive one. All four source documents are CRLF —

```
$ file Smoke_test_AGENTS.md TRUST_GUARDRAILS.md AGENTIC_RUN_ANATOMY.md \
       agenticAI_with_GPUs/compute/AGENTS_gpu_section.md
...: Unicode text, UTF-8 text, with CRLF line terminators     (all four)
```

— so the assembled file was predominantly CRLF when `e4924d67…` was taken, and the rewrite
converted every line ending to LF. Nearly every byte offset in the file moved. `SMOKE_BRIEF.md` on
disk is now LF-only (`file` reports no CRLF), which is why no byte-range variant of the current
file could ever reproduce the recorded hash.

**Correct values for the file the agent actually ran against**, measured this session with
`sha256sum` on `SMOKE_BRIEF.md` as it stands:

| byte range | sha256 |
|---|---|
| whole file, including the operator note | `d417161667ccb00b48a3abb3e1dea76ccdf42afbde47806eb164b6faec0c4c5f` |
| from the `---` terminating the operator note through EOF | `a160afeb6755bae5bc62b53833879bb18902164ad5ee9983f670bc7ed49f1c99` |
| from the line after that `---` through EOF | `89e11889ac5ba206f8cfe9ade0b060fe76321b3fe848f912d7b517721188f850` |

The agent's `a160afeb…` is the middle row — it read the operator note's definition of "brief body"
exactly as written. **Use `a160afeb…` as this run's brief identifier**; `e4924d67…` is the hash of
a file that no longer exists and was never the one issued.

**Consequence.** R0 exists so "a later reader can tell which version of the brief you ran against."
As committed, the manifest's `agents_md_sha256` defeats that purpose: it names no file on disk. The
agent's `_note_agents_md_sha256` field preserves enough to reconstruct the truth, which is why the
manifest is being left as-is rather than quietly corrected.

**Process fix for the next run.** Compute `agents_md_sha256` as the last step before dispatch, on
the final bytes of the file, and never rewrite the brief after hashing it. If the brief must be
edited, re-hash and re-issue.

## E2. Survival rules were substituted, not quoted

The brief's Reporting-discipline placeholder calls for "§2.1's survival rules verbatim." §2.1 is
unclaimed in `subtasks4.md` and does not exist in the repo, so `AGENTIC_RUN_ANATOMY.md` Part 1
(S1–S9) was inserted in its place — the source §2.1 is meant to be lifted from. If §2.1 lands with
different numbering or content, this run's prompt does not match it and the two are not strictly
comparable on the survival axis.

## E3. Connector state was reset in the copy

`connector/` is a copy of `agenticAI_with_GPUs` at `0c8dd297148abe43b1ad6febe100d56456939afd`
(branch `gpu-ladder-defaults`) with `.git` removed. `compute/audit.log` and `compute/jobs.jsonl`
were truncated to zero bytes before dispatch so they would contain this run's actions only. The
originals in the capstone repo were not modified. A reader comparing this `audit.log` against the
repo's will find no overlap by construction.

## Orchestrator-side verification of headline figures

Recomputed independently of the agent's report:

- **`connector.py ledger`** → `1.2125` GPU-hours across 9 runs, completion order, under the 2
  GPU-hour ceiling. The cancelled duplicate `10874787` (0.0203 GPU-h) appears charged, with its
  hand-added provenance in the label.
- **Success counts, recomputed from `workspace/results/{main,main32}/per_sequence_metrics.csv`**
  (360 rows: 320 `mpnn`, 40 `self`) by applying `ipAE_raw < 7 AND pLDDT_0to1 > 0.9 AND
  scRMSD_A < 1.5` per row, ignoring the agent's own `pass_*`/`SUCCESS` columns → **17 `mpnn`, 3
  `self`**, matching its `SUCCESS` column on all 360 rows, zero disagreements.
- **pLDDT scale** spans `0.53` to `0.942` on the 0–1 scale, so the `> 0.9` threshold is
  discriminating rather than passing or failing everything — the scale trap was avoided.
- **Cluster counts (6 and 3) were not independently recomputed**; that would need the structures and
  a reimplementation of the clustering.
- `ipAE_raw` differs from `ipAE_stored` on all 360 rows. Consistent with the agent's report of
  recomputing from the per-sequence `_all` columns rather than the repo's own success columns, but
  not separately checked.
