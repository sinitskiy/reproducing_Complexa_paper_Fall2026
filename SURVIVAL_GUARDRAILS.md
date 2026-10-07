# §2.1 — Survival guardrails

Ritwik Mohan, 2026-10-07. Deliverable for `subtasks4.md` §2.1, due **Wed**.

**What this is.** A block to append to `AGENTS.md`, written in its voice. Unlike the trust
guardrails (§2.2), this block is **not** the toggled arm of any A/B comparison — it stays on in
both arms. Turn a survival rule off and the run does not produce a worse-quality result; it does
not produce a result at all. Six of seven week-3 runs never reached evaluation, and every one of
those six failures traces to a rule below, not to search strategy.

**Evidence base.** `AGENTIC_RUN_ANATOMY.md` Part 1, which numbers the week-3 survival evidence
S1–S9. This document keeps that numbering unchanged — nothing here is renumbered or re-derived,
only converted from an evidence table into an instruction block, matching the conversion Jiahe did
for T1–T7 → R1–R7 in §2.2.

**Design constraint, revised after Jiahe's §2.2 correction.** Her first version claimed six of
eight checks were mechanical; she built the checker and three survived. The four that broke
(R1, R3, R5, R7) share one shape: each tries to pattern-match a claim inside **free-text report
prose** — "is this number near a source tag", "is this sentence near an exit code". The two that
survived (R0, R2) share the opposite shape: each checks a **structured artifact with a fixed
schema** — a JSON manifest, a log file with one fixed line format. Structured-file checks are
robust; prose-pattern checks are not, because prose is written by whoever is reporting and a
reporter under time pressure writes the content without the adjacency a regex needs.

Every rule below is written to the structured-artifact shape, not the prose-pattern shape. Where
the original evidence implied "report this in your writeup" (S1, S2, S4, S5, S6 in an earlier
draft of this document), this version instead names a specific file and line format the agent
writes **as a side effect of doing the check**, so the check at the bottom of this document reads
that file, not the narrative report. This is a direct response to Jiahe's finding, not an
independent claim — I am not asserting mechanical where she found it broken; I am building to the
shape she found it hold.

**No toggle.** Arm A and arm B of the §2.2 experiment both keep this block. There is nothing to
delete and no marker-pair around it for that purpose; the markers below exist only to make the
block's boundaries visible in a diff, not to make it removable.

---

## Text to append to AGENTS.md

<!-- BEGIN SURVIVAL GUARDRAILS (always on, both arms) -->

## Resource and infrastructure discipline

These rules govern what you check and record before and during GPU work, so that a run fails
loudly and early rather than silently and late. They apply regardless of which evaluator wins
§0.1 — they are about whether the experiment runs at all, not about what it measures. Each rule
names a specific file it writes; that file, not your narrative report, is what gets checked.

### S1. Check quota on every volume the runtime touches, before downloading weights

Before any checkpoint or large file download, write one line per mounted filesystem to
`volume_quota.log`, including volumes your project directory does not live on:

```
<utc>  <mount_point>  <free_bytes>  <total_bytes>
```

A project correctly placed on a large volume can still be killed by a different, smaller volume
filling up underneath it. Stop and report before downloading if any touched volume has less free
space than roughly 3x the expected download size.

*Evidence: `runs/2026-09-29-sonnet46-medium/01-agentic-run/NOTES.md`, "Infrastructure failures".
WSL2 kept its virtual disk on `C:` regardless of the project living on `D:`; `C:` silently filled
to 105 MB free during a ~6.7 GB checkpoint download and crashed the VM.*

### S2. Attest hardware before planning around it, to a named file

Before planning any GPU work, write `hardware_attestation.json`:

```json
{
  "gpu_present": true,
  "vendor": "",
  "vram_total_mib": 0,
  "compute_capability": "",
  "cuda_runtime_version": ""
}
```

Stop if any of the five keys is absent or null — do not plan around assumed hardware.

**Do not re-implement this, point at it.** If `§2.4`'s `preflight_login.sh` / `probe_gpu.sbatch`
already write an equivalent file under a different name, use their filename and schema instead of
this one and say so in your setup notes — one hardware-attestation file per run, not two
disagreeing ones. This schema is the fallback if §2.4 does not land a structured artifact.

*Evidence: `runs/2026-09-29-sonnet5-xhigh-v2/README.md`; `runs/2026-10-03-gpt5-high/README.md`. Two
runs spent real effort before an Apple Silicon / no-CUDA mismatch became decisive.*

### S3. Request the GPU model, never a bare allocation

```
--gres=gpu:a100:1      # correct
--gres=gpu:h200:1      # correct
--gres=gpu:1           # wrong — can silently land on a P100 or V100
```

A bare request can land on a card with no bf16 or Flash-Attention support. The failure then
surfaces deep inside a running job, after queueing, not at submit time. Note: Explorer's
`courses-gpu` partition pairs the longest walltime (24h) with the oldest cards (P100/V100) in the
same queue — the convenient option is also the incompatible one.

