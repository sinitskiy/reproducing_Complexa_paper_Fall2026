# What ref1 was actually told to do

Subtask 10.2. Jiahe Cao.

ref1 ran on two frozen files, `PROJECT_ref1.md` and `AGENTS_project_ref1.md`, both written on
2026-11-14 within two hours of the run starting. This compares them against the live `PROJECT.md`
and `AGENTS_project.md`, against the versions in force before the 11-14 edits, and against the
shared briefs in `agenticAI_with_GPUs`.

Nine findings. The first four are the ones I would look at for the "suspiciously good" results:
each removed a rule that existed to stop a number from being inflated. All four are decidable from
the repositories alone, without the Explorer archive.

**What this audit cannot settle:** whether the agent was handed the frozen copies or the live
files. Both were on disk when the run started, and finding 2 only bites if it read the frozen ones.
The brief hash the run recorded answers that, or the copies in `workspace/` inside
`laptop_ref1_2026-11-14.zip`. Findings 1, 3 and 4 hold either way.

---

## 1. S10 is the one survival rule that did not survive the move

`PROJECT.md` carried survival rules S1-S15 as recently as 2026-10-17 (`f4e58f4`). They have since
moved into the shared briefs, and all but one arrived: S1-S9 and S11-S15 are there, unnumbered,
spread across `AGENTS_gpu.md`, `AGENTS_hpc.md` and `AGENTS_general.md`. S10 is in none of those,
nor in `AGENTS.md`, `AGENTS_aws.md`, `PROJECT.md`, `AGENTS_project.md` or either frozen copy.
Searching all of them for `hardcode`, `chain identifier`, `empty array`, `empty coordinate` and
`BINDER_CHAIN` returns nothing.

S10 is the one that was project-specific. `AGENTS_project.md` said so until 11-14: "`PROJECT.md`
holds the science: targets, methods, success criteria, compute ceiling, and S10, which is this
project's own survival rule." The other fourteen were general, so a general brief took them. S10
had nowhere to go and was dropped. `61feffe` then removed the sentence that pointed at it, so
nothing now records that it ever existed.

Its text and its reason, verbatim from `f4e58f4`:

> **Never hardcode a chain identifier.** Detect the binder and target chains from the structure.
> Raise on an empty coordinate array instead of letting it propagate.
>
> The dry run hardcoded `BINDER_CHAIN = "B"` with no empty-array guard. On a multi-chain target the
> binder is chain C: coordinates come back empty, lengths compare equal at zero, RMSD divides by
> zero and yields `nan`, and `nan <= cutoff` is False — so **every design becomes its own cluster
> and unique successes silently equal the file count.** Correct on TrkA, silently wrong on most of
> the 19.

On ref1's two targets this may not have fired: S10's own text says the bug is correct on TrkA, and
CD45 is a single-domain target. The check worth running is whether any method-target pair in ref1
reports unique successes equal to its design count. Going to 19 targets without S10 restored
produces the inflation by construction, which matters for the urgent subtask.

Fix: restore S10 to `AGENTS_project.md`. `AGENTS_general.md` already says a project brief may add
its own survival rules.

## 2. `AGENTS_project_ref1.md` is the first 30 lines of a 118-line file

`a0ad08e` ("froze AGENTS_project_ref1.md from the current AGENTS_project.md", 11-14 00:29 EST)
added 30 lines. The source was and still is 118. The copy stops after
`whose own paths are relative to that directory.`, which is line 30 of the source. Nothing marks
the cut and the last sentence is complete, so neither a reader nor an agent would notice.

Everything from line 31 is missing: the recording module, `## Recording what the run produces`,
`### Reaching emit`, `### What to record`, and the operator checklist. Including this:

> Record every design, every score, every clustering decision and every job's cost through `emit`,
> as the work happens, and write the curve with it. Do not write your own ledger, results CSV or
> curve plotter in its place: a curve assembled any other way cannot be put on the same axis as
> another run's.

An agent reading only this copy was never told to use `emit`, and never told not to write its own
results CSV and curve.

Fix: re-freeze the whole file, and have whatever freezes it compare line count and hash against the
source.

## 3. The permission to report zero successes was deleted

`cffee4a` (11-14 00:10 EST) removed this from `PROJECT.md`, and the frozen copy was taken from the
result:

> The run succeeds if you produce the three evaluation numbers (ipAE, complex pLDDT, and binder
> scRMSD) on real folded complexes for every method-target pair you attempt, and a
> success-vs-compute curve. It does not require any particular method to win, or any target to
> yield successes. A run that produces honest curves with zero successes on a hard target has done
> what was asked; a run that produces no numbers has not, however much infrastructure it built.

ref0 and every earlier run had it. What remains asks for success-vs-compute curves and says nothing
about a run that finds nothing being acceptable.

Fix: put it back.

## 4. The agent is no longer told to run outside the repository

`61feffe` (11-14 00:27 EST) removed from the operator checklist:

> Put `AGENTS_project.md`, `PROJECT.md` and a connector copy in an empty directory outside the
> project repository, and start the agent there.

This is what keeps the agent from reading results the project already holds. The section is also
absent from the frozen copy, by finding 2.

Fix: restore it, and check what `workspace/` in `laptop_ref1_2026-11-14.zip` contained — the hidden
`.git` named in the Teams post is the thing to look at.

## 5. Four methods, no hyperparameters

`cffee4a` reduced each method to its name and added a fourth, MCTS. The previous version gave N up
to 51,200 for best-of-N; N=4, L=4, K=100 and 400 denoising steps for beam search; β=10 for FKS.
MCTS has never had parameters in any version. Two runs that configure a method differently are two
experiments, so their curves cannot share an axis.

Fix: restore the parameters, or state that the agent chooses and must report what it chose.

## 6. The evaluation pipeline skips step 4

`PROJECT.md` and `PROJECT_ref1.md` both number it 1, 2, 3, 5, 6 (lines 49-53 of `PROJECT.md`). The
section says "Run all of it", so an agent that notices cannot tell whether a step was dropped or
only a number was.

Fix: renumber.

## 7. The reward definition lost its sign

Before: `use the negative of the ipAE score of the designed complex`. Now: `use the inter-chain
predicted alignment error (ipAE; the lower the better)`. The parenthesis carries the direction, so
the text is not wrong, but an implementation that maximises the named quantity optimises backwards.

Fix: `reward = -ipAE`.

## 8. The binder-chain check lost its method

`cffee4a` shortened the Foldseek precondition. It had said to check the chain count or the
atom-record chain IDs against what the extraction step should have produced, and that only this
check catches a pipeline silently clustering full complexes. It now says to verify the files hold
only the binder chain, without saying how. A verification with no method is satisfied by doing
nothing. The same wrong chain defeats this and S10 together.

Fix: restore the two concrete checks.

## 9. Minor: ref1 was told to charge in completion order but not why

Both files say GPU-hours are a running total "in completion order". `18b0b98` (11-14 01:30 EST, 78
minutes after the freeze) added the reason to `PROJECT.md` only:

> Charging in score order implies you knew which runs would succeed before paying for them, which
> makes any cost curve retrospectively optimistic.

The rule reached ref1; the explanation did not. Already correct in `PROJECT.md` for ref2. Worth
recomputing ref1's curve in completion order to confirm it was followed.
