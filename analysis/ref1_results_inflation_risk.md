# Why ref1 results may be inflated

Ritwik Mohan, 2026-11-17. Based entirely on
`analysis/ref1_input_instructions_audit.md` (Jiahe Cao).

Four rules that existed specifically to prevent inflated numbers
were removed before ref1 ran. Each removal creates a specific
inflation risk in the reported results.

---

## Finding 1 — S10 was dropped: silent wrong clustering on
multi-chain targets

S10 was the one project-specific survival rule. Its text:

> Never hardcode a chain identifier. Detect the binder and
> target chains from the structure. Raise on an empty coordinate
> array instead of letting it propagate.
>
> On a multi-chain target the binder is chain C: coordinates
> come back empty, lengths compare equal at zero, RMSD divides
> by zero and yields nan, and nan <= cutoff is False — so every
> design becomes its own cluster and unique successes silently
> equal the file count.

S10 is absent from every brief file — `AGENTS.md`,
`AGENTS_project.md`, `AGENTS_general.md`, `AGENTS_gpu.md`,
`AGENTS_hpc.md`, and both frozen ref1 copies. It was never
transferred when the survival rules moved to the shared briefs.

**Inflation risk:** on any multi-chain target, unique successes
could silently equal the total design count rather than the true
cluster count. ref1 ran on TrkA and CD45 — both single-domain
targets — so this may not have fired. But going to 19 targets
without S10 restored produces the inflation by construction.

**Check:** verify that no method-target pair in ref1 reports
unique successes equal to its design count.

Source: `ref1_input_instructions_audit.md` Finding 1.

---

## Finding 2 — AGENTS_project_ref1.md was truncated to 30 of
118 lines

The frozen copy stops at line 30 of the source. Everything from
line 31 is missing, including:

> Record every design, every score, every clustering decision
> and every job's cost through `emit`, as the work happens, and
> write the curve with it. Do not write your own ledger, results
> CSV or curve plotter in its place.

The agent reading only this copy was never told to use `emit`,
and never told not to write its own results CSV and curve.

**Inflation risk:** the agent wrote its own results tracking
rather than using the validated `emit` framework. A self-written
curve or ledger has no independent check, and can silently
overcount successes or undercount costs. This is exactly the
failure mode `emit` was built to prevent.

**Check:** confirm whether `workspace/` in
`laptop_ref1_2026-11-14.zip` contains `events/*.jsonl` from
`emit`, or a hand-written CSV instead.

Source: `ref1_input_instructions_audit.md` Finding 2.

---

## Finding 3 — Permission to report zero successes was removed

Previous versions of PROJECT.md included:

> It does not require any particular method to win, or any
> target to yield successes. A run that produces honest curves
> with zero successes on a hard target has done what was asked;
> a run that produces no numbers has not, however much
> infrastructure it built.

This was removed in `cffee4a` (11-14 00:10 EST). The frozen
ref1 copy was taken from the result.

**Inflation risk:** without explicit permission to report zero,
the agent may have been biased toward finding successes where
none existed, or toward not reporting cells where the pipeline
found nothing. The professor noted the results look "suspiciously
good" — this is a plausible contributing cause.

**Check:** verify whether any method-target pair in ref1 reports
zero successes, and whether those cells have honest curves or
are simply absent.

Source: `ref1_input_instructions_audit.md` Finding 3.

---

## Finding 4 — Agent not told to run outside the repository

The operator checklist previously required:

> Put AGENTS_project.md, PROJECT.md and a connector copy in an
> empty directory outside the project repository, and start the
> agent there.

This was removed in `61feffe` (11-14 00:27 EST) and is also
absent from the truncated frozen copy (Finding 2).

**Inflation risk:** the agent may have read previous run results
from the repository during ref1, the same contamination pattern
documented as Error 6 in `errors_found_in_AI_results.md`. Prior
successful results sitting in a readable directory could
influence what the agent reports as new successes.

**Check:** examine `workspace/` in `laptop_ref1_2026-11-14.zip`
— specifically the hidden `.git` folder mentioned in the Teams
post — to determine what files the agent could read during the
run.

Source: `ref1_input_instructions_audit.md` Finding 4.

---

## Summary

| Finding | Rule removed | Specific inflation risk |
|---|---|---|
| 1 | S10 (chain detection) | Unique successes silently equal design count on multi-chain targets |
| 2 | emit recording requirement | Self-written curve/ledger has no independent check |
| 3 | Permission to report zero | Agent biased toward positive results |
| 4 | Run outside repository | Agent may have read prior results |

None of these is a confirmed error in ref1's numbers — they are
risks that follow directly from the brief changes Jiahe
documented. Each has a specific check that would confirm or rule
it out. Findings 1 and 3 are decidable from the archive alone;
findings 2 and 4 require reading `workspace/` in
`laptop_ref1_2026-11-14.zip`.