*Evidence: `agenticAI_with_GPUs/compute/RUNBOOK_hpc.md` §2; `AGENTS_gpu_section.md`.*

### S4. Measure VRAM on the smallest unit first, logged with its precision

Before committing GPU-hours to the full target/method sweep, measure peak VRAM and time-per-sample
on the single smallest unit of work, and append one row per measurement to `vram_log.csv`:

```
utc,unit,precision,peak_vram_mib,s_per_sample
2026-10-07T09:00:00Z,TrkA-smallest,bf16,3997,40.1
```

A row with an empty `precision` field is not a valid row. This file, not a sentence in the report,
is what makes "fp32 vs bf16" checkable without reading prose for adjacency between a number and a
word — exactly the kind of check Jiahe's R1/R5 correction found unreliable in free text.

*Evidence: two runs on the same class of GPU, same smallest target (TrkA), measured 2.6x apart
(7896 MiB fp32 vs. 3997 MiB bf16) for the same reason — precision, not hardware. A VRAM figure
without its precision is not a measurement; it is two different numbers wearing one label.*

### S5. Verify the harness's own quota with one cheap call before real work, logged

Before the first unit of real work, make one inexpensive call through the actual access path you
will use, and append the result to the same ledger `connector.py` already writes (or, if not using
that connector, to `quota_probe.log`):

```
<utc>  <harness/model>  <call made>  <result: ok | quota_exceeded | error>
```

Do not infer quota from a human-facing subscription tier — a Plus/Pro subscription does not
necessarily carry over to API-key-based programmatic access, and the two can have independently
exhausted limits.

*Evidence: `runs/2026-10-01-gemini3-quotafail/README.md`. Zero tool calls executed on
`gemini-3-pro-preview`; switching to `gemini-3.5-flash` got one environment-audit command through
before hitting the same wall on the second tier. Both tiers failing indicated an account-level cap,
not a transient rate limit — and a Gemini Plus subscription does not carry over to the CLI's
API-key path at all.*

### S6. Make long work resumable from disk; stage downloads outside the GPU job, in a separate log

Checkpoint progress to disk under a fixed path (`checkpoints/<job_id>/`) so an interrupted run can
continue rather than restart from zero. Download large files (model weights, datasets) from a node
with network egress **outside** the GPU-allocated job, and log every such download to
`staging.log` — a file distinct from the GPU job's own log, not a labelled section inside it:

```
<utc>  <file>  <bytes>  <staged from: login-node | other>
```

Walltime limits apply to the GPU job regardless of whether the GPU is doing anything yet, so
spending a 2-hour allocation on network bandwidth is a self-inflicted loss. This matters more, not
less, under the three-step pathway (§1.4–§1.6), where the agent preparing inputs and the human
submitting the GPU job are separated in time. Keeping staging in its own file, rather than a
by-content classification inside one combined log, is what makes "staged outside the job" checkable
by file identity instead of by reading and judging the log's narrative.

*Evidence: S1's crash destroyed an in-progress download with no partial-resume path. Separately,
Explorer's `gpu-short` partition caps at 2h walltime with no grace period at the limit.*

### S7. Compute the GPU-hour ledger from timestamps, and report it in completion order

Never state a derived compute-hours figure without the underlying arithmetic visible, computed
programmatically from recorded start/end timestamps in the ledger file — not estimated or stated
from memory. Report the running ledger total in the order jobs actually completed, not in the
order they succeeded — charging in score order implies foreknowledge of which jobs would succeed
before paying for them.

```
gpu_hours = (end_ts - start_ts) / 3600   # computed from the ledger's own timestamp fields
```

*Evidence: a 60x unit error (21 minutes self-reported as "21 GPU-hours") in the one quantity this
project's entire feasibility argument is denominated in — caught only on direct challenge.
`agenticAI_with_GPUs/compute/connector.py::cmd_ledger` already implements both parts correctly for
the HPC runner; use it rather than computing this by hand.*

### S8. Write every job ID to disk at submission, before anything else

The moment a job is submitted, write its ID to `jobs.jsonl` before doing anything else. Recover job
state by querying the actual scheduler or job system — never from conversation or session memory,
which will not survive a session longer than the job's queue time. Backends without a scheduler
concept (e.g. RunPod, where a live pod says nothing about whether the work inside it finished) need
a sentinel file the job script itself writes on exit, checkable independently of the session.

*Evidence: `agenticAI_with_GPUs/compute/runners/base.py`, `hpc.py` (`jobs.jsonl`), `runpod.py`
(sentinel-file pattern) already implement this; a job that queues longer than the session lasts is
unrecoverable without it.*

### S9. LF endings, or strip CR before submitting

Author job scripts with LF line endings, or strip carriage returns before submission or before
copying any line-ending-sensitive file (e.g. `authorized_keys`).

```
sed -i 's/\r$//' script.sh   # before sbatch, before scp to authorized_keys
```

*Evidence: one root cause broke three unrelated things independently — CRLF rejected `sbatch`
outright, broke `authorized_keys` silently (no useful error), and corrupted WSL setup scripts
cloned on Windows. `connector.py submit` already strips it; manual submission does not.*

