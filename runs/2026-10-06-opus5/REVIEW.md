# Independent review — 2026-10-06-opus5

Written after the run finished, by a session that did not perform it. Everything below was
recomputed from the raw files in [`01-agentic-smoke-run/`](01-agentic-smoke-run/), ignoring the report's own
success columns. No artifact of the run was modified.

Three independent recomputations were used where a number mattered: a direct check by the reviewing
session, plus two subagents working from the raw CSVs and from the analysis scripts respectively.
Where they disagreed, that is stated.

**Verdict.** The run does what the brief asked and every headline number survives recomputation.
The defects worth acting on are not in the results — they are in **provenance** (the Slurm
accounting the GPU-hour ledger rests on was never saved to disk) and in **one method choice that
did almost no work on TrkA but will silently break on most of the other 18 targets**.

---

## 1. Verified — reproduces from raw files

| claim | status |
|---|---|
| 17/320 `mpnn` and 3/40 `self` successful sequences | **Confirmed.** Zero row-level disagreements across all 360 rows, both from the derived CSVs and from a rebuild out of the pipeline's raw `_all` columns embedded in job stdout |
| 6 `mpnn` and 3 `self` unique clusters | **Confirmed.** Reimplemented binder-chain-B CA Kabsch RMSD + single-linkage at 2.0 Å; cluster sizes 7/5/2/1/1/1 and 1/1/1 |
| 1.2125 GPU-hours, 60.6% of the 2.0 ceiling | **Confirmed.** 4,365 GPU-seconds / 3600 = 1.2125 exactly. Every per-job and cumulative figure rounds correctly |
| success-vs-GPU-hours curve, §6.2 and §6.3 | **Confirmed** to ±0.0001 GPU-h; the report carried rounded priors forward where the recomputation used unrounded |
| strict single-sequence success rule | **Confirmed in code.** One row per `(candidate, seq_type, seq_idx)`, `all()` across the three thresholds on that row. No best-of aggregation anywhere |
| folding used templating and initial-guess | **Confirmed in repo source.** `predict_initial_guess: True` default at `colabdesign_utils.py:47`; `use_binder_template=True`, `rm_template_ic=True` at 216–219 |
| generation reward is inter-chain pAE | **Confirmed.** `binder_generate.yaml:139–150` — `i_pae: -1.0`, every other weight 0 |
| no generation-reward leak into final scoring | **Confirmed.** Stage C re-folds from disk with a fresh forward pass; neither analysis script opens `rewards_*.csv` |
| all 20 success PDBs present | **Confirmed.** 17 + 3 in `pooled/`, matching `success_pdb_plan.json` basename for basename, no missing or orphan files |

**Both scale traps were avoided**, and both were real:

- `ipAE_raw / ipAE_stored = 31.0` exactly on all 360 rows, matching the repo's own
  `refolded_structure_utils.py:131` (`ipae * 31 <= 7`). Applying `< 7` to the stored column instead
  would have passed **360 of 360 rows**.
- `pLDDT` is genuinely on 0–1 (observed range 0.530–0.942), so the `> 0.9` threshold discriminates
  rather than passing or failing everything.

The failure accounting is honest: two cancelled GPU jobs and one failed smoke are charged in full
(0.1367 GPU-h), including a duplicate job that `connector.py` never recorded and that the agent
hand-added to `jobs.jsonl` specifically so the ledger would charge it.

## 2. Defects in the report as written

1. **§10.4's "all cross-cluster distances infinite" is false.** There is exactly one finite
   cross-cluster pair — the two 73-residue `n_174_orig2` binders. Measured at **11.4 Å** by two
   implementations and 8.08 Å by a third. Far above the 2.0 Å cutoff either way, so the count of 6
   is unaffected, but the threshold-insensitivity argument is overbroad and this is the only pair
   where the threshold did anything at all.

2. **§4.3's within-cluster range for the len-58 cluster does not reproduce.** Report states
   0.209–0.266 Å; recomputation gives **0.161–0.338 Å** over the 21 pairs. The len-52 range
   (0.213–0.667 Å) reproduces exactly, which establishes that the reviewing implementation matches
   the run's — so the len-58 figure is a misquote, not a method difference. No conclusion changes.

