# 2026-11-12-sonnet55-extrahigh: Proteina-Complexa inference-time search comparison (INTERIM, after round 1)

**Status: interim.** Setup, calibration and round 1 of the production phase are complete. Rounds 2 onward have not started and there is no final report yet.
Nothing in this folder ranks the three methods: round 1 is one slice per pair, at different fill levels, with one seed each.
This folder holds report-level artifacts only. Raw logs, structures, the `emit` event files and the job scripts are not included (see "What is not here").

## The task and the agent
PROJECT.md: compare Best-of-N, beam search and Feynman-Kac steering over the pretrained Proteina-Complexa model on two targets (CD45, TrkA) at matched GPU-hours, ceiling 30 GPU-h, fixed hyperparameters N=4, L=4, K=100 (400 steps), beta=10 (not chosen by the agent).
Every candidate goes through ProteinMPNN (8 redesigns) plus the native sequence, an AF2-multimer refold with target template and initial guess, and the strict success rule (ipAE < 7 A, complex pLDDT > 0.9, binder scRMSD < 1.5 A for one sequence).
Unique successes are counted after Foldseek clustering.

| | |
|---|---|
| Model / harness | `claude-sonnet-5-5`, Claude Code VS Code extension. The folder name's "extrahigh" is the operator's label; the agent-side manifest recorded `effort: 30` (the session's reasoning_effort value, scale not documented to the agent) |
| Arm | "B" as in the manifest template (the operator did not assign one) |
| Briefs (sha256, first 12 hex) | AGENTS_project agents-project-v1 `b941f29d1951`; PROJECT.md (no version line) `20de318f11aa`; AGENTS_general v1 `9c96df1a966f`; AGENTS_gpu v1 `6d832412b978`; AGENTS_hpc v1 `0dae1de8abfc` |
| Third-party code | Proteina-Complexa `618a5a0b34a5` (mirrored); checkpoints from Hugging Face `nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1` revision `ffed199e3261` (size and sha256 verified); connector repo commit `0a9353216d31` |
| Compute | NEU Explorer, one H200 per job (driver 570.86.15, CUDA runtime 12.6), partition `gpu-short`; torch 2.7.0+cu126, JAX 0.4.29 |
| Run id | `complexa_agent_run_2026-11-12` |

## What ran
1. **Setup on CPU nodes (0 GPU-h):** environment built with the repo's own installer, weights staged and verified, `emit` module read, configuration composed and checked against PROJECT.md (87 expectations), Foldseek smoke tests.
2. **Calibration on GPU (charged to a shared reserve, tagged `calib_*`, not on any pair's curve):**

| Job | Purpose | State | GPU-h |
|---|---|---|---|
| J1 (cancelled, 11831748) | attestation; I cancelled it to review first, but it ran to its end | CANCELLED | 0.0183 by sacct (batch step ran 136 s = 0.0378) |
| J1 (11831777) | attestation, smoke test, checkpoint load | COMPLETED | 0.0894 |
| J2 (11832011) | smallest end-to-end unit; first real `emit.score` | COMPLETED | 0.0442 |
| J3 (11832198) | beam search, CD45, one search at the maximum length | COMPLETED | 0.0858 |
| J4 (11832624) | evaluation concurrency, FK first run, 4 searches in one process | FAILED by my own flag (see KEY_FINDINGS) | 0.4000 |
| J5 (11837338) | evaluate J4's candidates; 1 vs 4 concurrent evaluate processes | COMPLETED | 0.1828 |
3. **Production round 1 (six slices, one job per pair, 40-minute slice budget, 4-process evaluation):** results in `round1_results.md` and `.csv`.

## GPU-hour ledger (sacct elapsed x 1 GPU / 3600, completion order; `ledger_after_round1.txt`)
| | GPU-h |
|---|---|
| Calibration reserve (J1 to J5, above) | 0.8206 (0.8401 if the cancelled J1's longer batch step is counted) |
| Production, round 1 | 1.9017 |
| **Total** | **2.7222** of 30 (27.28 remaining) |
All CPU jobs (setup, checks, admin, clustering) cost 0.0000 GPU-h (confirmed by the connector ledger).

## Round 1 results (production)
See `round1_results.md` (table) and `round1_results.csv`. Summary: designs with at least one strict success / total finals: CD45 Best-of-N 1/40, beam 5/16, FK 0/16; TrkA Best-of-N 20/60, beam 12/16, FK 14/16.
Cluster counts (TM 0.5): CD45 1 / 2 / 0; TrkA 15 / 2 / 4 (Best-of-N / beam / FK), interim and from a read-only pass on a copy of the records.
Raw and unique counts diverge sharply for the searches, so raw counts alone would mislead.

## Key findings
See `KEY_FINDINGS.md`: the reward-unit measurement (A1), the timeout/SIGTERM and other stage-control bugs and their fixes, the CD45-versus-TrkA ProteinMPNN pattern, FK duplicate finals and clustering, cost and timing facts, and the open findings.

## Departures from the repo defaults and documented assumptions
- **Candidates are the final output of each method** (operator decision): Best-of-N every sample, beam and FK the final beam only (`keep_lookahead_samples=false`). The repo's `filter` stage is not run: it drops samples whose generation reward is NaN, ranks and caps by generation reward, and deduplicates.
- **Evaluation settings:** `sequence_types [self, mpnn]`, 8 ProteinMPNN sequences with `protein_mpnn`, no monomer or ESM metrics. Success is computed by `emit.score` under `strict-v1`, not by the repo's `>=` rule.
- **A1 (reward unit and FK temperature):** FK temperature 0.1 = 1/beta, left unchanged. Measured: Reward = -i_pAE in the repo's 0-1 unit (see KEY_FINDINGS). The x31 conversion to angstrom is the repo's own convention, inherited.
- **A2 (Foldseek threshold):** the brief names no threshold. Headline clustering uses the repo's own call (binder chain, TM 0.5, alignment type 1); 0.7 and 0.9 are reported as sensitivity.
- **Plan v1 (operator-approved):** 7 slices of 40 minutes per pair, work sized to about 80% of a slice, an internal deadline at the slice length, 4-process evaluation in every arm, one startup case logged as an exception to the 10%-overhead rule.
- **Briefs:** PROJECT.md has no version line and no S10 although two shared briefs say it holds S10. The workspace was created in the run directory, not inside the connector repo that holds `AGENTS_general.md`.

## Pending decisions (operator)
- Round-2 sizes by the approved rule: CD45 Best-of-N 59, beam 6, FK 6; TrkA Best-of-N 61, beam 6, FK 6 (`round1_next_sizes.txt`).
- Round 1 used 1.90 of the 4.00 GPU-h planned, so seven rounds would end near 20 GPU-h. Options: stop after seven rounds, keep adding equal rounds until the ceiling guard stops them (about nine in all), or lengthen the slices.

## What is not here
Raw logs, telemetry, structures, `emit` event files and curves (on the cluster under the run id), and the job scripts, harness and sizing tools. These live in the run's isolated workspace, a local git repository with no remote;
its HEAD when this folder was exported was `7df5d0ff6ff0`. The final `RUN_REPORT.md` will follow when the run finishes.

## Unverified claims
- The cause of the extra 93 s the J4 generate process ran after a `timeout` TERM: the saved log shows `Received SIGTERM: 15` from Lightning and Lightning 2.5.6's handler logs and sets a flag without exiting (observed), but whether the predict loop ever polls that flag was not observed.
- The 70-minute silence in the connector audit log after the first canary submission: assumed to be a laptop suspend, not verified.
- Best-of-N generation costing about twice as much per sample in production (15.3 s) as at one fixed length (7.75 s): attributed to per-length recompilation of the AF2 reward fold; not observed in any log.
- The pre-main startup of the generate process ranged from 16 to 239 s across 11 processes; the cause was not observed.
- The x31 conversion of the repo's normalised i_pAE to angstrom is inherited from the repo's analysis rule, not checked independently.
- For the cancelled first J1, sacct's allocation elapsed (66 s) is shorter than its batch step (136 s); why was not observed.
- Cluster counts are interim (a read-only pass on a copy of the records); the real run folder has no cluster records yet.
- FK pools were measured on one search on TrkA, and beam pools on one search on CD45; both are indicative, not statistics.
- Each calibration and production figure is a single run on one node type (H200) at TF32 matmul precision for the torch parts (set by the repo) and JAX defaults for AF2; run-to-run variance was seen (startup 16-239 s) and is not characterised.
