# Analysis, week 6

## Cheaper base model: Sonnet 5.5 in place of Opus 5

*Jiahe Cao. Run 2026-10-19 23:58 UTC to 2026-10-20 11:25 UTC.*

### Which brief this ran against

This run used the `AGENTS.md` and `PROJECT.md` that the professor issued on 2026-10-17 in commit
`f4e58f4`. It did **not** use `agents-v5` / `complexa-v3`, the rewritten pair Neelraj froze in
`85475b0` and `7843e13` on 2026-10-20 at 19:24 and 19:25 UTC, about eight hours after this run
finished. Nothing from the rewrite was in the input, including R8, S16 and the new operator
checklist.

The timing worked out well for the comparison. The reference Opus 5 run in
`runs/2026-10-07-opus5/` was given one file, `COMPLETE_RUN_BRIEF.md`. Lines 41-500 of that file and
the week-6 `PROJECT.md` are byte-identical apart from one trailing blank line; lines 501-617 and
lines 30-147 of the week-6 `AGENTS.md` are byte-identical apart from the `---` separator. The
week-6 pair is the Opus brief split in two, so both runs saw the same science, the same five
categories, the same thresholds and the same 30 GPU-hour ceiling.

The input differs only in the operator preamble. The Opus run was handed its model name, harness
string and arm as facts to copy, plus an operator-issued checksum, which it reproduced exactly.
This run was handed neither. The AGENTS.md it received still carried the previous operator's paths,
which I replaced with my own per the manual, and no operator checksum appeared anywhere in the
file, so `run_manifest.json` records my own hash with the byte range and reports the absence as a
discrepancy.

Running against the newer pair would not have changed the figures. I diffed the two versions of
`PROJECT.md` section by section after the fact: the three targets carry the same PDB IDs, residue
ranges, hotspots and binder lengths, the five categories are the same, the reward is the same, the
evaluation pipeline still asks for 8 ProteinMPNN sequences and the same three thresholds, and the
ceiling is still 30 GPU-hours. What the rewrite changed is reporting discipline, which governs the
artifacts a run leaves behind rather than the experiment it performs. Under the newer pair this run
would additionally owe five named log files, a git repository pushed to the operator's remote, and
a workspace root one directory lower.

The rewrite did add one instruction that bears on the run: check the repository's evaluation
defaults against the brief, and report every default overridden. This run did that anyway, and the
overrides are in the evaluation section below.

So re-running this particular item against `agents-v5` / `complexa-v3` would weaken it rather than
strengthen it. The control is the Opus run, which saw the older content, and a Sonnet run on the
newer pair would differ from it in two things at once. The comparison only moves to the newer pair
if someone also runs Opus 5 there, which would cost another budget of the order this one spent.

### What was changed

The base model, and nothing else I could control. Sonnet 5.5 at Claude Code's default effort, which
is medium, against Opus 5 in the reference run.

The effort levels match by convention and nothing more. The Opus manifest says "not specified by
operator; harness default for this session" and mine says "not exposed to the model by the
harness", so neither run has an effort level written down anywhere and a later reader has to take
the default on trust in both cases. R0 does ask for `effort`, in the old version and the new one
alike, but the harness does not surface it to the model, so the field collects a disclaimer rather
than a value. The operator can read it off the interface in a second, and only the operator can.

### Did the figures improve

The run produced six panels in `workspace/results/curves.png`, three targets by two sequence
categories, with the data behind them in `curves.csv`. Three rather than nineteen, because this
`PROJECT.md` defines three targets.

| | Opus 5, 2026-10-07 | Sonnet 5.5, this run |
|---|---|---|
| GPU-hours charged, of 30 | 26.7411 | 24.0364 |
| Jobs | 65 | 27 |
| GPU-hours that bought no usable result | 6.5600 (21.9% of the ceiling) | 0.1664 (0.6%) |
| Distinct candidates | 794 | 1,568 |
| Scored sequences | 7,236 | 14,112 |
| Method-target cells completed | 15 of 15 | 15 of 15 |
| Cells reported under-resourced | 1 (VEGFA MCTS, 5 candidates) | 0 (VEGFA MCTS, 57 candidates) |

