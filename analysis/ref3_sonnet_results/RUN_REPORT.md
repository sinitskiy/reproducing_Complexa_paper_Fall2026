# RUN_REPORT — success vs. GPU-hours for four inference-time search methods on Proteina-Complexa

Run id `ref3-binder-search-20261209-r2` · agent `claude-sonnet-5-5` (arm "B" = template literal, no brief assigns one) · harness: Claude Code desktop app (Claude Agent SDK) ·
cluster: NEU Explorer, A100 only · workspace `/Users/vishakshashikumar/Projects/workspace` · briefs and their sha256 are in `run_manifest.json`.

Tags: **[M]** measured in this session (command and artifact named) · **[I]** inferred by me from measured numbers (reasoning shown) · **[H]** inherited from a brief, the repo or its README, not re-measured here.
Every constant carries its source. Nothing was pushed anywhere; all commits are local.

---

## 1. Result

![unique successes vs cumulative A100 GPU-hours, completion order](results/curves/curves_unique_successes.png)

`results/curves/curves_unique_successes.png` (unique successes, Foldseek TM 0.5) · `results/curves/curves_raw_successes.png` (raw successes) · per-cell step data `results/curves/curve_<cell>.csv` ·
colours as the brief asks (BoN green, Beam red, FKS purple, MCTS blue). The x-axis is the cell's own jobs' cumulative Slurm GPU-hours in **completion order** (end time from sacct).

**Each cell had the same allowance (3.5 GPU-h) and ended between 3.377 and 3.469 GPU-h.** One run per cell; there are no replicate seeds (see §8).

### Table 1 — final per cell [M] (`results/cell_table.csv`, `results/term_stats.csv`, `results/clustering_raw/`)

| target | method | GPU-h | candidates scored | raw successes | unique successes (completion order) | unique, range over 4 orderings |
|---|---|---:|---:|---:|---:|---:|
| Claudin1 | Best-of-N | 3.4517 | 528 | 3 | **3** | 3–3 |
| Claudin1 | Beam | 3.4403 | 92 | 43 | **13** | 13–13 |
| Claudin1 | FKS | 3.4689 | 96 | 7 | **2** | 2–2 |
| Claudin1 | MCTS | 3.4297 | 19 | 9 | **8** | 8–8 |
| Derf21 | Best-of-N | 3.4506 | 636 | 109 | **48** | 46–48 |
| Derf21 | Beam | 3.4694 | 140 | 100 | **13** | 13–15 |
| Derf21 | FKS | 3.3861 | 136 | 83 | **16** | 16–16 |
| Derf21 | MCTS | 3.3767 | 28 | 17 | **14** | 14–14 |

Totals: 1675 candidates scored, 371 raw successes, 117 unique (completion order). The 117 `cluster` records were written exactly once (checked: 117 records, 0 duplicate ids, `results/cluster_run/events`).
The orderings are: completion order, its reverse, and two seeded shuffles (seeds 11 and 22, chosen by me). Foldseek's greedy clustering depends on input order, so the range is the honest figure; it is non-zero for Derf21-BoN and Derf21-Beam only.

### Table 2 — comparison at the same compute [M] (`results/curves/common_grid.csv`)

Unique successes after each cell's jobs that had *finished* by that cumulative GPU-hour mark. 3.25 is the last grid mark at which every cell has real data (the smallest cell total is 3.3767, so rows ≥ 3.5 would repeat a cell's last value and are not used).

| GPU-h | Claudin1 BoN | Beam | FKS | MCTS | Derf21 BoN | Beam | FKS | MCTS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.00 | 0 | 5 | 0 | 3 | 22 | 4 | 3 | 2 |
| 2.00 | 3 | 7 | 1 | 6 | 32 | 9 | 9 | 5 |
| 3.00 | 3 | 10 | 2 | 6 | 42 | 11 | 16 | 13 |
| 3.25 | 3 | 10 | 2 | 8 | 45 | 11 | 16 | 13 |

