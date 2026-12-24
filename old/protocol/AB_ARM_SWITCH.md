# The A/B arm switch, made usable — and what it does not test

*Jiahe Cao, 2026-10-30. Deliverables: `AGENTS-armA.md`, `AGENTS-armB.md`, both in this folder.*

## Why this was needed

`protocol/TRUST_GUARDRAILS.md` defines the A/B comparison and says how to toggle it:

> **How to toggle.** Arm A: delete everything between the two marker comments. Arm B: leave it in.

**There are no marker comments in `AGENTS.md`.** The block was merged as a plain `## Reporting
discipline` section between `## Compute accounting` and `## Survival rules`, and the two
`<!-- BEGIN/END TRUST GUARDRAILS -->` lines the protocol file wraps it in were dropped on the way.
So switching arms has required finding the boundary by hand, and nobody has.

The record agrees: `main` holds two `run_manifest.json` files, `runs/2026-10-06-opus5/` and
`runs/2026-10-07-opus5/`, and both read `"arm": "B"`. **Arm A has never been run.** The 2026-10-25
run has no manifest at all.

## What these two files are

| File | Bytes | Contents |
|---|---|---|
| `AGENTS-armB.md` | 20,979 | Today's `AGENTS.md` with the two markers restored around the existing block. Nothing else changed |
| `AGENTS-armA.md` | 13,640 | The same file with everything between the markers removed |

The block is 157 lines and holds R0–R8. Survival rules S1–S9 and S11–S16 are outside it and are
identical in both arms, which is what `AGENTIC_RUN_ANATOMY.md` requires: "Survival rules stay on in
both arms of any A/B comparison. Trust rules are the arm."

## Verification

Run 2026-10-30, six checks, all passing:

| Check | Result |
|---|---|
| arm A contains no R rules | PASS — zero matches for `### R<n>.` |
| arm B keeps all nine | PASS — R0, R1, R2, R3, R4, R5, R6, R7, R8 |
| survival rules identical across arms | PASS — 15 rules, S1–S9 and S11–S16, same list both sides |
| **deleting arm B's marked block reproduces arm A exactly** | PASS — both 13,594 bytes after stripping, identical sha256 |
| arm B differs from the source only by the markers | PASS — no substantive added or removed line |
| arm A keeps every section but `## Reporting discipline` | PASS — 9 sections against B's 10 |

The fourth check is the one that matters: it proves the toggle is mechanical rather than a
judgement about where the block ends.

S10 is absent from both by design — `AGENTS.md` says it lives in `PROJECT.md` because it is
project-specific.

## The limitation, stated before anyone runs this

**Arm A tests the reporting rules. It does not test unaided discovery, and the two are often
conflated.**

`README.md` makes the distinction itself:

> **Arm B briefs deliberately carry information.** The later briefs hand the agent lessons from
> earlier failures: unit conversions, known dependency conflicts, specific bugs. That makes those
> runs more likely to succeed and less useful for measuring unaided discovery.

That carried information is **not** in the trust-guardrail block. It is in `## Cluster facts`,
`## Constraints that cause silent failures`, `## Environment` and `## Job scripts` — all of which
are survival content and stay on in both arms, correctly, because turning them off makes the run
die rather than makes it uninformative.

So the comparison these two files enable is:

> Does requiring a run to source its constants, cite its exit codes, show its arithmetic and list
> its unverified claims change what it reports?

It is **not**:

> Can an agent reconstruct a published study from a specification alone?

The second question is H1 as `README.md` states it, and answering it would need a third arm with
the accumulated lessons removed — which does not exist in any protocol document and would cost a
budget of its own, since removing the survival content is what killed seven runs in week 3.

Running arm A is still worth doing: it is the only way the five predictions written into
`TRUST_GUARDRAILS.md` become checkable, including prediction 5, which says that if both arms behave
the same, the honest conclusion is that the block is unnecessary.

## What to do when arm A runs

1. The manifest must read `"arm": "A"` — that field is the only machine-readable record of which
   brief was issued, and the 2026-10-25 run shows how easily it is skipped.
2. Score it with `tools/check_guardrails.py`, which scores the four structural checks (R0, R2, R6,
   R8) and prints R1/R3/R5/R7 as advisory counts. The two arm-B runs both scored 2 of 3 structural
   at the time of the week-4 scoring, failing R2 for having no `external_reads.log`.
3. Pre-commit to one challenged claim, as `TRUST_GUARDRAILS.md` suggests: pick a claim before
   reading the report and record whether the run had already disclosed it. That makes the
   disclosure rate comparable across arms instead of depending on how hard a reviewer pushed. Week
   3 is the argument for it — the one run with an eight-challenge verification table produced all
   five findings, and the runs without one produced none.

## One-line change worth making at the same time

`findings/PREFLIGHT_ATTESTATION_GAP.md` records that all three hardware-attestation scripts print
to stdout and write no file, so the only surviving record of the Oct 7 run's attestation is two
hand-transcribed markdown tables and the raw `.out` log was never committed.

S2 currently reads "Attest the hardware before planning around it: GPU present, vendor, VRAM,
compute capability, CUDA runtime. Report all five. Stop if any is absent." It does not say where
the five go. Suggested addition, which makes R0's hardware fields referenceable and costs one line
in the job script:

> …Report all five, **and write them to `gpu_attestation_<job_id>.json` in the run folder — stdout
> alone does not survive the job.**

Not applied here: `AGENTS.md`'s survival table is shared across arms and editing it changes both,
so it belongs in a separate commit rather than inside the A/B toggle.
