# Budget allocation plan, v0 (written before the first GPU job)

Run id `complexa_agent_run_2026-11-12`. Written 2026-11-12, before any GPU job is submitted.
Every number is tagged **inherited** (taken from a named file), **inferred** (calculated, arithmetic shown, also in
`scripts/plan_arithmetic.py` -> `plan/plan_arithmetic_output.txt`) or **chosen** (my decision, no external source, R1).
**No measured numbers exist yet.** Nothing below is a per-fold or per-step timing, because none has been measured.

## 1. What PROJECT.md fixes

| Fact | Value | Tag / source |
|---|---|---|
| Ceiling, including setup inside the allocation, failures, cancels, retries | 30 GPU-h | inherited, PROJECT.md "Compute" |
| Pairs | 3 methods x 2 targets = 6 | inherited, PROJECT.md |
| Allowance rule | same GPU-h for each method on a given target; a method or target that cannot get a fair share is reported under-resourced | inherited, PROJECT.md |
| Curve | successes vs cumulative GPU-h, completion order, comparable at any point, per method and target | inherited, PROJECT.md |
| Beam / FK | N=4, L=4, K=100, 400 steps, beta=10 (not mine to change) | inherited, PROJECT.md |
| Evaluation per candidate | 1 native + 8 ProteinMPNN sequences = 9 AF2 folds | inherited, PROJECT.md |
| Best-of-N cap | N <= 51,200, "stopped early if the wall-clock limit is reached" | inherited, PROJECT.md |
| Downloads staged outside the allocation | do not count | inherited, PROJECT.md |

From the operator briefs: one curve point per job (AGENTS_project.md); `job_cost` recorded for every job including CPU-only
and failed ones (AGENTS_project.md); a CPU job on `--partition=short` costs no GPU-hours (AGENTS_project.md; to be confirmed on the
first CPU job via `connector.py ledger`); `gpu-short` walltime 2 h with 2 concurrent GPUs, `gpu` 8 h with 4, at most 8 submitted
jobs (AGENTS_hpc.md, preflight output); request the GPU model, never a bare gres (S3).

## 2. Derivation

### 2.1 The shape of the budget
Fairness plus "failures count against the ceiling" forces the split

    30 = R + 6 x A

where R is a **shared reserve** for everything that is not a pair's productive work, and A is the **equal allowance** each
of the six pairs gets. Failures go into R, not into the pair that happened to suffer them, otherwise a pair's allowance would
depend on luck. Environment build and downloads need no GPU (CPU nodes on `short`, login node), so they are not in R.

### 2.2 Work per candidate, from PROJECT.md's own numbers (inferred)

One independent beam or FK search (source for the look-ahead behaviour: `search/beam_search.py` and
`search_utils.generate_samples_to_completion`, which continues each candidate from its checkpoint step to step 400):

    update rounds S              = 400 / 100                        = 4
    branch trajectory-steps      = 4 x (4 x 4) x 100                = 6,400
    look-ahead remaining steps   = 300 + 200 + 100 + 0              = 600  per trajectory
    look-ahead trajectory-steps  = 16 x 600                         = 9,600
    total                        = 6,400 + 9,600                    = 16,000 trajectory-steps = 40 single-sample generations (16,000 / 400)
    search reward folds          = 4 x 16                           = 64   (look-aheads are still computed: selection needs their rewards)
    candidates kept (v0.2)       = final beam only                  = 4 per independent search   (operator decision, section 3 item 1)
    evaluation folds / search    = 4 x 9                            = 36