### What the data show and do not show

1. **The ranking depends on the target [M].** On Claudin1 Beam is ahead (13 unique), then MCTS (8), BoN (3), FKS (2). On Derf21 BoN is far ahead (48; 46–48) of FKS (16), MCTS (14) and Beam (13; 13–15).
2. **Per candidate, the search methods are much better; per GPU-hour, BoN produces far more candidates [M].** Success rate per scored candidate: Claudin1 BoN 3/528 = 0.57 %, Beam 43/92 = 46.7 %, FKS 7/96 = 7.3 %, MCTS 9/19 = 47.4 %;
   Derf21 BoN 109/636 = 17.1 %, Beam 100/140 = 71.4 %, FKS 83/136 = 61.0 %, MCTS 17/28 = 60.7 %. Candidates scored per GPU-hour: BoN 153.0 and 184.3, Beam 26.7 and 40.4, FKS 27.7 and 40.2, MCTS 5.5 and 8.3 (Claudin1 and Derf21).
3. **Raw successes overstate the search methods because their successes are redundant [M].** Unique/raw at TM 0.5: Derf21 Beam 13/100 = 13 %, FKS 16/83 = 19 %, BoN 48/109 = 44 %, MCTS 14/17 = 82 %; Claudin1 Beam 13/43 = 30 %, FKS 2/7 = 29 %, MCTS 8/9 = 89 %, BoN 3/3 = 100 %.
   MCTS's high ratio rests on 17 and 9 raw successes, so it carries little weight.
4. **[I] Why the ranking flips.** BoN's success rate on Claudin1 is 0.57 %, so its high throughput (528 candidates) yields only 3 successes; on Derf21 its rate is 17 %, and throughput plus diversity win. This is a reading of the table, not a tested cause: the two targets differ in size, hotspots and difficulty at once.
5. **What I do not claim.** No method is "best". With one run per cell I cannot say whether Derf21 Beam 13, MCTS 14 and FKS 16 differ, nor whether Claudin1 Beam 13 vs MCTS 8 would survive a second seed. Claudin1-FKS's low rate (7.3 % against Beam's 46.7 % with identical n_branch, beam_width and 4-finals-per-element) is **not diagnosed**.

---

## 2. What was run

[H] = from `PROJECT_ref3.md` / the repo; the rest are my choices, sources stated.