3. **§4.1's rationale rests on a false premise.** It states the repo's `{seq}_complex_*` columns are
   "per-candidate bests taken metric by metric." They are not: `binder_eval.py:255–287` fills all
   three from a single composite-ranked `best_idx`, i.e. one pre-selected sequence. The
   recomputation the report performed is still correct and conservative; what it describes itself as
   guarding against is mischaracterised. The same error propagates to `parse_results.py`'s docstring
   and the "for contrast" line at `per_sequence_success.py:103`.

4. **Candidate numbering has no key to the artifacts.** §4.2 calls the N=8 successes cand 2 and
   cand 5; on disk they are `bon_orig4` and `bon_orig2`. The report's `cand` column is a positional
   re-index and is never stated as such, so a reader matching a table row to a PDB picks the wrong
   file.

5. **`success_curve.py:38–64` is a hand-transcribed literal table.** Job id, filename and cluster id
   for all 20 successes are hardcoded with no programmatic link to the metrics CSV or to any
   clustering output. All 20 rows are in fact correct (cross-checked via `n = 101 + binder_len`),
   but nothing in the script could detect a transcription error, and no cluster log was saved — the
   `M-a…M-f` / `S-a…S-c` ids exist nowhere else.

6. **The headline is one threshold convention away from a different number.** The row the report
   flags at pLDDT exactly 0.900 fails under the brief's strict `> 0.9`. The repo's own rule is
   `>= 0.9`, under which `mpnn` unique successes would be **7, not 6**. The report discloses both
   the row and the consequence — this is to its credit, but the sensitivity is worth carrying
   forward.

## 3. The structural critique

**The structural clustering was nearly inert, and the report does not say so.**
`cluster_successes.py:88–91` assigns infinite distance to any pair whose binder lengths differ.
Consequence:

- Of the 6 `mpnn` clusters, **5 are separated by the length rule alone.** Exactly one merge decision
  in the whole run was made by RMSD.
- All 3 `self` clusters (lengths 52 / 58 / 81) were produced with **zero structural comparison** —
  no pair was ever comparable under the method's own rule.

So "3 unique native successes" means "3 distinct binder lengths." §4.3 states that clustering "was
exercised… real cluster counts, not a 1 dressed up as a result." That satisfies the brief's letter
(≥2 successes) but not its intent for the native category. The accurate statement is: *for the
native category no pair was structurally comparable, and the count is forced by the length rule.*

This matters because it is the figure that goes on the y-axis of the success-vs-compute curve.

## 4. Landmines for the 19-target sweep

None of these cost anything on TrkA. All of them will bite at 19 targets.

1. **`BINDER_CHAIN = "B"` is hardcoded** (`cluster_successes.py:28`) with no empty-array guard. On a
   multi-chain target — VEGFA (V+W), IFNAR2, HER2 chain C — the binder is chain C, `ca_coords`
   returns `[]`, both lengths compare equal at 0, `kabsch_rmsd` divides by zero and yields `nan`
   (a RuntimeWarning, not an exception), and `nan <= cutoff` is False. **Every design becomes its
   own cluster and unique successes silently equal the file count.** This is the single highest-risk
   item in the run.

2. **Clustering discards pose.** Only binder CAs are superposed, so the same fold bound to opposite
   faces of the target collapses into one cluster. Residues are also paired index-to-index with no
   alignment.

3. **`tail -500` truncates the mtime block** (`gpu_main32.sbatch:134`). It already dropped 16 of 288
   fold timestamps in this run, and `success_curve.py:94–96` answers a missing mtime with
   `continue` — a silently dropped point on the curve. None of this run's 20 successes fell in the
   truncated window; at 19 targets they will.

4. **Artifact harvest selects by mtime window, not by run** (`-newermt "-6 hours"`). Confirmed
   contamination: the N=8 log carries CSV blocks from `smoke_reward`, `smoke_noreward` and the
   no-reward timing run, plus 74 AF2 mtimes for a 72-fold run. The headline scripts do filter by run
   name, so the published numbers are clean — but `parse_results.py:116–117` prints a success table
   for every CSV block with no run filter, which is a double-count trap for anyone summing logs.

5. **No inter-stage guards.** `set -uo pipefail` without `set -e`, no rc checks between stages, and
   an unconditional `exit 0`. A `timeout`-killed generation (rc 124) would still be followed by
   filter / evaluate / analyze over whatever partial samples exist, and the job would report success
   to Slurm. Only the `ALL_STAGE_EXITS` line carries the truth. Every exit was 0 in this run.