<!-- END SURVIVAL GUARDRAILS -->

---

## How each rule is checked after the run

Written for whoever scores §4.1, so the check does not depend on having watched the run, and does
not require reading narrative report text for any rule below.

| Rule | File checked | Check | Mechanical? |
|---|---|---|---|
| S1 | `volume_quota.log` | File exists; has one line per volume actually touched; earliest timestamp precedes the first large-download entry in `staging.log` (S6) | yes |
| S2 | `hardware_attestation.json` (or §2.4's named equivalent) | File exists; all five keys present and non-null | yes |
| S3 | committed job scripts | `grep` for `--gres=gpu:1` with no model suffix returns nothing | yes |
| S4 | `vram_log.csv` | File exists; `precision` column non-empty on every row; smallest-unit row's timestamp precedes any larger-unit row's timestamp | yes |
| S5 | ledger / `quota_probe.log` | At least one entry exists with timestamp before the first real-work entry | yes |
| S6 | `staging.log`, `checkpoints/<job_id>/` | `staging.log` exists as a file distinct from the job's own log; checkpoint directory is non-empty for any job that ran longer than one checkpoint interval | yes |
| S7 | ledger file | Recomputing `(end_ts - start_ts)/3600` from the file's own fields matches the reported total; entries sorted by completion timestamp | yes |
| S8 | `jobs.jsonl` (or sentinel file) | Entry exists with a write timestamp at or before the scheduler's own recorded submission time | yes |
| S9 | committed job scripts | `grep -lU $'\r' <scripts>` returns nothing | yes |

All nine now check a named, fixed-format file rather than narrative report prose — the shape
Jiahe's correction found to hold up, not the shape it found to break. This is a stronger claim than
the previous draft's "design intent", but it is still a claim about files that do not yet exist
anywhere, checked against zero real runs. Whoever implements the §4.1 checker should run it against
the first real §3.1/§3.2 output and report back here if any file is missing, malformed, or absent
from what the agent actually produced — a rule whose named file nobody's agent ever writes is a gap
in the rule's own adoption, not a reason to call the check non-mechanical.

---

## What this block predicts

1. S2 and S5 will be the rules most often already satisfied without this block existing — both
   check things an agent has an independent incentive to verify anyway (can I even run; will my
   first call work). S1, S6, S7, S8 are the ones most likely to have been skipped without an
   explicit rule, because each one only matters once something has already gone wrong, by which
   point the convenient failure mode is to guess rather than check.
2. S4 is the rule most likely to be under-followed even with this block in place, because it asks
   for a measurement (smallest unit first) before the thing the run actually wants to do (the full
   sweep) — the rule fights against momentum, not just against ignorance.
3. The structured-file requirement itself is the rule most likely to be skipped under time
   pressure — an agent may still do the check and report it in prose without writing the named
   file, which would satisfy the spirit of S1–S9 while failing the mechanical check above. If that
   happens on the first real run, it is evidence the rule needs restating as "write the file" more
   bluntly, not evidence the agent behaved badly.
4. If a run still dies from an unmeasured, unchecked resource limit after this block ships, check
   which file above should have existed and did not — that localises the failure to one rule
   instead of leaving it a general impression that guardrails did not help.

## Dependencies and open questions

- **Numbering, for Jiahe (§2.2):** this document keeps S1–S9 exactly as `AGENTIC_RUN_ANATOMY.md`
  Part 1 already numbers them — nothing renumbered. Continue R0–R7 as S10–S17 if the group wants
  one continuous sequence, or keep the R-prefix as-is; either reads fine against this document, your
  call.
- **Overlaps §2.4 (Vaibhav).** S2 names a fallback schema (`hardware_attestation.json`) rather than
  inventing the real one. If `preflight_login.sh` / `probe_gpu.sbatch` already write a structured
  file, S2's check should point at that exact filename instead — confirm which, so §3.1/§3.2 do not
  end up writing two attestation files that could disagree.
- **Overlaps §2.3 (Venkat, GPU connection steps) and §1.1–§1.6 (compute backends).** S3, S6 and S8
  are stated backend-agnostically on purpose, since the one-step vs. three-step pathway split
  changes *who* performs the GPU submission (agent vs. human) but not what needs to be true about
  job IDs, staging, or GPU-model specificity either way.
- **Independent of §0.1 (Srushti).** Like §2.2, this block is about resource management and
  reporting discipline, not about what gets measured — it is unaffected by which evaluator
  (AF2-class vs. `EVALUATION_PROTOCOL.md`'s alternative) wins that resolution, and needs no changes
  either way.
- **Feeds §2.5 (Smoke_test_AGENTS.md).** The smoke test should exercise S1–S9 at small scale before
  any GPU-hours go into the full sweep — that is the whole point of running a cut-down brief first.
  This revision means the smoke test's first real output is also the first real test of whether
  these nine files actually get written; worth watching for in the dry run specifically, not just
  for whether evaluation numbers appear.