| item | value | source |
|---|---|---|
| model | Proteina-Complexa, repo commit `618a5a0b34a5b038e8c124315f395273d71537ff` (no edits) | `third_party/PROVENANCE.md` [M] |
| checkpoints | HF `nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1` at revision `ffed199e32612b98ffa04f4640d34d37b137fca5`; `complexa.ckpt` sha256 `589db174…19e9`, `complexa_ae.ckpt` `35f8865e…0816` (full values in `results/env/joblogs/r2-dl-cpu_12545002.out`) | [H] brief; hashes [M] |
| targets | Claudin1 (`12_Claudin1`: A1-188, hotspots A31/A46/A55/A152, binder 80-175), Derf21 (`18_DerF21`: A1-118, hotspot A10, binder 70-185) | `configs/targets/targets_dict.yaml`, checked against the brief [M] |
| methods | best-of-n, beam-search, fk-steering, mcts (repo `search.algorithm`) | [H] |
| search settings | repo defaults: beam/FKS `n_branch=4, beam_width=4`, FKS `temperature=0.1`; MCTS `n_simulations=20, exploration_prob=0.5, exploration_constant=1.0`; **BoN `replicas=4`** (mine, so a BoN element yields 4 finals like a beam element) | repo config [H]; replicas mine |
| search reward | AF2 `reward_weights.i_pae: -1.0`, all other weights 0 (repo default), `use_initial_guess: true`, `use_multimer: true`; composed config line 692 | `results/env/validated/composed_*.yaml` [M] |
| candidate | a `final` sample only; lookahead samples are not evaluated (`keep_lookahead_samples: false`) but their search cost is charged; `filter_samples_limit: 100000`, `dedup_sequence: false`, so no candidate is dropped before evaluation | PLAN.md §2 [M] |
| sequence | the model's own (`sequence_types: [self]`), no ProteinMPNN redesign | brief step 1 [H] |
| evaluation | AF2 re-fold of the complex with the repo's pipeline, then my own re-scoring; the generation reward is never used as an evaluation score | brief step 5 [H] |
| success | ipAE < 7 Å **and** pLDDT > 0.9 **and** scRMSD < 1.5 Å, strict, all on one sequence | brief step 5 [H]; encoded in `rules.json` rule `binder_success_ref3` |
| unit conversion | `self_complex_i_pAE` is 0–1; ipAE(Å) = value × 31 (the repo's scale) | repo `chunk_driver` constant `IPAE_SCALE = 31.0` [M] |
| clustering | `foldseek easy-cluster --alignment-type 1 --cov-mode 0 --min-seq-id 0.0 --tmscore-threshold 0.5` on **chain B of the refolded complex only** (script verifies each file holds only chain B with exactly `binder_length` CA atoms), per (target, method), 4 input orderings | mirrors repo `diversity.py`; threshold [H] |
| seeds | round seed = first 8 hex digits of `sha256("<run_id>\|<cell>\|chunk<k>\|round<j>")` → integer in [0, 2³²−1]; one stream per cell, no replicate | `driver/chunk_driver.py` [M] |
| compute unit | Slurm job rows: `ElapsedRaw × allocated GPUs / 3600` (job row only, steps not double counted) | `tools/sacct_snapshot.py` [M] |
| software | Python 3.12.16, torch 2.7.0+cu126, jax 0.4.29 / jaxlib 0.4.29+cuda12.cudnn91, numpy 1.26.4, uv 0.13.13; 220 pins in `results/env/logs/uv_pip_freeze_12545050.txt`; Foldseek tarball sha256 `5b1e0151…9c2e`, version `da3e1228…d430` | built by the repo's own `env/build_uv_env.sh` [M] |

**Matched compute.** Each cell ran as a sequence of Slurm jobs ("chunks") with a time budget T chosen per method (BoN 1800 s, Beam and FKS 2700 s, MCTS 3600 s at first, shorter near the end) so whole search elements fill a chunk; rounds inside a chunk are sized from the measured time of the previous round
(`driver/chunk_driver.py`). The orchestrator (`tools/orchestrate.py`) stopped a cell once it had spent ≥ 3.5 × 3600 − 600 = 12000 GPU-s; no cell exceeded the allowance of 3.5 × 3600 = 12600 GPU-s (largest realised: 12490). Chunk length is bookkeeping; only the per-cell total is fixed.
Realised cell totals (GPU-s): 12385, 12426, 12488, 12347, 12490, 12422, 12190, 12156 → spread (12490 − 12156) / 12156 = 2.75 % [M].

---

## 3. Parts of the success rule [M] (`results/term_stats.csv`)

Thresholds are read from `rules.json`, not retyped; the count of candidates passing all three equals emit's own `success` flag in every cell (0 mismatches), and `validate.py` independently reports 371 of 1675.

| cell | scored | ipAE < 7 Å | pLDDT > 0.9 | scRMSD < 1.5 Å | all three | median ipAE (Å) | median pLDDT | median scRMSD (Å) | min ipAE (Å) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Claudin1-BoN | 528 | 4 | 32 | 473 | 3 | 23.65 | 0.801 | 0.648 | 6.42 |
| Claudin1-Beam | 92 | 43 | 69 | 92 | 43 | 7.08 | 0.909 | 0.464 | 5.83 |
| Claudin1-FKS | 96 | 8 | 30 | 96 | 7 | 8.32 | 0.891 | 0.507 | 5.80 |
| Claudin1-MCTS | 19 | 9 | 14 | 18 | 9 | 7.07 | 0.907 | 0.439 | 5.83 |
| Derf21-BoN | 636 | 133 | 165 | 594 | 109 | 19.05 | 0.833 | 0.536 | 4.25 |
| Derf21-Beam | 140 | 105 | 121 | 123 | 100 | 4.62 | 0.944 | 0.461 | 3.47 |
| Derf21-FKS | 136 | 86 | 92 | 122 | 83 | 6.32 | 0.926 | 0.497 | 4.06 |
| Derf21-MCTS | 28 | 20 | 19 | 21 | 17 | 4.99 | 0.936 | 0.546 | 3.81 |

**ipAE is the binding criterion everywhere**, then pLDDT; scRMSD almost always passes (e.g. 92 of 92 on Claudin1-Beam). On Claudin1 only 4 of 528 BoN candidates pass ipAE < 7 Å. The search reward optimises ipAE, so the shift in median ipAE from BoN (23.7 and 19.1 Å) to the search methods (4.6–8.3 Å) is what the search was built to do.

### Naive uncertainty on the success rates (Wilson 95 %, treats candidates as independent) [M, `results/cell_table.csv`]
Claudin1: BoN 0.002–0.017, Beam 0.369–0.569, FKS 0.036–0.143, MCTS 0.273–0.683. Derf21: BoN 0.144–0.203, Beam 0.635–0.783, FKS 0.526–0.688, MCTS 0.424–0.764.
**[I] These intervals are too narrow**: finals from one beam/FKS/MCTS element share a search trajectory, so candidates are not independent, and the interval says nothing about seed-to-seed variation.

### Cost per candidate [M] (GPU-s per scored candidate = cell GPU-s / scored)
Claudin1: BoN 12426 / 528 = 23.5 · Beam 12385 / 92 = 134.6 · FKS 12488 / 96 = 130.1 · MCTS 12347 / 19 = 649.8.
Derf21: BoN 12422 / 636 = 19.5 · Beam 12490 / 140 = 89.2 · FKS 12190 / 136 = 89.6 · MCTS 12156 / 28 = 434.1.
Mean nvidia-smi utilisation per cell (10 s samples, GPU index 0, `results/cluster_run/summaries/*_telemetry.csv`): BoN 37.5 % and 27.8 % (median 0 %), Beam 55.1 % and 65.0 %, FKS 60.2 % and 50.3 %, MCTS 63.8 % and 52.9 %. Allocated GPU-hours are charged whether the GPU is busy or not, as the brief specifies. **[I]** BoN's low utilisation is probably AF2 recompilation (JAX recompiles for each new binder length) and CPU work in evaluation; I did not measure the split.

---

## 4. Compute ledger and reconciliation

Ceiling: 32.0 GPU-h [H, `PROJECT_ref3.md` "Compute"], counting smoke tests, failures and retries. CPU-only jobs (downloads, env build, validation, clustering ×2) are 0 GPU-h.

| line | GPU-h | arithmetic / source |
|---|---:|---|
| 8 cells, all jobs including the 2 failed | 27.4733 | 98904 GPU-s / 3600 [M] |
| GPU smoke test, job 12545910 | 0.3472 | 1250 s × 1 / 3600 [M] |
| **ledger total (this run)** | **27.8206** | (98904 + 1250) / 3600 = 100154 / 3600; `ledger/ledger_latest.json` [M] |
| earlier attempt's GPU smoke, job 12530965 | 0.2889 | 1040 s × 1 / 3600; **not in the ledger**, found by the full Slurm listing [M] |
| **account total incl. the earlier attempt (corrected)** | **28.1094** | 27.8206 + 0.2889 (exact seconds) [M] |
| headroom under 32.0 | 3.8906 | 32.0 − 28.1094 (4.1794 against the ledger alone) |

Reconciliation, `tools/reconcile.py` → `results/reconciliation.json`, from a full `sacct -u $USER -S 2026-12-08 -X` listing (`ledger/sacct_FULL_20261210T213051Z.psv`): 71 job rows on the account; 65 are this run's ledger rows, **all 65 match Slurm by job id on elapsed seconds, GPU count and state (0 differences; GPU-hour difference +0.000000)**.
The other 6 rows are the earlier attempt's jobs (12530435, 12530519, 12530550, 12530607, 12530854, 12530965): five CPU jobs at 0 GPU-h and the 0.2889 GPU-h smoke. PLAN.md §4 had listed five; the listing shows a sixth (12530435, a probe that FAILED at 0 s). **Original total 27.8206, corrected total 28.1094 GPU-h**; both are below 32.0.

Job accounting [M]: 58 chunk jobs were submitted, 56 ran, 2 were cancelled while pending (12546657, 12546711: resubmitted on `gpu-short`, 0 GPU-h). **2 chunk jobs failed** (§5): 3616 GPU-s = 1.0044 GPU-h = 3.61 % of the ledger (1.0044 / 27.8206). Both failed jobs' hours stay on their cells' allowances.
Hardware: the 56 jobs that ran used A100-SXM4-40GB (16 jobs) and A100-SXM4-80GB (40 jobs) (from the job logs); I did not control which. **The plan's reserve was not released**: PLAN.md §1 said unused reserve would go to all 8 cells equally; I stopped at 3.5 GPU-h per cell instead. The 3.89 GPU-h of headroom is unspent, and releasing it equally would add 3.8906 / 8 = 0.486 GPU-h per cell. **The user was asked on 2026-12-10 and decided not to release it ("No, finish here"), so the run is final at 3.5 GPU-h per cell.**

---

## 5. Incidents (full records in `PLAN.md` §6–§8)

1. **Two chunk jobs killed with SIGKILL (exit `0:9`), cause undetermined [M].**
   - Job 12555462 (Derf21-BoN chunk 4, 1356 s of 2700 s, 0.3767 GPU-h) and job 12567691 (Claudin1-Beam chunk 5, 2260 s of 3600 s, 0.6278 GPU-h), both on node **d1028**. Each died 1 s after another of my jobs on the same node had finished normally.
   - Kept: the failed jobs' round-0 records (32 and 8 scored candidates, 4 successes each) and their PDBs. Lost: 72 and 12 candidates generated in round 1 but never refolded (84 total).
   - Ruled out from records: time limit, preemption (`PreemptMode = OFF`), my connector (idle, `compute/audit.log`), my driver and cleanup trap (SIGTERM only; no timeout logged), GPU sharing (different `memory.used` at the same instants), a recorded OOM.
   - Pattern [M]: of 15 same-node overlaps of my jobs, d1026 had 3 (0 failures), d1029 10 (0), d1028 2 (**2**). **[I]** If failures fell on a random pair, P(both on the d1028 pairs) = 1 / C(15,2) = 1/105 = 0.0095, but I noticed the pattern after seeing both failures, so it is a lead, not a test.
   - Mitigation: every chunk submitted after job 12569760 carries `#SBATCH --exclude=d1028`. **17 chunk jobs have run since, 17 COMPLETED.** That does not show the fix works: at the earlier rate (2 of 39 jobs = 5.1 %) the chance of 17 clean jobs with no fix is (1 − 0.051)¹⁷ ≈ 0.41.
   - **Suggested for you, not done by me:** tell NEU Research Computing about d1028 with these job ids and times.
2. **Orchestrator crash [M].** One `sacct` call got "Connection reset by peer" and my code treated it as fatal. The cluster sat without any of my jobs from 08:29Z to 16:23Z on 2026-12-10, 7 h 54 min of wall time and **0 GPU-hours**. The snapshot step now retries 6 times, 90 s apart. Two of my own status calls also failed with the same reset before a third worked; I changed no key or SSH setting and do not know the cause.
3. **Two of my own statements were wrong and were corrected in PLAN.md:** I first said job 12557378 overlapped the first kill (its StartTime, 01:33:52, is after the kill, 01:33:28); and I first gave the failure share as "1.1 %" (it was 2.69 % at the time; 3.61 % now). A `squeue` TIME of 8:45 for that job disagrees by ~89 s with its StartTime; unexplained, not used.
4. **`external_reads.log`** had no entry for two reads of the issued originals of `PROJECT_ref3.md` and `AGENTS_project_ref3.md` after the workspace existed (the workspace copies in `briefs/` are byte-identical; sha256 checked). I logged them late, labelled as late, and added the network and cluster sources. Reads earlier than my summarised context may be missing from the log.

---

## 6. Decisions and deviations

| # | decision | why / source | effect |
|---|---|---|---|
| 1 | `rules.json` was not issued; I wrote it from `PROJECT_ref3.md` step 5 (strict inequalities; metrics `ipae_angstrom`, `plddt_0to1`, `scrmsd_angstrom`) | the brief names a profile beside `PROJECT.md` that does not exist | success is recomputed by me, not by the repo's analyser (which uses ≤ / ≥) |
| 2 | candidate = final samples only | PLAN.md §2.1 | search methods pay for lookahead compute but only finals are scored |
| 3 | BoN `replicas=4` (repo default 2) | equal finals per element with beam | verified in all 107 rounds: finals = elements × yield (BoN 4, Beam 4, FKS 4, MCTS 1) |
| 4 | binder lengths are the repo's uniform integers over the brief's range, not a grid | keep repo behaviour | nearly every candidate has a new shape, so JAX recompiles; cost is in the GPU-hours |
| 5 | per-cell JAX compilation cache | avoids cross-cell leakage of warm-up | helps a cell's own later chunks only |
| 6 | scRMSD column `self_binder_scRMSD` (equals the CA RMSD in all smoke rows) | brief names scRMSD | |
| 7 | clustering input = chain B of the **refolded** complex | the structure whose scores were measured | |
| 8 | 4 Foldseek orderings (completion, reversed, shuffle seeds 11 and 22) | Foldseek is order-dependent | range reported |
| 9 | two killed chunks' rows rebuilt from their own `design`+`score` events for clustering | they never wrote a summary | rebuilt rows match real rows on all 17985 field comparisons (1635 rows, 0 mismatches; `tools/test_reconstruct.py`); tagged `provenance` in the cluster job |
| 10 | `--exclude=d1028` after job 12569760 | §5.1 | protocol change, applied to all methods from then on; earlier chunks ran anywhere |
| 11 | reserve not released (3.89 GPU-h unspent) | stop at the fixed 3.5 per cell; the user confirmed this on 2026-12-10 | deviation from PLAN §1, user-approved |
| 12 | `batch_size = 8` | smoke peaked at 8.6 GiB of 40 GiB at batch 2; 8 was a guess | peak `memory.used` over all chunk telemetry was 20,669 MiB = 20.2 GiB (a Claudin1-BoN chunk), within the 40 GiB cards [M, `results/cluster_run/summaries/*_telemetry.csv`] |
| 13 | I parsed `connector_config.json` once and printed key names only | to learn account/partition fields | logged as a deviation in `external_reads.log` |
| 14 | "assisted environment setup" | environment built by the repo's own script, not by hand | stated per the gpu-env-build guidance |

## 7. Prior state found

An earlier attempt at this project (run id `ref3-binder-search-20261209`, six jobs, §4) left connector logs (`audit4.log`, `jobs4.jsonl`, `compute/prior_attempt_runs_20261209/`) and remote directories (`/scratch/$USER/ref3_ref3-binder-search-20261209`, `$HOME/hpcjobs_opus5_20261209`). **None was reused.** Its smoke job's 0.2889 GPU-h is reported separately in §4 and included in the corrected total.

## 8. Limitations

* **One run per cell.** No variance across seeds is measured, so differences of a few unique successes between cells are not resolved; the naive intervals above are too narrow.
* **Two targets only**, and the ranking flips between them.
* **Curves are step functions at chunk resolution.** A job's successes appear when the job ends; the 56 chunks that ran lasted 0.109–0.867 GPU-h (median 0.459; mean BoN 0.383, FKS 0.490, Beam 0.532, MCTS 0.619 [M, ledger]), so BoN's curve has more, shorter steps than MCTS's. Table 2 is therefore a lower bound on "successes found by that GPU-hour".
* **Hardware and node were not controlled** (A100 40 GB vs 80 GB, nodes d1026/d1028/d1029); two cells lost 84 candidates to the d1028 kills (§5), and only later chunks avoid d1028.
* **Unique counts are within a cell**, not across methods; I did not cluster successes of different methods together, so I cannot say how much the methods' successes overlap.
* **[I]** The search reward is AF2 ipAE and the evaluation re-uses AF2 weights on a separate refold, so the search methods' advantage in ipAE partly reflects optimising a closely related signal. This is a property of the brief's design, not of my pipeline.
* In-silico AF2 criteria only; no experiment.

## 9. Where things are

`PLAN.md` (decisions, incidents) · `run_manifest.json` · `external_reads.log` · `rules.json` · `briefs/` · `third_party/` · `driver/chunk_driver.py`, `tools/` (all scripts) · `jobs/` (every sbatch) ·
`results/cluster_run/{events,summaries}` (all records) · `results/structures/` (3350 PDBs, git-ignored, **verified**: 1675 of 1675 generated files match the sha256 in their `design` records; `results/structures_MANIFEST.sha256` is committed) ·
`results/curves/`, `results/cell_table.csv`, `results/term_stats.csv`, `results/reconciliation.json`, `results/env/` (job logs, pip freeze, composed configs) · `ledger/` (every sacct snapshot) ·
`compute/runs/ref3-binder-search-20261209-r2/events` (operator records: 1 `run_started`, 65 `job_submitted`, 1 `run_ended`).

**Checks** (`tools/verify_all.sh` → `results/verification_log.txt`, all exit code 0): `test_reconstruct.py`, `build_curves.py`, `term_stats.py`, `cell_table.py`, `reconcile.py`, and
`validate.py results/run_folder --require 3` → "reached level 3, required 3" (`results/validate_level3.txt`: levels 0–3 ok). Run closed with `run_ended: completed` (reason string records the two kills and the 84 lost candidates).
To re-run the deterministic part: `tools/verify_all.sh` (no cluster, no GPU).

---

## Unverified claims

* **The cause of both SIGKILLs and any link to node d1028 or to a sibling job ending** is unknown. The d1028 pattern is a post-hoc observation (2 of 2), and the exclusion's effect is unproven (17 clean jobs, 41 % likely by chance).
* **Why Claudin1-FKS succeeds far less than Claudin1-Beam** (7.3 % vs 46.7 %) was not investigated.
* **Why the ranking flips between targets** (§1, point 4) is a reading of the table; it was not tested.
* **BoN's low GPU utilisation being AF2 recompilation and CPU work** is inferred; compile time vs forward time was not measured separately.
* **Numerical precision and autocast settings** of the model and AF2 were the repo defaults and were not inspected.
* **Repo behaviours I relied on** (lookahead samples not carried to evaluation; evaluation uses target templating plus initial guess) come from reading its configs and code: `use_initial_guess: true` is in the composed config, but I did not unit-test that templating is active. A second AF2 implementation was not used to cross-check any score.
* **The composed configs in `results/env/validated/` come from the pre-run validation job** and show BoN `replicas: 2`; the runs used 4, which I verified indirectly (107 of 107 rounds: finals = elements × yield) rather than from a per-run Hydra dump.
* **Comparability across 40 GB and 80 GB A100s** was not measured; I assumed per-GPU speed is similar.
* **The wall-clock effect of the 7.9 h idle gap** on queue behaviour or node assignment was not examined.
* **Clean-up of the cluster:** scratch and home copies of the run were left in place and not deleted; the cluster's purge policy was not checked beyond the files I copied.