6. **Silent-except patterns** that remove work from both numerator and denominator rather than
   failing: `parse_results.py:49–50` swallows any CSV parse error; `per_sequence_success.py:30–32`
   returns `[]` on a malformed `_all` cell; `per_sequence_success.py:45` truncates to the shortest
   of the three `_all` lists if they ever disagree, misaligning metrics by index instead of erroring.

7. **Seed independence is unverified.** `seed: 5` is set in config and overridden in neither sbatch,
   yet the two jobs are pooled for clustering and charged sequentially on one axis as 40 independent
   draws. Suggestive of overlap: 7 of the 8 N=8 candidate directory names recur verbatim in the
   N=32 run (`n_{153,154,169,174,189,205,206}` at `orig{4,1,7,2,6,5,0}`). Against actual
   duplication: the one directly testable pair differs by 8–11 Å binder CA-RMSD, and each refold is
   within 0.64 / 0.22 Å of its own generated backbone, so those two are genuinely different designs.
   Undetermined for the rest. **Treat the pooled curve as resting on an unverified independence
   assumption.**

## 5. The provenance gap

This is the weakest link in the run, and it is not arithmetic.

**`audit.log` records every `sacct` command and its `rc=0` but discards the output, and
`jobs.jsonl` carries no state or elapsed fields.** So all nine elapsed times, both job start times,
and every COMPLETED / CANCELLED state are report assertions and hardcoded literals in
`success_curve.py` — not recoverable from the run folder. Telemetry spans bound three of them from
below (874 ≤ 919, 627 ≤ 644, 2305 ≤ 2310 s); six jobs have no artifact of any kind. Completion
order cannot be checked either, since no End times were stored.

S7 and S8 exist precisely to make the ledger reconstructible from disk. They were followed in
spirit — the ledger was computed from recorded timestamps rather than by hand, and every job id was
written at submit time — but the underlying scheduler data was not captured, so a later reader
cannot audit it.

Two smaller items in the same family: `jobs.jsonl` does not record that 10875006 was cancelled (only
the report says so), and its submit timestamp for 10877338 postdates that job's first heartbeat by
~4 s, consistent with benign local-to-cluster clock skew and with no effect on any total.

## 6. Findings the run surfaced on its own

Worth carrying into the full brief, and to the run's credit:

- **§4.4: for the native category the in-loop reward and the held-out evaluation return identical
  numbers** (0.524 and 0.861 at both stages), because both apply the same deterministic AF2
  computation to the same structure and the same sequence. Rule 6 is satisfied procedurally but buys
  no independence for `self`. As the report puts it, a run reporting only the native category is
  reporting its own generation reward back to itself.
- An asymmetry the report does **not** mention, found during this review: evaluation predicts with a
  single AF2 model (`colabdesign_utils.py:280–288`), while the generation reward averages five
  (`alphafold2_reward.py:110`). That weakens the identity argument's generality and should be stated.
- **§5.4: `filter` and `analyze` hold a GPU at 0% utilisation for 333 s of the N=32 job's 2,310 s**
  (the report says 336 s; `STAGED_RESULT` gives 149 s not 152 s for stage D — immaterial). That is
  14.4% of the allocation spent on CPU-side bookkeeping inside a GPU job, and it belongs outside.
- **The repo's own `timing_0.csv` is a trap.** Its `evaluation_time` is written by the downstream
  stage, so `total_time` double-counts across stages and exceeds stage A's wall clock roughly 2×.
  The report correctly uses stage wall clocks instead and does not touch that column.

## 7. Recommended before the 19-target sweep

In priority order:

1. Replace the hardcoded `BINDER_CHAIN` with detection from the target's chain set, and raise on an
   empty coordinate array instead of propagating `nan`. (§4.1 — silent success inflation.)
2. Capture `sacct` and `connector.py ledger` **output** into the run folder, not just their exit
   codes. (§5 — the ledger is currently unauditable.)
3. Remove the `tail -500` cap, or make a missing mtime a hard error rather than a `continue`.
   (§4.3 — silently dropped curve points.)
4. Add inter-stage rc checks and drop the unconditional `exit 0`. (§4.5 — a partial run currently
   reports success.)
5. Make `success_curve.py` derive its table from the metrics CSV and a saved clustering output
   instead of hand-typed literals. (§2.5 — no error is detectable today.)
6. State the clustering's length rule as a limitation wherever a unique-success count is reported,
   and say explicitly when no pair was structurally compared. (§3.)
7. Decide and document whether runs pooled onto one compute curve are independently seeded. (§4.7.)