Per kept candidate that is 16,000 / 4 = 4,000 denoising trajectory-steps (= 10 x Best-of-N's 400) and 64 / 4 = 16 search-phase reward folds, plus the same
9 evaluation folds every method pays. So for beam and FK the search-phase folds (16 per kept candidate) outnumber the evaluation folds (9 per kept candidate);
for Best-of-N there are 9 evaluation folds and no search-phase fold that I know of (the repo's filter stage may compute a reward; to verify in calibration).
Whether folds or denoising dominate wall-clock, and whether a reward fold costs the same as an evaluation fold, is unknown until measured. (v0 counted
68 PDBs / 576 evaluation folds per search; superseded.)

**Best-of-N cap check (inferred).** 51,200 x 9 = 460,800 evaluation folds. The allowance below is 16,800 s, so the cap would
bind only at <= 0.0365 s per fold. That is far below anything I expect for an AF2-multimer pass, so I expect the wall-clock
limit, not N=51,200, to stop Best-of-N. This is an expectation, to be checked against the measured per-fold time.

### 2.3 What I cannot know yet, and how the plan copes
Per-fold seconds, per-step seconds, VRAM and the fixed per-job overhead `o` (container start, imports, loading a 2.93 GB
model and a 4.10 GB autoencoder, AF2 parameters, JAX compile) are all unmeasured. So the plan fixes what PROJECT.md lets me
fix (R, A, equal slices, order of work, stop rules) and makes slice length a **rule** that a measurement finalises.

### 2.4 Reserve R (chosen, built from worst-case caps)
Every non-production GPU job gets a `--time` cap, so its worst-case charge is known before it runs. Elapsed time is what is
charged, so a cap is an upper bound. One H200 each.

| Job | Purpose | Cap | Attempts allowed | Worst case |
|---|---|---|---|---|
| J1 attest | S2 hardware attestation, GPU import and load checks of the built environment | 15 min = 0.25 h | 2 (one retry) | 0.50 h |
| J2 calibrate | S4: smallest unit first, then scale up; measure VRAM, per-fold and per-step time, startup overhead `o`, longest indivisible unit `u` for each method, on the largest binder (CD45, up to 200 residues) and on TrkA | 30 min = 0.50 h | 2 (one retry) | 1.00 h |
| Failure cushion | production jobs that crash or are cancelled, charged in full | | | 0.50 h |

    R = 0.25 x 2 + 0.50 x 2 + 0.50 = 2.00 GPU-h

Calibration designs and scores are recorded through `emit` like everything else but are tagged `calibration`, and they are
not counted on any pair's curve, because their hours come from R.

### 2.5 Allowance A

    A = (30.0 - 2.0) / 6 = 4.6667 GPU-h per pair   (28.0 GPU-h productive in total)

### 2.6 Slices: rule first, provisional number second
One curve point per job, so a pair needs several jobs to have a curve with shape. Each job pays `o` again, and a job can only
stop between indivisible units, so slice length `s` must satisfy:

    (a)  o <= 10% of s              (chosen: overhead no more than a tenth of a job)
    (b)  u <= s / 4                 (chosen: at least four whole units fit in a slice)
    (c)  k = floor(A / s) >= 3      (chosen: fewer than three points is not a curve)

**Provisional:** s = 40 min, k = 7, because 7 x 40 min = 280 min = 4.6667 h = A exactly. It holds if the measured
o <= 4 min and u <= 10 min (0.10 x 40, and 40 / 4). If J2 shows otherwise, I recompute s and k from the rule, for all six pairs
at once, and issue plan v1 before any production job. If (c) cannot hold for a pair, that pair is reported under-resourced.

### 2.7 Order of work: interleaved rounds, so methods match at any point
Production runs in **rounds**. Round j submits one job per pair (6 jobs, same `s`, same GPU model, same budget). The next round
starts only after the current round's jobs have ended and their cost is recorded. At any moment every pair has had the same
number of equal slices, so the curves are comparable along their whole length and a stop at the ceiling cannot leave one pair
ahead of another. Provisional cumulative production hours after round j: 4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0.

All production jobs use one GPU model (`gpu:h200:1`), because GPU-hours on different cards are not the same amount of compute. I
do not fall back to A100 or V100 inside the matched set; I wait. If that ever changes it is reported against every number it touches.

How a job meets its budget (v0.3, revised after reading the repo): the repo runs `generate` and `evaluate` as separate subprocesses (`cli_runner.run_step`), each paying Python imports,
checkpoint loading and AF2 compilation, and Hydra's `main` cannot sensibly be looped in one process. So a job is **one generate process plus one evaluate process, sized from the throughput
measured in calibration** (number of samples or searches chosen to finish at about 80% of the slice), with `--time` about 10% above the budget as a hard backstop. If calibration shows the
per-process overhead is small enough to run several units per job, I will say so in plan v1; the choice is made from measurement, not now. Generation and the full evaluation of a candidate both
happen inside the job, so evaluation time is charged to the pair. Unspent budget is not charged (the job simply ends sooner).

### 2.8 Charging and the stop rule
- Ceiling check before every submission: spent so far + the `--time` caps of every job already in flight + this job's cap must be <= 30.
- Ledger = `connector.py ledger` plus `sacct` output saved to files (S7, S11), in completion order.
- A job that produced no evaluated candidate (crash, cancel, timeout before a unit finished) is charged in full, to **R**. A job that
  produced candidates is charged to its pair, even if it ended on a timeout.
- **Update rule.** If cumulative non-production spend exceeds R, A is recomputed as (30 - spent_non_production - committed) / 6, equal for
  all six pairs, and the plan is reissued.
- **Top-up.** Unused R is released at the end as one extra equal round: slice = (30 - spent - committed) / 6, never unequal.
- Stop at the ceiling and report where I got to; no extension is requested.

### 2.9 What would be reported as under-resourced
A pair is under-resourced if (i) rule (c) fails for it, (ii) its job could not complete a single indivisible unit plus the evaluation of the
candidates it produced inside one slice, or (iii) its cumulative equal share was cut by failures charged to it. Applied equally to targets.

## 3. Interpretations I am making (flagged, because they change cost, not the ceiling)

1. **"Candidate" = the final output of each method (operator decision, replaces my v0 reading).** Best-of-N: every sample it generates. Beam and FK: the final beam
   only (4 per independent search). Look-ahead samples are computed because selection needs their rewards, but they are **not kept, not evaluated and not counted**:
   `keep_lookahead_samples: false`, a deliberate change from the repo default (`true`). The operator approved this and cited `ERROR_REGISTER.md` as the reason; that file is not
   in my brief set, I have not read it, and I do not restate its contents. I still do not pre-filter any method's candidates by generation reward before evaluation.
   **The repo's `filter` stage is not run, for any method (v0.3; this replaces my v0.2 sentence that kept its dedup default).** Reading `filter.py` showed that it raises if there
   are no reward files, silently drops every sample whose generation reward is NaN, then ranks and caps by generation reward and removes identical sequences. That is a pre-filter by generation
   reward, which I committed not to do, and it is not a step in PROJECT.md's pipeline. Consequence: FK draws with replacement, so its final beam can contain identical structures
   (certainly so if Reward is in angstrom, A1). Those copies are evaluated like any other candidate (distinct design ids), counted as raw successes, and collapsed by the Foldseek clustering
   into one unique success. I report the number of finals, the number of distinct sequences among them, and the number evaluated.
2. **Reward units and FK temperature: see Documented assumption A1 (section 6).** It changes how strongly FK steers by orders of magnitude, so it is
   not folded into this list as a detail.
3. **Evaluation settings that differ from the repo defaults** (needed to match PROJECT.md): `sequence_types: [self, mpnn]`, `num_redesign_seqs: 8`,
   `inverse_folding_model: protein_mpnn`, monomer metrics and ESM metrics off (not asked for, and they cost GPU time). Success is computed by
   `emit.score` under `strict-v1` (ipAE < 7, pLDDT > 0.9, scRMSD < 1.5), not by the repo's `>=` rule.
4. **Independent searches per job.** The repo batches `nsamples: 4` independent binder lengths per search call. I will set the batch so the
   indivisible unit satisfies rule (b); this is a batching choice, not a change to N, L, K, steps or beta.
5. **Checkpoints** come from Hugging Face `nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1` revision `ffed199e32612b98ffa04f4640d34d37b137fca5`
   (ungated; `complexa.ckpt` 2,934,289,381 B, `complexa_ae.ckpt` 4,100,101,779 B), as PROJECT.md says, although the repo's own `download_startup.sh` uses NGC.

## 4. Discrepancies in the briefs, to carry into the report
- PROJECT.md has no `<!-- version -->` line and no S10, although `AGENTS_general.md` and `AGENTS_project.md` both say it holds S10.
- `AGENTS_general.md` places the workspace "inside the directory containing this file" (inside the connector git repo); I used the run directory.
- AGENTS_project.md's `emit.design` example uses `method="independent"`; the valid method strings are to be read from `emit.py`.

## 5. Plan log
| Version | When (UTC) | Change |
|---|---|---|
| v0 | 2026-11-12 | initial, before any GPU job |
| v0.1 | 2026-11-12 | replaced my "expect -(ipAE/31)" sentence with documented assumption A1 and its numbers, at the operator's request; no budget figure changed |
| v0.2 | 2026-11-12 | operator approved: finals only (no look-ahead candidates), A1 calibration-measures-the-unit, Hugging Face checkpoints. Section 2.2 and 3.1 rewritten (4 candidates and 36 evaluation folds per search, was 68 and 576). R, A, slices, rounds unchanged: they do not depend on candidate count |
| v0.3 | 2026-11-12 | filter stage dropped for all methods (3.1); job = one generate + one evaluate sized from calibration (2.7). Found while reading code, before any GPU job. No budget figure changed |
| v0.4 | 2026-11-12 | A2 added (Foldseek threshold); progress ledger added (section 7: J1 done, R spent so far). No budget figure changed |
| v0.5 | 2026-11-12 | A1 measured on real beam pools; calibration findings (section 8). No budget figure changed; plan v1 (slice length, k) waits for J4 |
| v0.6 | 2026-11-12 | J4 findings and corrections (section 9), including a correction to my A1 reading. No budget figure changed; plan v1 still waits for the evaluation-concurrency measurement (J5) |
| v0.7 | 2026-11-12 | J5 findings (section 10): evaluation cost, concurrency, native-versus-MPNN, first scored successes (calibration). Plan v1 proposed in section 10, not yet applied |
| v1 | 2026-11-12 | plan v1 approved by the operator (sizing rule, 4-process evaluation in all arms, 11.6% startup exception logged as-is); clustering dry run (section 11); production template (section 12), not yet submitted |
| v1.1 | 2026-11-12 | round 1 canary wave done (section 13): two production slices recorded; a sizing concern for CD45 Best-of-N raised, decision pending |
| v1.2 | 2026-11-12 | round 1 complete (section 14): all six slices recorded; round-2 sizes by the approved rule; the under-fill leaves budget unspent, policy decision pending |

## 6. Documented assumptions (stated, not resolved)

### A1. What "beta = 10" multiplies: the unit of Reward in Feynman-Kac steering
**PROJECT.md says:** sub-sample with probability proportional to `exp(beta x Reward)`, beta = 10; "Reward ... the negative of the ipAE score of the designed complex".
It does not say whether ipAE is in angstrom (the unit of its success rule, ipAE < 7 A) or the model's normalised value (angstrom / 31).

**Observed in the source (commit 618a5a0b, this session, by reading it):**
- `search/fk_steering.py`: `logits = rewards / temperature`, then `softmax`, then `torch.multinomial(..., num_samples=beam_width, replacement=True)`. So
  `temperature = 0.1` is exactly `exp(beta x Reward)` with beta = 1/0.1 = 10. The shipped default (`fk_steering.temperature: 0.1`) is that value.
- `rewards/alphafold2_reward.py`: `total_reward = sum(weight x aux["losses"][key])`, and the shipped config sets `i_pae: -1.0` (all other weights 0).
  `standardize_reward` only packages a dict; it does no scaling or standardisation.
- The evaluation side reports `i_pAE` from `prediction_metrics["i_pae"]`, and the analysis multiplies it by 31 (`i_pAE*31 <= 7.0`), so the evaluation metric is normalised.

**Not observed:** the unit of `aux["losses"]["i_pae"]`, which is what the reward actually uses. A comment in `extract_results` says the loss and the logged score "differ";
ColabDesign is not installed here and I have not read it. So I do not know whether the reward is -ipAE in angstrom or -ipAE/31. I am not going to guess that.

**What each reading means, computed** (`scripts/fk_temperature_numerics.py` -> `plan/fk_temperature_numerics_output.txt`; beta = 10, temperature = 1/beta = 0.1, pool of 16
candidates per sample = 4 beams x 4 branches, 4 draws with replacement; the pools are hypothetical, evenly spaced ipAE values, **not data**):

| ipAE gap between two candidates | weight ratio if Reward is in A: exp(10 d) | weight ratio if Reward = ipAE/31: exp(10 d / 31) |
|---|---|---|
| 0.5 A | 148.4 | 1.175 |
| 1 A | 2.203e4 | 1.381 |
| 5 A | 5.185e21 | 5.017 |
| 15 A | 1.394e65 | 126.3 |

| Hypothetical pool | Reward unit | p(best) | ESS (1/sum p^2, of 16) | expected distinct candidates in 4 draws |
|---|---|---|---|---|
| 15 A spread (10..25 A) | A | 1.0000 | 1.00 | 1.00 |
| 15 A spread | ipAE/31 | 0.2773 | 6.18 | 3.16 |
| 3 A spread (22..25 A) | A | 0.8647 | 1.31 | 1.46 |
| 3 A spread | ipAE/31 | 0.0970 | 14.72 | 3.61 |
| (reference) uniform | | 0.0625 | 16 | 3.64 |
| (reference) beam search top-4 | | 1 (deterministic) | | 4 |

Reading the table: in angstrom, beta = 10 is a near-deterministic pick, and because FK draws **with replacement** the four beams collapse onto one lineage (1.00 distinct
of 4 on the wide pool), which is less diverse than beam search. In normalised units it is mild steering, close to uniform when the siblings' ipAE values are within a few angstrom.
To get the "Reward in A, beta = 10" pressure from a reward expressed as ipAE/31 you would need T = 0.1/31 = 0.003226 (beta = 310). To get the normalised pressure from a reward in A you would need T = 3.1 A (beta = 0.3226).

**What I will do, and not do:**
1. Run the repo's reward path and the repo's `temperature: 0.1` **unchanged**. PROJECT.md fixes beta = 10 and says not to choose my own; I will not change beta or the temperature under either reading.
2. Treat "Reward" as whatever unit the shipped reward carries. This is the assumption. It matches PROJECT.md's formula under whichever unit the repo uses, and it is the only reading that lets me run the model as released.
3. **Measure** the unit in calibration (J2): log `total_reward` beside the same fold's `i_pAE` (and `i_pAE*31`) for a few candidates, and report the ratio. The result goes into the report next to every FK number,
   with the matching row of the table above.
4. If the measured unit is angstrom, the FK curves are the near-greedy, collapsing regime; if it is ipAE/31, they are the mild-steering regime. Either way the report says which, and that the other
   reading was **not run** because the budget cannot cover a second FK arm (it would cost another 2 x A = 9.3333 GPU-h at the equal-share rate, which does not fit in the 30 GPU-h ceiling).
   If you want the other reading run instead, that is a change to the brief, and it needs to be made before the first production round.

**A1 measured (job 11832011, Best-of-N, TrkA, 1 sample, L=120; H200; reward model = AF2 multimer, initial guess, 3 recycles).** The Best-of-N rewards CSV has 49 columns; the reward-model
columns are prefixed `af2folding_`. Row values: `total_reward = -0.2615989`, `af2folding_i_pae = 0.2615989`, `af2folding_i_pae_log = 0.2615989` (loss and logged score identical), and the
evaluation's refold of the same native sequence reports `i_pAE = 0.262`. So Reward is -i_pAE in the repo's 0-1 unit, **not** angstrom: the "Reward in A" reading is excluded and the
"Reward = ipAE/31" rows of the table above apply to FK at temperature 0.1 (beta = 10). Under the repo's x31 rule 0.2616 corresponds to 8.11 A (the harness uses the evaluation's value,
8.122 A). Caveats: x31 -> angstrom is the repo's own convention (inherited, not verified independently here); the repo rounds the evaluation's i_pAE to 3 decimals, a resolution of 0.031 A
after x31. **Still not measured:** reward spreads on real beam/FK candidate pools, which decide how strong the steering really is (planned, section 8). My `A1_READOUT` line in J2 printed
None only because it looked up unprefixed column names; that was my script's error, the values are in the same log.

**A1 measured on real beam pools (job 11832198, CD45, one search at L=200, N=4, L=4, K=100; look-ahead rewards kept for instrumentation only; H200).** Rewards are -i_pAE in the repo's
0-1 unit again (row 0: total_reward -0.8676577, af2folding_i_pae 0.8676577, i_pae_log 0.8676577, ratio 1.000000). For each search step the 16 candidates a selector would choose among, with the
FK rule softmax(reward / 0.1) (beta = 10), four draws with replacement:

| Step (denoise to) | ipAE range, x31 (A) | spread (A) | p(best) | ESS of 16 | expected distinct in 4 draws | probability mass on beam's top-4 |
|---|---|---|---|---|---|---|
| 100 | 8.24 - 28.67 | 20.44 | 0.9672 | 1.07 | 1.13 | 0.978 |
| 200 | 8.13 - 28.20 | 20.07 | 0.2718 | 4.67 | 2.90 | 0.906 |
| 300 | 7.24 - 28.32 | 21.08 | 0.1271 | 11.86 | 3.52 | 0.439 |
| 400 | 7.22 - 8.55 | 1.33 | 0.0769 | 15.72 | 3.63 | 0.300 |

Reading: at step 1 the pool is so spread out that FK at beta = 10 is effectively greedy (all four draws land on the same candidate, 1.13 distinct of 4); by step 4 the pool has tightened to 1.3 A and
FK is close to uniform (uniform would be ESS 16, mass 0.25). Only step 1 is the same distribution FK would see; steps 2-4 come from beam trajectories (top-k survivors), so for FK they are indicative only.
This replaces the hypothetical pools above for this target. One search, one target: not a statistic. The 4 finals were 4 distinct sequences and each was identical to one of the 16 step-4 look-aheads (4 of 4),
confirming the plan item.

### A2. The Foldseek threshold behind "unique successes"
**PROJECT.md says:** collapse near-duplicate successful designs by structural similarity, "Use Foldseek as the clustering method". It gives no threshold.

**Observed in the source:** the repo's own count of successful designs (`analyze.py` lines 1442-1451, `metrics/diversity.py` defaults) clusters the **binder chain** of each success with
`foldseek easy-cluster --alignment-type 1 --cov-mode 0 --min-seq-id 0.0 --tmscore-threshold 0.5`.

**Measured (job 11831633, Foldseek 39b02b9fd8fea53a26a13ce638bfda616a0e2003, TM-align mode, CPU):** between the CD45 domain structure and the TrkA domain structure (two different proteins)
the aligned TM-score is 0.622 (query-normalised 0.617, target-normalised 0.553, lDDT 0.519, 107 aligned residues). Job 11831617's `easy-cluster` at 0.5 correspondingly put CD45, an identical copy and the
TrkA domain in one cluster. So 0.5 is a fold-level criterion: it can merge different proteins, which is looser than "near-duplicate". Not observed: how it behaves on designs.

**What I will do:** the headline "unique successes" uses the repo's convention (binder chain, TM 0.5, alignment-type 1, cov-mode 0, min-seq-id 0) as the documented assumption. I will also report the
number of clusters at stricter thresholds (0.7 and 0.9, chosen by me, no external source) for the same successes, as a sensitivity table. Re-clustering is CPU-only, so changing the headline later costs no GPU-hours;
the headline threshold is yours to change.

## 7. Progress ledger (updated as jobs finish; GPU-hours from sacct, completion order)
| Job | What | State | GPU-h | Charged to |
|---|---|---|---|---|
| 11831469, 11831511, 11831514, 11831521, 11831617, 11831633, 11831703, 11831719, 11831906 | CPU jobs C0-C6b, admin A1 | various | 0.0000 each (gres gpu:0, confirmed by `connector.py ledger`) | none |
| 11831748 | J1 attempt 1 (cancelled by me; the script nevertheless ran to its end) | CANCELLED | 0.0183 by sacct (66 s). Batch step ran 136 s = 0.0378; the larger figure is carried against the ceiling | R |
| 11831777 | J1 attempt 2 (operator-approved resubmit) | COMPLETED | 0.0894 (322 s) | R |
| 11831906 | admin A1 (CPU) | COMPLETED | 0.0000 | none |
| 11832011 | J2 smallest end-to-end unit (reward-model init + 1 BoN sample + 1-candidate evaluation + emit) | COMPLETED | 0.0442 (159 s) | R |
| 11832077 | admin A2 (CPU) | COMPLETED | 0.0000 | none |
| | **cumulative by sacct** | | **0.1519** (0.1714 conservative) | R spent 0.1519 of 2.0000 |
| 11832198 | J3 beam-search calibration (CD45, 1 search at L=200, 2 finals evaluated, 18 emit scores) | COMPLETED | 0.0858 (309 s) | R |
| 11832077 | admin A2 (CPU) | COMPLETED | 0.0000 | none |
| | **cumulative by sacct** | | **0.2378** (0.2573 conservative) | R spent 0.2378 of 2.0000 |

## 8. Calibration findings so far (measured on H200 unless stated; all single-sample or single-search runs, so they are costs of units, not statistics)
| Quantity | Value | Source |
|---|---|---|
| Fixed cost of a generate process (imports + checkpoint load + reward-model init) | 30 s, 65 s, 108 s (3 runs, 3 nodes) | J3, J2, J1b logs |
| Beam search, 1 search, CD45, L=200 (complex 288 residues), 64 reward folds | 230 s for the whole generate process; about 200 s after startup | J3 TIMING |
| Step intervals (log timestamps "branched": 10:38:27, 10:39:46, 10:40:35, 10:41:12) | 79 s, 49 s, 37 s, then about 23 s to the end | J3 log |
| Evaluation, 2 candidates x 9 folds, L=288, one compile | 77 s for the whole evaluate process | J3 TIMING |
| Evaluation, 1 candidate x 9 folds, L=221, one compile | 58 s for the whole evaluate process | J2 TIMING |
| Peak GPU memory (nvidia-smi, fp32 params, TF32 matmul) | 18,148 MiB beam generate; 6,261 MiB evaluate; of 143,771 MiB | J3 telemetry |
| GPU utilisation | beam generate mean 68.6% (max 100%); evaluate mean 22.3% (max 100%) | J3 telemetry |
| Chain layout, both targets | target chain A, binder chain B; the repo's last-chain rule agrees (TrkA: A 101 / B 120; CD45: A 88 / B 200) | J2, J3 |

Inferred from the step intervals (arithmetic: T2 = 3d + c = 49 s, T3 = 2d + c = 37 s, so d = 12 s per 100 denoising steps of a 16-candidate batch and c = 13 s for 16 reward folds, about 0.8 s each; T1 = 4d + c = 61 s
predicted against 79 s observed, the difference being first-call compilation): a search is about 63% denoising (48 s branching + 72 s look-ahead) and about 27% reward folds. Look-ahead is what makes a search expensive.
Not yet known: how cost scales with several searches per process, how evaluation scales with concurrent processes, and FK's own run (its path has not been executed).

Observation on two evaluated beam finals (not a result): the native sequence scored ipAE 7.22 and 7.32 A, pLDDT 0.895 and 0.890, scRMSD 0.87 A (just outside the success rule on ipAE and pLDDT),
while all 16 ProteinMPNN redesigns scored ipAE 27.5-28.5 A. The reward was optimised on the native sequence, so the two categories may behave very differently; both are reported separately as required.

## 9. J4 findings (job 11832624, state FAILED by my own flag, 1440 s = 0.4000 GPU-h) and corrections
**Ledger.** J4 0.4000 GPU-h charged to R in full. Admin jobs 11832494 and 11834826 (CPU) 0.0000. Cumulative by sacct 0.6378 (0.6573 conservative); R spent 0.6378 of 2.0000.

**What went wrong, all in my script.**
1. S1's generate had **finished** (log: "Generation job finished", "Total generation time: 147.80 s", 12 rewards saved) but the stage was marked rc=124 because it ran 393 s against my 300 s timeout. `timeout` sent SIGTERM at 300 s and the process kept
   running for another 93 s. My script then treated rc=124 as "no usable candidates" and **skipped S2 and S3**, which were the point of J4 (evaluation concurrency, and 12 recorded Best-of-N candidates). Result: 0 emit records.
   Hypothesis, consistent with the log but not verified: Lightning installs a SIGTERM handler under Slurm that defers exit. Fix: `timeout -k 15`, and decide success from the artifacts (rewards file and finals count), not from rc.
2. The generate process spent **239 s before reaching main** (log: stage started 11:18:12, "Starting generation job" 11:22:11). The GPU was idle for all of it (0.0% utilisation, 1 MiB used): 240 s = 0.0667 GPU-h of the 0.4 charged. Pre-main startup of the generate process across this run:
   16, 36, 62, 84 and 239 s. Cause not observed (hypothesis: slow shared-filesystem reads).

**Measured (H200).**
| Stage | Result |
|---|---|
| S1 Best-of-N, CD45, 12 samples, L=200 | generation 147.8 s inside main; generator-fold ipAE 21.99-28.64 A (mean 27.39 A), all 12 above 21 A; chains A 88 / B 200, rule agrees; peak 15,414 MiB |
| S4 FK steering, TrkA, 1 search, L=120 (first execution of the FK path) | rc=0, 241 s stage, 154.9 s inside main; 68 rows (64 look-ahead + 4 final); finals ipAE 5.16-5.17 A by the generator's fold, **2 distinct sequences of 4** (FK draws with replacement); each final identical to a step-4 look-ahead (4 of 4); chains A 101 / B 120; peak 13,238 MiB, mean util 42.3% |
| S5 beam, CD45, 4 searches in one process, L=200 | 796 s stage, 732.6 s inside main (J3's single search: about 214 s); step "branched" intervals 255, 193, 147 s against 79, 49, 37 s for one search (x3.2, x3.9, x4.0); 16 finals, 14 distinct; generator-fold ipAE 10.42-23.05 A (mean 17.93 A); peak 27,170 MiB, mean util 79.9% |

**FK's own pools (TrkA, one search, beta = 10, four draws with replacement):**
| Step | ipAE range (A) | spread (A) | p(best) | ESS of 16 | distinct in 4 draws |
|---|---|---|---|---|---|
| 100 | 6.06 - 26.77 | 20.71 | 0.177 | 7.32 | 3.26 |
| 200 | 4.76 - 26.67 | 21.92 | 0.207 | 6.61 | 3.19 |
| 300 | 4.60 - 22.79 | 18.19 | 0.120 | 10.87 | 3.48 |
| 400 | 4.59 - 11.32 | 6.74 | 0.092 | 12.96 | 3.56 |

**Correction to my A1 reading.** After J3 I wrote that FK at beta = 10 is "effectively greedy" at step 1. That was true of J3's one CD45 pool (ESS 1.07 of 16) but it is **not general**: FK's own TrkA pools give ESS 6.6 to 13 of 16, i.e. moderate steering at every step.
Steering strength depends on the pool, and the pool depends on the target and the search. Two searches on two targets are not enough to say more.

**Inferences.** Putting four searches in one process gives almost no speed-up: about 183 s per search against about 214 s for a single search (x1.17 at most), and the per-step intervals scale x3.2 to x4.0. The GPU is already close to saturated by one search, consistent with J3's 69% mean utilisation. So the cost of a beam or FK candidate is about
50 s of search per final regardless of batching, plus evaluation.
Generate-process startup is a heavier tail than the 10%-of-a-slice rule assumed: at 239 s it alone is 10% of a 40-minute slice.

**Not measured, still open:** evaluation concurrency (1 versus 4 processes), the native-versus-MPNN comparison on a decent sample (the 12 Best-of-N candidates are all poor binders, so they are the wrong set for it), and any evaluation of FK finals. The 12 Best-of-N candidates, the 4 FK finals (ipAE about 5.2 A by the generator's fold) and the 16 beam finals all still exist on scratch under runs/j4_11832624/inference/.

## 10. J5 findings (job 11837338, COMPLETED, 658 s = 0.1828 GPU-h; H200)
**Ledger.** Cumulative by sacct 0.8206 (0.8401 conservative); R spent 0.8206 of 2.0000. CPU jobs C7, C8, C9 and admin A4, A5 cost 0.0000.

**Recorded through emit (all calibration, method strings calib_*; not on any pair's curve).** 22 designs, 198 scores, 0 problems: J4's 16 beam finals (CD45, seed 7008) 144 scores, J3's 2 remaining finals (CD45, seed 7003) 18 scores, 4 FK finals (TrkA, seed 7007) 36 scores.
Strict-v1 successes: **0 of 162** CD45 sequences; **32 of 36** TrkA FK sequences (4 native + 28 ProteinMPNN), on all 4 FK designs. The four FK designs are 3 distinct structure files and 2 distinct sequences (ids 64 and 67 byte-identical): FK draws with replacement.
The curve (job 11837593) shows 4 raw successes and `clustering_present: false`: the "unique" figure is an uncollapsed count until Foldseek clusters are recorded, and the number of clusters among these four is not yet known.

**Native sequence versus ProteinMPNN sequences (ipAE in A = i_pAE x 31; display tally, emit computes success).**
| Set | Candidates | Native ipAE (median, range) | MPNN ipAE (median) | MPNN sequences with ipAE < 7 | all three criteria: native / MPNN |
|---|---|---|---|---|---|
| CD45 beam finals from J4 (generator-fold ipAE 10.4-23.1 A) | 16 | 19.20 A (10.42 - 23.06) | 26.52 A (n=128) | 0 | 0 / 0 |
| CD45 beam finals from J3 (7.2-8.5 A) | 2 | 7.33 A (7.32 - 7.35) | 28.05 A (n=16) | 0 | 0 / 0 |
| TrkA FK finals | 4 | 5.18 A (all four) | 5.38 A (n=32) | 28 of 32 | 4 / 28 |
Reading: on CD45 every one of the 144 ProteinMPNN sequences folded worse than 22 A, even when the native sequence reached 7.3 A. On TrkA the MPNN sequences are as good as the native (median 5.38 vs 5.18 A) and 28 of 32 pass.
The gap is therefore **not general**. It is confounded: target (CD45 vs TrkA), binder length (200 vs 120), method (beam vs FK) and candidate pool all differ between the sets, so these data cannot say which of them matters. The earlier reading that it shows what the reward model optimises is one hypothesis among several,
and the TrkA result is against it (the FK reward also optimises the native sequence, yet MPNN does as well there).

**Evaluation cost and concurrency (J5, measured; CD45 complex 288 residues unless stated).**
| Run | Result |
|---|---|
| 18 candidates, 1 process | 323 s whole process = 3.34 candidates/min (17.9 s per candidate incl. startup); mean GPU util 45.0%; peak 6,261 MiB |
| 4 FK candidates (TrkA, 221 residues), 1 process | 92 s = 23 s per candidate incl. startup |
| 18 candidates, 4 concurrent processes (4 threads each) | 233 s = 4.64 candidates/min; mean util 69.9%; peak 25,034 MiB |
| speed-up 4 processes vs 1 | **1.39x** |
| native-sequence folds, 1 vs 4 processes | identical for all 18 candidates (worst absolute difference 0.0000 in i_pAE, pLDDT, scRMSD) |
Inferred: with startup about 39 s (two-point solve from J2 and J3, assuming similar per-candidate cost at 221 and 288 residues) the marginal single-process cost is about (323 - 39) / 18 = 15.8 s per candidate; four processes give a per-candidate cost inside each process about 2.7x higher, so contention caps the gain near 1.4x with this setup.
Not tested: other splits (for example 2 processes with 8 threads).

**Inferred cost per candidate and per 40-minute slice** (assumes linear scaling, no evaluation concurrency, 240 s kept for startup; BoN generation 93 s for 12 samples = 7.75 s per sample from J4's log; beam 183-214 s per search = 46-54 s per final; FK on TrkA 155 s per search = 39 s per final):
| Arm | s per candidate (generate + evaluate 17.9) | candidates per slice = 2160 s / that |
|---|---|---|
| Best-of-N | 7.75 + 17.9 = 25.7 | about 84 |
| Beam (CD45) | 46-54 + 17.9 = 64-72 | about 30-34 |
| FK (TrkA) | 39 + 23 = 62 | about 35 |
Beam and FK therefore see about 2.5x fewer candidates per GPU-hour than Best-of-N. With 4-process evaluation (x1.39 on the evaluation share only) Best-of-N rises to about 104 per slice and beam to about 32-37.

**Plan v1, proposed (not applied; needs the operator's approval).**
1. Keep 7 slices of 40 min (A = 4.6667 GPU-h per pair). Rule (a) overhead <= 10% of a slice: typical startup 70-110 s (3-5%), worst observed 239 + 39 = 278 s (11.6%); rule (b) beam unit about 272 s <= 600 s; rule (c) k = 7 >= 3. All hold, with one observed exception to (a).
2. A job = one generate process + one evaluate stage, sized from measured throughput to about 80% of its slice (round 1 from the numbers above; later rounds scaled by the previous round's measured throughput for the same pair), with an internal deadline at the slice length: evaluation is stopped at the deadline with `timeout -k`, candidates that finished are recorded, the rest are reported as generated-but-unevaluated. `--time` is the slice + 6 min as a backstop only.
3. All arms use the same evaluation setup; whether to use 4-process evaluation is a separate decision (it favours Best-of-N's absolute candidate count more than beam's, but it is common to all arms and real compute efficiency).
4. Unspent reserve is released at the end as equal extra time on the last round. R now has 2.0 - 0.8401 = 1.1599 GPU-h left, of which 0.5 stays as the failure cushion.

## 11. Clustering and per-pair curve dry run (CPU job 11838410, zero GPU-hours, on a COPY of the run's records; the real run folder was not touched)
Tool: `harness/cluster_and_curves.py` (sha256 09c123a1...). Clusters the binder chain (last chain in the file) of each pair's successful designs with `foldseek easy-cluster --alignment-type 1 --cov-mode 0 --min-seq-id 0.0 --tmscore-threshold T`
(the repo's own call; T = 0.5 headline, 0.7 and 0.9 sensitivity), writes `emit.cluster` only for the headline, and draws each pair's curve with emit's own `curve()` on a folder holding only that pair's records.
Tested first locally with a stand-in Foldseek on fake records, then on the real ones.

Result on the real records (328 records, 3 calibration pairs, 25 designs, 225 scores):
| Pair (calibration) | designs | successful designs | successful sequences | clusters at TM 0.5 / 0.7 / 0.9 |
|---|---|---|---|---|
| CD45 calib_beam_search | 20 | 0 | 0 | 0 / 0 / 0 |
| TrkA calib_best_of_n | 1 | 0 | 0 | 0 / 0 / 0 |
| TrkA calib_fk_steering | 4 | 4 | 32 | **1 / 1 / 1** |
The four FK finals are one backbone: all-versus-all TM-align between their binder chains gives aligned TM-score 1.008 (Foldseek's normalisation can exceed 1) and lDDT 0.9994-1.000 over 120 aligned residues, so the answer does not depend on the threshold.
Their metadata tags share the lineage `s0to100br2-s100to200br3-s200to300br2` and differ only in the last branch (`s300to400br0..3`): four siblings of a single trajectory (observed from the tags; the inference is that FK's with-replacement draw picked the same parent each time).
So for that one search: 4 designs (3 distinct files, 2 distinct sequences, 32 passing sequences) are **1 unique success**. This is the writeup example for "raw versus unique" and for "FK draws with replacement".
Whole-run curve on the copy after the headline clusters: raw 4, unique 1, clustering_present True. The venv has matplotlib 3.11.2, so the PNGs are drawn (the admin jobs use the system Python, which has none).
Calibration caveat: J5 served three pairs, so its full cost appears in each pair's curve; production jobs serve one pair each, so this does not arise there.

## 12. Production slice template (not yet submitted; operator review pending)
Template `jobs/templates/prod_slice.sbatch.tpl`, generator `scripts/make_prod_job.py`; six round-1 scripts rendered under `jobs/generated/prod_r1_*.sbatch`. One job = one (target, method) pair.
Round-1 sizes (conservative: sized from the L=200 calibration numbers with margin for a slow node and the worst startup seen, because the rewards file is written only when generation ends and a generate timeout would lose the job): Best-of-N 60 samples; beam and FK 4 searches (16 finals).
Seeds: generation 10000 + 100 x round + 10 x pair index, evaluation +1..+4; pair index CD45 {best_of_n 0, beam_search 1, fk_steering 2}, TrkA {3, 4, 5}.
Later rounds: candidates_per_second = evaluated / (elapsed - 120 s); next size = 1800 s x that x 0.92, clipped to 0.5x-1.6x the previous size and converted (Best-of-N: samples; beam and FK: candidates / 4 searches). Round 1 will under-fill; that is intended.
Ceiling check before each submission: spent so far (conservative 0.8401) + the 46-minute caps (0.7667 GPU-h each) of every job in flight + this job's cap <= 30. Unused reserve (2.0 - 0.8401 = 1.1599, of which 0.5 is the cushion) goes into the last round as equal extra time.

## 13. Round 1 canary wave (production, counted on the pair curves) - jobs 11840238 and 11840257, both COMPLETED, FAIL=0, no timeout, no problems
**Ledger.** CD45 beam 1158 s = 0.3217 GPU-h; TrkA Best-of-N 1762 s = 0.4894 GPU-h; together 0.8111, charged to their pairs. Cumulative by sacct 1.6317; of that R (non-production) is 0.8206 (0.8401 conservative), production 0.8111. Admin A6 (job 11841343) recorded the costs through emit.
**Session note.** After the submit command the connector's SSH calls returned rc=255 at 21:52:23Z and the audit log has no entry until 22:59:30Z (my next call). The jobs were unaffected. Hypothesis, not verified: the laptop was suspended. Nothing was submitted in that window; the canary gate was intact.

| | CD45 beam_search | TrkA best_of_n |
|---|---|---|
| size, seed | 4 searches (16 finals), 10110 | 60 samples, 10130 |
| binder lengths drawn | 111-185 | 51-119 |
| generate: whole stage / inside main | 838 s / 732.3 s (183 s per search) | 1013 s / 916.2 s (15.3 s per sample) |
| evaluate, 4 processes | 302 s for 16 candidates (3.2 per min) | 680 s for 60 candidates (5.3 per min) |
| total, share of the 2400 s slice | 1156 s, 48% | 1761 s, 73% |
| finals present, binder chain rule | 16 of 16, agrees 16 of 16 | 60 of 60, agrees 60 of 60 |
| scores recorded | 144 | 540 |
| designs with a success / sequences passing | 5 (all native) / 5 | 20 (7 native, 16 MPNN) / 51 |
| generator-fold ipAE of finals | 5.59 - 17.43 A (median 7.47) | 4.01 - 26.75 A (median 19.50) |
| lowest ipAE among sequences also passing pLDDT and scRMSD | 5.58 A | 3.91 A |
| clusters at TM 0.5 / 0.7 / 0.9 (interim, read-only copy) | 2 / 2 / 2 | **15 / 19 / 20** |
Interim only, from C11 (job 11841380) on a copy of the records; the real run folder has no cluster records yet (they are written once, at the end, with --emit-headline), so the live curve still counts 29 raw successes as "unique".
Reading: on TrkA the cluster count depends on the threshold (20 successful designs collapse to 15 at TM 0.5, which is fold level, to 19 at 0.7, 20 at 0.9); on CD45 the 5 successes are 2 backbones at every threshold.

**What this validated for production.** Beam search with different binder lengths in one process; Best-of-N as 4 batches of 16; 4-process evaluation with 4 and 15 candidates per process; the finals check, gather and record steps; the PROD_SUMMARY line. No SIGTERM message, no timeout, no unparseable stats.
**Sizing findings.** Best-of-N generation in production costs 15.3 s per sample, twice the 7.75 s measured at one fixed length. Likely cause (hypothesis, not observed): the AF2 reward fold is recompiled for each distinct binder length and every sample has its own length. Generation used 65% of its 1560 s cap with the shorter TrkA lengths.
**Concern for the four jobs not yet submitted:** CD45 binders are longer (80-200, mean about 140, against TrkA's 50-120, mean about 85), so CD45 Best-of-N at 60 samples may take 1.25-1.5x longer per sample: about 1150-1380 s inside main plus about 100 s of startup, close to the 1560 s generate cap, and a generate timeout loses the whole job (the rewards file is written only at the end).
Proposed change, pending the operator: CD45 Best-of-N round-1 size 60 -> 40. All other round-1 sizes unchanged. Round-2 sizes by the approved rule: CD45 beam = 6 searches (16 / 1036 s x 1656 s = 25.6 candidates -> 6.4 searches, clipped to 1.6 x 4 = 6.4 -> 6); TrkA Best-of-N = 60 (60 / 1641 s x 1656 s = 60.5).

## 14. Round 1 complete (six production slices, all COMPLETED, FAIL=0, no timeout, nothing unevaluated, no harness problems)
**Ledger.** Round-1 production cost 1.9017 GPU-h (sum of the six rows below); cumulative by sacct 2.7222 = reserve 0.8206 (0.8401 conservative) + production 1.9017. Remaining to the 30 ceiling: 27.28 (27.26 conservative). Admin A7 (job 11842648) recorded the costs.
Round 1 used 1.90 of the planned 4.00 (6 x 0.6667): the conservative round-1 sizes filled 31-73% of the slices.

| Pair | size | finals | elapsed (fill) | GPU-h | designs with a success | sequences passing (native + MPNN) | clusters at TM 0.5 / 0.7 / 0.9 (interim) |
|---|---|---|---|---|---|---|---|
| CD45 best_of_n | 40 samples | 40 | 1237 s (52%) | 0.3436 | 1 | 1 (1 + 0) | 1 / 1 / 1 |
| CD45 beam_search | 4 searches | 16 | 1158 s (48%) | 0.3217 | 5 | 5 (5 + 0) | 2 / 2 / 2 |
| CD45 fk_steering | 4 searches | 16 | 1107 s (46%) | 0.3075 | 0 | 0 | 0 |
| TrkA best_of_n | 60 samples | 60 | 1762 s (73%) | 0.4894 | 20 | 51 (7 + 44) | 15 / 19 / 20 |
| TrkA beam_search | 4 searches | 16 | 848 s (35%) | 0.2356 | 12 | 69 (12 + 57) | 2 / 2 / 4 |
| TrkA fk_steering | 4 searches | 16 | 734 s (31%) | 0.2039 | 14 | 70 (9 + 61) | 4 / 4 / 5 |
Cluster counts come from C12 (job 11842668) on a copy of the records; the real run folder has no cluster records yet. Generator-fold ipAE range of finals: CD45 BoN 6.63-28.45, beam 5.59-17.43, FK 7.40-21.21 A; TrkA BoN 4.01-26.75, beam 4.09-20.70, FK 4.89-8.67 A. Lowest ipAE among sequences passing pLDDT and scRMSD: CD45 6.63 / 5.58 / 7.41 (BoN / beam / FK); TrkA 3.91 / 4.09 / 4.87.
Read with care: one slice per pair, different fill levels, one seed. Raw and unique counts differ a lot for the searches (TrkA beam: 12 designs, 2 clusters; FK: 14 designs, 4 clusters; Best-of-N: 20 designs, 15 clusters). On CD45 no ProteinMPNN sequence has passed in any run so far: 0 of 736 scored (inferred count: J3 2 candidates x 8 = 16; J5 18 candidates x 8 = 144; production CD45 Best-of-N 40 x 8 = 320, beam 16 x 8 = 128, FK 16 x 8 = 128; 16 + 144 + 320 + 128 + 128 = 736). Every CD45 success is a native sequence: 6 in production (1 Best-of-N + 5 beam). On TrkA ProteinMPNN sequences pass more often than native ones.

**Timing (generate process inside main / pre-main startup).** CD45 BoN 724 s (18.1 s per sample) / 18 s; CD45 beam 732 s (183 s per search) / 103 s; CD45 FK 719 s (180 s per search) / 67 s; TrkA BoN 916 s (15.3 s per sample) / 88 s; TrkA beam 501 s (125 s per search) / 81 s; TrkA FK 503 s / 19 s. Pre-main startup so far (11 generate processes): 16, 18, 19, 36, 62, 67, 81, 84, 88, 103 and 239 s; cause still not observed.
Evaluation with 4 processes: CD45 BoN 475 s for 40; beam 302 s and FK 294 s for 16; TrkA BoN 680 s for 60; beam 245 s and FK 200 s for 16.
First FK run on CD45 completed without a problem. CD45 Best-of-N at 40 used 750 s of its 1560 s generate cap.

**Incident.** During fetching, the cluster login reset one connection (`kex_exchange_identification: Connection reset by peer`). The connector's `fetch` returned rc=0 for the TrkA beam job but wrote an EMPTY log (0 lines), because it stores whatever the remote `cat` returned. I noticed it from the line count, re-fetched (218 lines), and checked that the other three logs end with their END marker. Lesson: after any fetch, verify the log is non-empty and ends with its END line.

**Round-2 sizes by the approved rule** (`scripts/next_sizes.py`, output in `results/round1_next_sizes.txt`; elapsed from sacct):
| Pair | round-1 size | rate (candidates per s) | unclipped next | round-2 size |
|---|---|---|---|---|
| CD45 best_of_n | 40 | 0.03581 | 59.3 samples | 59 |
| CD45 beam_search | 4 | 0.01541 | 6.4 searches | 6 |
| CD45 fk_steering | 4 | 0.01621 | 6.7 searches | 6 |
| TrkA best_of_n | 60 | 0.03654 | 60.5 samples | 61 |
| TrkA beam_search | 4 | 0.02198 | 9.1 searches | 6 (cap 1.6x) |
| TrkA fk_steering | 4 | 0.02606 | 10.8 searches | 6 (cap 1.6x) |
Expected round-2 fill (inferred from the round-1 rates): CD45 pairs about 73-78%, TrkA Best-of-N about 74%, TrkA beam and FK about 50% (the 1.6x cap holds them back one more round). Generate-cap check at the worst startup seen (239 s): CD45 Best-of-N 59 x 18.1 = 1068 s + 239 = 1307 s and CD45 beam/FK 6 x 183 = 1100 s + 239 = 1339 s, both under the 1560 s cap.

**Budget implication, decision pending.** If rounds 2-7 average about 3.0 GPU-h each (round 2 is expected at about 2.65), the plan's seven rounds end near 20 GPU-h, leaving about 9 GPU-h of the ceiling unused. PROJECT.md says to stop at the ceiling and report where I got to. Options: (a) keep seven rounds and stop below the ceiling; (b) keep adding rounds of the same 40-minute slices for all six pairs, equally, until the ceiling guard stops them (about nine rounds in all); (c) lengthen the slices.

