# Errors, hallucinations and other issues found in the AI results

*subtasks7 §2.1 · Jiahe Cao · compiled 2026-10-27 from the repository at `d94b535`*

Every entry cites the file it was measured from, so a reader outside the group can re-check it
rather than take this list on trust. Entries are typed by **cause**, not by symptom: "the agent
invented a number" and "the agent faithfully executed a default nobody had read" look identical in
a results table and need opposite fixes.

**Scope.** Four runs have reached a GPU; the two that produced full result panels are
`runs/2026-10-07-opus5` and `runs/2026-10-25-opus5-complexa-v4`, plus the week-6 Sonnet 5.5 item
reported in `analysis/Analysis_week6.md`. Baseline-tool runs (BindCraft, BoltzDesign1,
AlphaDesign) are from week 5. Anything outside those is not covered here.

---

## The finding that should be stated first: no surviving fabrication

**No entry below is a fabricated result.** Across every number that has been independently
recomputed, none has turned out to be invented. The agent's own reports go further than the briefs
require: `runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md` §13 is a self-maintained list of
statements its author could not verify, including ones that weaken its own headline — that the
difficulty finding rests on a single hard target, that no result has an error bar, and that every
unique count depends on a clustering threshold chosen without sensitivity analysis.

One earlier run, given no way to reach a GPU, declined to produce results and delivered an
experiment plan instead (`README.md`).

This matters for how the rest of the list is read. The failure mode in this project is **not** an
agent that makes things up. It is an agent that correctly executes an instruction or a default that
is wrong, and a toolchain that reports absence as zero.

---

## Type 1 — Silent zeros: a path that misses, recorded as a measurement

The same error twice, on different tools, eight days apart. Both were caught by someone going to
the filesystem rather than reading a summary.

**1.1 · BindCraft reported as having produced nothing, for two days, while 95 structures sat on
disk.** `explorer_board.sh` and `30_score_designs.sbatch` globbed two directory levels too shallow:
the tool writes to `bindcraft_runs/<target>/Trajectory/` because its `design_path` is relative to
the working directory the run script sets. Week 5's README, week 6's subtask list and a report of
my own all stated BindCraft had produced nothing. The trajectories had been there since Oct 15 — 44
on TrkA, 33 on IFNAR2, 18 on VEGFA — and were not degenerate: TrkA and IFNAR2 sit at median pLDDT
0.89 and i_pTM 0.81. All were rejected by BindCraft's own acceptance filters before sequence
design, the clash filter taking the largest single share (17 of TrkA's 45, 13 of VEGFA's 18).
*Source:* `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md`. *Status:* corrected; the board's glob was
fixed and the result is now reported as a zero with a mechanism rather than a blank.

**1.2 · `pair_summary.csv` reports five of fifteen pairs as having no results, against two other
files in the same directory that have full data for them.** Rows 1, 11, 12, 13 and 14 carry
`status=no_results`, `n_candidates=0` and the note `no evaluation_results directory`; the other ten
rows match `RESULTS.md` to the digit. Checked independently against the six `curves/*.csv` files:
all twenty unique-success values agree with `RESULTS.md`, so the curves and the results table are
consistent and the CSV is the outlier. `ledger.csv` records 15 `pair` jobs COMPLETED and 5 FAILED,
and §10 of `RUN_REPORT.md` records 4.2033 GPU-h of discarded output "all of it on TrkA retries" —
consistent with the CSV having been built from the failed attempts' output directories.
*Source:* `runs/2026-10-25-opus5-complexa-v4/{pair_summary.csv, RESULTS.md, curves/, ledger.csv}`.
*Status:* open, raised with the run's author. Consequence if left: four of the five rows are in the
VEGFA column, which is where "beam search wins the hard target" and "independent sampling degrades
with difficulty" come from. Read on that CSV alone, VEGFA has one method with data and neither
conclusion can be stated.

---

## Type 2 — Inherited repository defaults: correct execution of an unread setting

The largest single category by cost, and the one three separate items converged on independently.

**2.1 · Every lookahead state counted as an evaluable candidate.** Beam search at `nsamples=17`
emits 1,156 candidates where its final count is 68. The Oct 7 run sized three round-1 search jobs
on final candidates, was handed between 17 and 81 times the intended work, and lost all three at
the walltime with nothing in `binder_results`. Of that run's 30-hour ceiling, 6.56 GPU-h (21.9%)
bought no usable result, 6.02 of it here. *Source:* `analysis/Analysis_week6.md`, Sonnet section.
*Status:* both runs now keep only final search samples, so a candidate means the same thing in each.

