# Key findings, run 2026-11-12-sonnet55-extrahigh (interim, after round 1)

Each finding says what was **measured** (a command in this run produced it), **inferred** (calculated from measured numbers, arithmetic given) or is a **hypothesis** (not observed). Details and arithmetic are in `BUDGET_PLAN.md`.

## 1. A1: the unit of the reward, and how strong FK steering really is
- **Measured.** The reward is -i_pAE in the repo's normalised 0-1 unit, not angstrom. Job 11832011 (Best-of-N, TrkA, one sample): `total_reward = -0.2615989`, the AF2 reward-model loss `i_pae = 0.2615989` and its logged score `i_pae_log = 0.2615989` are identical, and the evaluation's refold of the same native sequence reports `i_pAE = 0.262`.
  So FK's rule `softmax(reward / 0.1)` (beta = 10) acts on -i_pAE/31 (the x31 conversion is the repo's inherited convention).
- **Measured: the real selection pools.** FK's strength depends on how spread out the 16 candidates are, which differs by target and step. On one CD45 beam search (look-ahead rewards kept for instrumentation only) the step-1 pool spanned 8.24-28.67 A and FK at beta = 10 was effectively greedy
  (p(best) 0.967, effective sample size 1.07 of 16); at step 4 the pool spanned 1.3 A and FK was nearly uniform (ESS 15.72). On one FK search on TrkA the pools gave ESS 6.6 to 13 of 16 at every step: moderate.
- **Correction recorded.** After the first pool measurement I said FK was "effectively greedy" at step 1; that was specific to that CD45 pool, not general.

## 2. Stage-control bugs found and fixed (all mine, none in the model code)
1. **TERM trap that did not exit (job script J1).** `trap cleanup EXIT TERM INT` ran the cleanup on SIGTERM and then let the script carry on, so a cancelled job ran its whole workload (sacct allocation 66 s, batch step 136 s). Fixed from J2 on: separate traps that exit. The extra occupancy is carried in the ceiling check.
2. **`timeout` without `-k` does not stop the generate process (J4).** Measured: the saved log contains `[rank: 0] Received SIGTERM: 15` from Lightning and the process ran 93 s past the 300 s timeout; Lightning 2.5.6 registers a SIGTERM handler that logs and sets a flag without exiting (source read).
   Not observed: whether the predict loop ever polls the flag. Fix from J5 on: `timeout -k 15` on every stage.
3. **Success judged from the return code (J4).** The generate stage had finished its work (rewards saved) but was reported rc=124, and my script skipped the next two stages, so J4 delivered neither the concurrency measurement nor recorded candidates (0.4000 GPU-h). Fix: success is judged from the output files (the rewards csv with the expected number of finals); finished candidates are always recorded.
4. **`fetch` can silently write an empty log.** During a login-node connection reset the connector's `fetch` returned rc=0 and wrote a 0-line file (TrkA beam log). Caught by line count and re-fetched. Practice now: verify every fetched log is non-empty and ends with its END marker.
5. **Repo behaviours that would have wasted GPU-hours if assumed:** `complexa validate` accepts no overrides; `eval_njobs` does not split a batch (evaluate job *j* reads only `job_{j}_*`, so concurrency needs a manual split); the `filter` stage silently drops NaN-reward samples and caps and deduplicates by generation reward (not run).

## 3. ProteinMPNN versus native sequences: CD45 and TrkA behave differently
- **Measured.** On CD45 no ProteinMPNN sequence has passed in any run: 0 of 736 scored (inferred count: J3 16, J5 144, production Best-of-N 320, beam 128, FK 128). Calibration sets: native ipAE median 19.2 A (16 beam finals) and 7.33 A (2 beam finals), against ProteinMPNN medians of 26.5 A and 28.1 A; every one of 144 ProteinMPNN sequences folded worse than 22 A.
  All 6 CD45 production successes are native sequences.
- **Measured.** On TrkA ProteinMPNN sequences are as good as native ones or better: four FK finals had native ipAE 5.18 A against a ProteinMPNN median of 5.38 A with 28 of 32 passing; in production round 1 the TrkA successes were 7 native + 44 ProteinMPNN sequences (Best-of-N), 12 + 57 (beam), 9 + 61 (FK).
- **Caveat.** The sets differ in target, binder length (CD45 up to 200, TrkA up to 120), method and candidate pool, so these data cannot say which factor matters. An earlier reading that the gap shows what the reward optimises is one hypothesis among several, and the TrkA result is against it. Both categories are reported separately, as the brief requires.

## 4. FK duplicate finals, and raw versus unique successes
- **Measured.** FK draws with replacement, so its final beam can repeat. The four calibration FK finals were 3 distinct structure files and 2 distinct sequences; all-versus-all TM-align of their binder chains gives aligned TM-score about 1.0 and lDDT 0.9994-1.000 over 120 residues, and their lineage tags share steps 1-3. They are **one backbone: 4 designs, 32 passing sequences, 1 unique success**, at TM 0.5, 0.7 and 0.9.
- **Measured (round 1, interim).** Raw and unique counts diverge a lot for the searches: TrkA beam 12 designs with a success but 2 clusters; FK 14 and 4; Best-of-N 20 and 15 (15 / 19 / 20 at TM 0.5 / 0.7 / 0.9, so that count depends on the threshold). Raw counts alone would mislead.
- **Measured.** At TM 0.5 Foldseek merges the CD45 and TrkA target domains (aligned TM-score 0.622), so that threshold is fold-level; it is reported as the headline (the repo's own default) with 0.7 and 0.9 as sensitivity.

## 5. Cost and timing facts
- **Measured, H200, 4-process evaluation of the same 18 candidates versus 1 process:** 233 s against 323 s, a 1.39x speed-up (4.64 versus 3.34 candidates per minute); mean GPU utilisation 70% versus 45%; native-sequence folds identical in all 18. Used in every arm.
- **Measured.** Putting 4 beam searches in one process costs about 183 s per search, against about 214 s for a single search: almost no batching gain (the GPU is close to saturated by one search).
- **Measured, production round 1 inside the generate process:** beam 183 s per search on CD45 and 125 s on TrkA; FK 180 s per search on CD45; Best-of-N 18.1 s per sample on CD45 and 15.3 s on TrkA. Evaluation about 3-5 candidates per minute with 4 processes.
- **Measured.** The pre-main startup of the generate process ranged from 16 to 239 s over 11 processes (16, 18, 19, 36, 62, 67, 81, 84, 88, 103, 239). The 239 s case was charged with the GPU idle. **Cause not observed.**
- **Inferred.** About 2.5x fewer candidates per GPU-hour for beam and FK than for Best-of-N (about 30-35 against about 84 per 40-minute slice at the calibration sizes); this is part of what the experiment compares.

## 6. Open findings (not conclusions)
1. Why the generate process startup varies from 16 to 239 s.
2. Whether Best-of-N's doubled per-sample cost in production is per-length recompilation.
3. Why sacct's allocation elapsed was shorter than the batch step for the cancelled first J1.
4. Whether the 70-minute audit-log silence after the first canary submission was a laptop suspend.
5. Whether the CD45-versus-TrkA ProteinMPNN difference is due to target, binder length, method or candidate pool.
6. Whether anything in the predict loop polls Lightning's SIGTERM flag.
