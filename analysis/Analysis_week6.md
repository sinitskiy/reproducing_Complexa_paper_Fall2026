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

<<<<<<< HEAD
---

## Search strategies under matched compute, against `complexa-v4`

*Kinshuk Singh. Run 2026-10-25 17:10 UTC to 2026-10-26 20:07 UTC. Artifacts in
`runs/2026-10-25-opus5-complexa-v4/`, full workspace on branch `kinshuk/week6-run-results`.*

This ran Opus 5 against `agents-v5` and `complexa-v4` — the frozen pair, so R8, S16 and the
operator checklist were all in force, unlike the Sonnet item above. 15 method-target pairs, all
completed, **15.9144 of 30 GPU-hours** charged.

### The answer, and the claim it does not support

Three targets, five search categories, each pair given a matched GPU-hour allowance:

| rank | TrkA (easy) | IFNAR2 (easy) | VEGFA (hard) |
|---|---|---|---|
| 1 | steered **21.6** | independent **18.7** | beam **3.0** |
| 2 | independent 12.2 | tree 17.9 | refinement 2.2 |
| 3 | beam 8.6 | steered 14.3 | steered 1.9 |
| 4 | refinement 8.1 | refinement 9.5 | independent 1.5 |
| 5 | tree 5.7 | beam 8.5 | tree **0.0** |

Unique successes per GPU-hour, after collapsing near-duplicates structurally at 2.0 A.

**A different method wins on each target.** I had drafted the opposite — a single
best-method claim — and discarded it when I re-derived the ratios from the artifacts and found
TrkA's winner was not what the draft said. The item asked which strategy performs best under
matched compute; on this evidence the honest answer is that it depends on the target, and the
ranking of the five is not determined.

### What does survive

**Reward-guided search re-finds the same basin.** On IFNAR2, beam search produced 36 successes
that collapse to **9** distinct designs — 4.0x. Independent sampling produced 17 that collapse to
**17**: not one near-duplicate. Beam search found more than twice the raw successes and ended with
half the distinct designs. This is the expected failure mode of a reward-guided search made
concrete, and it is the reason a raw success count is the wrong figure to report.

**Independent sampling degrades with difficulty.** It ranks 2nd, 1st, 4th — the only method whose
position moves monotonically with difficulty, and downward. On VEGFA the three guided methods take
the top three places; on IFNAR2 that ordering is exactly inverted. So yes, the answer depends on
difficulty: undirected sampling is competitive-to-best while successes are plentiful and falls away
once they are rare.

The complement — that guided search is what works when targets are hard — is weaker than it looks.
Beam search is 1st on VEGFA and 3rd and last on the two easy targets, so its ranking is not
monotonic, and the hard-target result is **one observation**. The whole top of the VEGFA table is
four designs: beam's 3.0 against refinement's 2.2 is the difference between 3 designs and 1.

### What would make the next attempt worth more

**Replication before resolution.** One seed per pair, n = 3 targets, one of them hard. No gap here
has an error bar, and VEGFA's column could reorder on a different seed. A second hard target is
worth more than a fourth easy one or a sixth method.

**The clustering implementation needs pinning across runs**, which the Sonnet item above also
concludes. Every headline figure in this section is a *unique* count, and unique counts move with
the clustering code. Two runs that cluster differently are not comparable no matter how carefully
each reports its own numbers.

**Matched allowance is not matched compute.** Realised utilisation ran 14% to 72%, 3.2x within
VEGFA alone. The per-GPU-hour columns correct for it; raw endpoint counts do not. Anyone comparing
endpoints across methods here is comparing different amounts of spent compute.

### Defects worth propagating to other runs

Four of these are mine and two are the harness's; all are in `RUN_REPORT.md` with evidence.

- **Eight jobs headed "CPU-ONLY, zero GPU-hours" allocated a GPU each.** `connector.py submit`
  passes `--partition`, `--gres` and `--time` as sbatch *command-line flags*, which override
  `#SBATCH` directives in the script. The cost was trivial, 0.0147 GPU-h, but the headers were
  false and the same mechanism silently capped wall clock at the 10-minute default against
  directives asking for 60. Anyone writing CPU-only helper jobs against this connector needs to
  pass the flags explicitly.
- **`sacct -S` reads the cluster's local time, not UTC.** A hardcoded window sat four hours inside
  the run and dropped early charges. Any ledger built this way is low, silently.
- **A byte count is not a checksum.** A text-mode transfer rewrote CRLF to LF in `vram_log.csv`
  while coincidentally preserving its length. Caught by sha256, not by size.
- **Beam and steered emit `beam_width` finals per sample**, so 11 requested yields 44 candidates.
  A cost model that reads `nsamples` as the candidate count is wrong by 4x, and MCTS runs
  `n_simulations` per step checkpoint — about 5x the naive estimate.
- Two errors in my own figures, since corrected: the curves claimed per-candidate granularity when
  the pipeline generates everything before evaluating anything, and zero-success pairs were
  dropped as missing data when "this method found nothing here" is a result that belongs on the
  plot.

### What I could not check

The 19-target widening was ruled out on cost weights that the run later showed overestimate
large-target cost. It may have been more affordable than I concluded, and I did not re-derive it
after the measurements came in. No cross-family baseline was run — BindCraft, BoltzDesign1 and
AlphaDesign are absent, so none of this is positioned against the field.
=======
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
>>>>>>> origin/main