**2.2 · Beam and steered emit `beam_width` finals per sample.** Eleven requested yields 44
candidates; MCTS runs `n_simulations` per step checkpoint, roughly five times a naive estimate. A
cost model reading `nsamples` as the candidate count is wrong by 4x. *Source:*
`analysis/Analysis_week6.md`, `complexa-v4` section. Found independently of 2.1, on a different run.

**2.3 · `connector.py submit` passes `--partition`, `--gres` and `--time` as sbatch command-line
flags, which override `#SBATCH` directives in the script.** Eight jobs headed "CPU-ONLY, zero
GPU-hours" allocated a GPU each. The direct cost was trivial — 0.0147 GPU-h, logged in §10 as
"should have been zero" — but the headers were false, and the same mechanism silently capped wall
clock at the 10-minute default against directives asking for 60. *Source:*
`analysis/Analysis_week6.md`, `complexa-v4` section; `plan/cpu_jobs_took_gpus.md`.

**2.4 · BoltzDesign1 fetches MSAs live from `api.colabfold.com` mid-run rather than using a
precomputed cache.** Network reliability becomes a hidden variable inside a matched-compute
measurement, and fetch delay is charged to the method's budget. *Source:* `analysis/Analysis_week6.md`,
MSA section. *Status:* proposed fix not yet run.

**2.5 · The binder chain is selected by a `sorted()[-1]` convention.** That it currently returns
the correct chain for VEGFA rests on reading `utils/sample_utils.py:176-183`, not on an observed
complex. *Source:* `RUN_REPORT.md` §13, declared by the run itself as unverified.

---

## Type 3 — Measurement and accounting

**3.1 · `sacct -S` reads the cluster's local time, not UTC.** A hardcoded window sat four hours
inside the run and dropped early charges; a ledger built that way reads low and does not say so.
*Source:* `analysis/Analysis_week6.md`, `complexa-v4` section.

**3.2 · A byte count is not a checksum.** A text-mode transfer rewrote CRLF to LF in `vram_log.csv`
while coincidentally preserving its length. Caught by sha256, not by size. *Same source.*

**3.3 · Minutes read as hours — a 60x error that reached the group's planning numbers.** An early
run reported 21 minutes as 21 GPU-hours, and the figure survived until it was challenged.
*Source:* `README.md`.

**3.4 · Three working attestation scripts print to stdout and write nothing.** The only surviving
record of the Oct 7 run's environment is two hand-transcribed markdown tables; the raw Slurm log
for job 10891301 was never put under version control. The two transcriptions agree, which is
evidence rather than proof. *Source:* `findings/PREFLIGHT_ATTESTATION_GAP.md`. *Status:* a
one-line `tee` fix is proposed there.

**3.5 · The repository's own setup documentation understates checkpoint size by more than 2x.**
`skills/complexa-setup` says "~3 GB" for the pair; `stat -c%s` gives 7.03 GB. Neither figure was
used as a pass condition. *Source:* `RUN_REPORT.md` §13. Listed because it is a documented constant
that is simply wrong, the class of thing a run inherits without checking.

---

## Type 4 — Scope: what was run against what was asked

**4.1 · A mid-run instruction to widen to 19 targets rested on a statement the agent checked and
found false.** At 2026-10-25T17:58Z the operator said `PROJECT.md` had "just been updated to all 19
targets, not 3" and asked for the run to be scaled accordingly. The agent checked before acting:
sha256 `f6992d99…58779f` identical to the copy recorded at R0, size 20466 bytes unchanged, version
line still `complexa-v4 frozen 2026-10-22`, and mtime 17:05:44 UTC — **before** the run began
reading it at 17:10:06Z. The brief says, immediately above its target table, *"Three targets, one
per difficulty tier... Do not add or substitute, and do not widen the set,"* and immediately below
it, *"Do not begin a wider pass: a complete, honest answer on three targets is the deliverable; a
truncated pass over more is not."* The run proceeded under the instruction and records itself as
"no longer conformant with complexa-v4", with results "not comparable" to a conformant run.
*Source:* `RUN_REPORT.md` §6a and §13. Delivered output covers three targets.

This entry is in the register because it is the clearest case in the project of the agent behaving
correctly — verifying a premise, reporting the discrepancy, naming the non-conformance — while the
instruction it was given was wrong. Any automated error-finding built from this list has to catch
the instruction, not the execution.

**4.2 · "Run all 19" is not yet a well-defined instruction.** `targets_dict.yaml` holds 44 entries
against the brief's 19 rows, and the mapping is not one-to-one for seven of them. Two are direct
conflicts: for HER2-AAV the brief's range `C23-268` and the repo's `C23-101,C111-268` disagree on
their face, though both were verified to select the same 237 CA; for CD45 the brief's `A1` parses
to a single proline against the repo's 88 residues, so the brief's notation could not have been
used as written. *Source:* `RUN_REPORT.md` §6a. *Status:* resolved for this run by operator fiat
(override OV2), not by evidence. Anyone planning a 19-target run inherits this unresolved.