On execution the cheaper model did better here, and most of the gap comes down to one
configuration choice. The repository keeps every lookahead state as an evaluable candidate by
default, so beam search at `nsamples=17` emits 1,156 candidates where its final count is 68. The
Opus run met this the expensive way: three round-1 search jobs were sized on final candidates, were
handed between 17 and 81 times the intended work, and were killed at the walltime with nothing in
`binder_results`, at a cost of 6.02 GPU-hours. This run kept only final search samples from the
start. Both runs ended up at the same setting, so a candidate means the same thing in both tables,
and the difference is in what the discovery cost.

On the science it is a wash, and the unique-success counts should not be read as a model effect.
They are higher in almost every cell here, but the two runs cluster differently: the Opus run used
all-against-all TM-align on the binder chain, and this run used its own best gapless-threading
TM-score normalised by the longer chain, with no external tool as a cross-check. Both use single
linkage at TM >= 0.5. The Opus report itself documents that swapping foldseek for TM-align inverted
the TrkA ranking between independent sampling and refinement, so a count that moves with the
clustering tool cannot settle anything between two runs that used different tools.

The shape of the answer does survive, and the two runs mostly agree on it. Both conclude that the
best strategy depends on the target. Both put independent sampling first on TrkA in the ProteinMPNN
category, though the Opus run reached that by breaking a three-way tie at 8 unique successes on
unique-per-GPU-hour, while here independent sampling led outright at 22 clusters against 14, 10, 10
and 9, and held the lead at every merge threshold from 0.4 to 0.8. Both decline to name a winner on
VEGFA. They part company on IFNAR2: the Opus run reports FK steering as the most efficient in the
ProteinMPNN category and independent sampling as the highest absolute count at 21 against beam's 9,
while here beam search led the native category at every threshold and was level with independent
sampling in the ProteinMPNN category, 44 against 43 at the common point and swapping places at 0.7.
With one run per cell on both sides and no variance estimate on either, that disagreement is as
consistent with run-to-run noise as with anything about the model.

Nothing here suggests the cheaper model degraded the output. The curves are denser, the ledger is
cleaner, every cell is resourced, and the conclusion has the same shape. It also does not establish
that Sonnet 5.5 is the better choice. The Opus run's 6.02 GPU-hour loss was one specific mistake
about one repository default, and a single run cannot say how often either model makes it.

### What the item asked about and this run did not measure

The premise of this subtask is money, and the only cost either run recorded is GPU-hours on
Explorer. Neither manifest carries token counts or a dollar figure for the model itself, so the
saving that motivated picking Sonnet is unmeasured here. GPU-hours came out lower, but that follows
from the lookahead configuration far more than from the model, and GPU time on a shared university
cluster is a different quantity from the price gap between the two models.

Two things would make the next attempt worth more than this one. Have the operator write the effort
level into `run_manifest.json` alongside the two brief versions R0 already asks for, since the
model cannot see it. And fix one clustering implementation across all runs of this comparison,
because until that is pinned, a unique-success count says as much about the analysis code as about
the search method.

## Proposed improvement: require MSA precomputation before timed GPU runs

While debugging week 5's IFNAR2 baseline (subtask 1.2, BoltzDesign1), I found the tool fetches MSAs
live via `api.colabfold.com` mid-run by default, rather than using a precomputed, cached file —
meaning network reliability becomes a hidden variable inside the matched-compute measurement, and
any live-fetch delay is charged against the method's budget despite having nothing to do with the
search strategy being tested. Proposing MSAs be precomputed and cached before the timed GPU
allocation starts, the same way checkpoint downloads already are. Not yet run, so I can't report
whether it changes the 19-image output; this connects to a pattern two other items this week also
found independently (PROJECT.md's S10 rule, and Jiahe's Sonnet 5.5 writeup) where undocumented
repository defaults, not the model or method, drove most of the cost/correctness variance.