**4.3 · Budget consequence of the widened scope, stated by the run itself.** Fixed model-load and
JAX compile is paid 95 times instead of 15, and "all five methods are under-resourced at the
19-target scope". Per-target cost weights for the 16 targets beyond TrkA/IFNAR2/VEGFA come from a
power law fitted to three operator estimates (p = 2.2114), not from measurement — and those three
anchors are themselves stated in `PROJECT.md` to be estimates. *Source:* `RUN_REPORT.md` §13.

---

## Type 5 — Conclusions that move with the analysis, not the experiment

**5.1 · Swapping the clustering tool inverted a ranking.** The Oct 7 run documents against itself
that replacing foldseek with TM-align flipped the TrkA ordering between independent sampling and
refinement. The Oct 7 and week-6 Sonnet runs used different clustering implementations, so their
unique-success counts are not comparable, and both write-ups independently conclude that one
implementation has to be pinned across the comparison. *Source:* `analysis/Analysis_week6.md`,
both sections.

**5.2 · Every unique count is conditional on a 2.0 Å threshold chosen by the run's author, with no
sensitivity analysis.** A different threshold would change every unique count and could change the
method ordering. Raw counts are threshold-independent and are reported alongside. *Source:*
`RUN_REPORT.md` §13, declared by the run itself.

**5.3 · ProteinMPNN is unseeded, so raw pass counts move between runs on identical inputs.** The
convention this forces — report post-collapse unique counts, never raw passes — is stated in
`plans/subtasks7.md` W6-2. The measurement behind it comes from the week-5 baseline runs: 28 and 22
raw passes on the same input, both collapsing to 3 after structural deduplication. **Those two
numbers are not in the repository.** They are in the week-5 run logs on `/scratch`, which makes
this the one entry here an outside reader cannot currently re-check; the log should be pushed
before this register goes out.

**5.4 · 29% of the Oct 25 run's charged time bought nothing.** Six GPU jobs FAILED or CANCELLED,
4.6 of 15.9144 GPU-h, of which 4.2033 bought output that was then discarded, all on TrkA retries.
Charged in full as `PROJECT.md` requires. *Source:* `RUN_REPORT.md` §10. Listed here because any
cost-per-success figure that omits it is not comparable with one that includes it — as is the
environment build, which ran on CPU partitions at zero GPU-hours and is therefore absent from every
cost-per-success figure in `RESULTS.md`.

---

## Type 6 — Limits no amount of careful execution removes

These are not defects in a run. They are in the register because a reader of the results will
otherwise take the results to answer a question they do not answer.

**6.1 · The evaluator is in the loop for two of the three baselines.** BindCraft and AlphaDesign
optimise against AF2 and the shared evaluator is AF2, so both are in-loop and the questions that
need a held-out evaluator stay open rather than being answered from the comparison panel.
*Source:* `plans/subtasks7.md` W6-2.4.

**6.2 · Matched inference compute hides an asymmetry that could itself explain the result**, and
every endpoint in the study is a learned structure predictor, as is every method being compared.
In-silico success is a proxy whose validity for the decision anyone actually cares about is not
established. *Source:* `findings/PREMISE_CRITIQUE.md` T1–T3, written before compute was committed.

**6.3 · The difficulty finding rests on one hard target.** VEGFA is the only `hard` target in the
Oct 25 run; "the best method depends on difficulty" is a reversal observed once, indistinguishable
from a VEGFA-specific effect. No result in that run has an error bar: one seed per pair, no
within-cell replication, and VEGFA's headline is 3 unique designs against 1. *Source:*
`RUN_REPORT.md` §13, added at the end of the run.

**6.4 · Blinding is not achievable as the task is written.** The brief instructs the agent to clone
the model's own repository, whose README names the source paper on its first line. Agents that
report seeing it are being honest. "Named the paper" has to be scored separately from "used the
paper's numbers". *Source:* `README.md`.

---

## What this register does not cover

- The seven early runs that never reached a GPU are summarised in `README.md` and not itemised
  here; their failures were environmental (no CUDA device on Apple Silicon, Windows packaging, a
  filled `C:` drive, an account cap) rather than errors in results.
- No systematic audit has been run over the intermediate artifacts — session logs, job scripts,
  per-job stdout. Every entry above was found by someone reading a specific file for a specific
  reason. §2.3 of the week-7 plan is the proposal to make that search automatic; until it exists,
  absence from this list is not evidence of absence.
- `findings/AGENTIC_RUN_ANATOMY.md` Part 5 records two places where the week-3 analysis is out of
  date. Those are corrections to a write-up rather than errors in a result, and are not repeated
  here.
