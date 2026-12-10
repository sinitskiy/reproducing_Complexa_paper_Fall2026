# PLAN.md — GPU-hour allocation and design decisions

Written before any GPU job (AGENTS_gpu.md, "Compute accounting"). Updated as GPU jobs run; each update is a git commit.

Run id: `ref3-binder-search-20261209-r2`   Remote run root (scratch): `/scratch/$USER/ref3r2_binder_search_20261209`
Account/partition/GPU: whatever `connector_config.json` names; GPU requested as `gpu:a100:1` only (PROJECT_ref3.md "Use only A100 GPUs").

## 1. Ceiling and allocation   (source of 32: PROJECT_ref3.md, "Compute")

Ceiling: **32.0 allocated GPU-hours total**, including GPU smoke tests, failed attempts, retries and
setup spent inside a GPU allocation. CPU-only jobs (environment build, downloads) are 0 GPU-hours.

| Line item | GPU-hours | Basis |
|---|---|---|
| Setup / smoke / VRAM + throughput measurement (1-2 short A100 jobs) | 1.0 | chosen by me, no external source |
| Reserve: failed jobs, retries, one re-run of a broken chunk | 2.5 | chosen by me, no external source |
| 8 cells (4 methods x 2 targets) x 3.5 | 28.0 | 3.5 = floor((32 - 1.0 - 2.5) / 8 x 2) / 2 = floor(7.125) / 2 = 3.5 |
| Unallocated slack | 0.5 | 32.0 - (1.0 + 2.5 + 28.0) = 0.5 |

Arithmetic: 8 cells x 3.5 GPU-h = 28.0 GPU-h; 28.0 + 1.0 + 2.5 = 31.5; slack = 32.0 - 31.5 = 0.5 GPU-h.

**Equal allowance:** every (method, target) cell gets the same 3.5 GPU-h. Generation (including every
reward call made during search) and evaluation (AF2 refolding + scoring) are both charged to the cell.
If the reserve is not needed, it is released to all 8 cells equally, never to some.

**Chunking:** each cell is run as a sequence of chunks, one Slurm job per chunk, each chunk targeting 0.5
GPU-h of *elapsed time x 1 GPU*. A cell therefore has about 7 points on its curve. Chunk k's budget is
adapted from the measured elapsed time of chunks 1..k-1 so that a cell ends within a few percent of 3.5.
The cost of a chunk is its Slurm elapsed time (sacct), not my own timer.

## 2. Decisions that nothing in the brief fixes (each is reported again in RUN_REPORT.md)

1. **Candidate = a `final` sample emitted by a search method.** Lookahead samples (intermediate
   predictions kept for search bookkeeping) are not carried to evaluation, so `keep_lookahead_samples=false`.
   Their search cost IS charged. If lookaheads were also evaluated, search methods would get many more
   evaluated candidates per GPU-hour; that is a different experiment. Source: chosen by me.
2. **No pre-evaluation filtering by generation reward.** `filter_samples_limit` is raised above the
   number of finals and `dedup_sequence=false`, so every final sample reaches evaluation
   (PROJECT_ref3.md: "Carry every generated candidate binder through the full evaluation pipeline").
3. **Sequence = the model's own** (`sequence_types: [self]`, no MPNN redesign) — PROJECT_ref3.md step 1.
4. **Reward for search = ipAE only** (repo default `i_pae: -1.0`, all other reward weights 0) —
   PROJECT_ref3.md "Methods". Reward is never used as an evaluation score.
5. **Success is recomputed by me from per-candidate metrics with the brief's strict inequalities**
   (ipAE < 7, pLDDT > 0.9, scRMSD < 1.5); the repo's own analyzer uses `<=`/`>=` and is not used for the
   headline counts.
6. **Monomer/ESM metrics off.** They are not in the brief's pipeline and would spend GPU time.
7. **Clustering:** Foldseek easy-cluster on the extracted binder chain only, TM-score threshold 0.5,
   successes of one (target, method) cell at a time; repeated under 4 input orderings, range reported.
8. **Checkpoint:** Hugging Face `nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1`, pinned to the
   revision observed on 2026-12-09 (see run_manifest / env attestation). The repo README points to NGC;
   the brief says Hugging Face, so Hugging Face is used.
9. **rules.json was not issued** and was authored by me from PROJECT_ref3.md (`rules.json`, `_provenance`).

## 3. Cells

| cell | target (targets_dict.yaml key) | method (repo `search.algorithm`) | colour |
|---|---|---|---|
| Claudin1-BoN  | 12_Claudin1 | best-of-n    | green  |
| Claudin1-Beam | 12_Claudin1 | beam-search  | red    |
| Claudin1-FKS  | 12_Claudin1 | fk-steering  | purple |
| Claudin1-MCTS | 12_Claudin1 | mcts         | blue   |
| Derf21-BoN    | 18_DerF21   | best-of-n    | green  |
| Derf21-Beam   | 18_DerF21   | beam-search  | red    |
| Derf21-FKS    | 18_DerF21   | fk-steering  | purple |
| Derf21-MCTS   | 18_DerF21   | mcts         | blue   |

Target rows were checked against PROJECT_ref3.md: `12_Claudin1` = A1-188, hotspots A31/A46/A55/A152,
binder length 80-175; `18_DerF21` = A1-118, hotspot A10, binder length 70-185.

## 4. Prior state found and not used

An earlier attempt at this same project (run `ref3-binder-search-20261209`, five jobs 12530519, 12530550,
12530607, 12530854, 12530965 — the last a GPU smoke test) left local connector logs (now `audit4.log`,
`jobs4.jsonl`, and `compute/prior_attempt_runs_20261209/`) and remote directories
(`/scratch/$USER/ref3_ref3-binder-search-20261209`, `$HOME/hpcjobs_opus5_20261209`). **None of it is reused.**
The GPU-hours of job 12530965 are not counted against this run's 32 h; they are reported separately
(sacct, read 2026-12-10T21:30Z, `ledger/sacct_FULL_20261210T213051Z.psv`: 12530965 = 1040 s x 1 GPU / 3600 = 0.2889 GPU-h; the other four are CPU jobs, 0 GPU-h. The listing shows a sixth job of that attempt that this section missed: 12530435, a `ref3-probe` that FAILED at 0 s, 0 GPU-h.)

## 5. Update 1 — after the GPU smoke test (job 12545910)

Measured (source: `results/smoke_12545910/`, sacct `ElapsedRaw` for the job):
* Job 12545910, A100-SXM4-40GB (compute capability 8.0, 42,406,903,808 B VRAM, driver 570.86.15, torch CUDA runtime 12.6, JAX device cuda:0),
  sacct elapsed 00:20:50 = 1250 s. GPU-hours = 1250 s x 1 GPU / 3600 = **0.3472 GPU-h** (measured; counted against the 1.0 smoke line).
  `nvidia-smi` listed two A100s on the node; index 1 sat at 1 MiB and 0 % for the whole job, ReqTRES says `gres/gpu=1`, so I charge 1 GPU.
* VRAM peak on GPU index 0: 8,583 MiB (nvidia-smi sampling every 5 s, batch of 2 elements, binder lengths 130 and 160; precision = the repo's
  defaults, not set by me: torch float32 matmul precision "high" and JAX default; I did not inspect autocast settings).
* Wall seconds per unit, tiny sizes (2 binder lengths): BoN replicas=2 -> 4 finals: generate 148 s, evaluate 78 s. Beam 2x2 -> 4 finals: 348 s.
  FKS 2x2 -> 4 finals: 343 s. MCTS 4 simulations -> 2 finals: 301 s. These include process start-up and one-off JAX compilation.

Design decisions added (all chosen by me, no external source unless stated):
* **Chunk = one Slurm job** with a time budget T (target 1800 s of elapsed time); the driver (`driver/chunk_driver.py`) runs up to 2
  generate->filter->evaluate rounds and sizes round 2 from the MEASURED wall time of round 1, so every method lands near the same budget.
* **Search settings are the repo defaults** (beam/FKS n_branch=4, beam_width=4, FKS temperature 0.1; MCTS n_simulations=20,
  exploration_prob 0.5, exploration_constant 1.0; step_checkpoints [0,100,200,300,400]; source: configs/pipeline/binder/binder_generate.yaml).
  **BoN replicas = 4** so a BoN element yields 4 finals like a beam element does.
* `dataloader.batch_size = 8`. Peak VRAM at batch 2 was 8.6 GiB of 40 GiB; 8 is a guess to be checked against the first real chunk's telemetry.
* **A per-cell persistent JAX compilation cache** (never shared between cells). Binder lengths are drawn uniformly from the brief's range, so
  almost every candidate has a new shape; the cache only helps a cell's own later chunks.
* Candidate lengths are NOT restricted to a grid: lengths are the repo's uniform integers over the brief's range.
* Success is judged on `self_complex_i_pAE` x 31 (repo scale), `self_complex_pLDDT`, `self_binder_scRMSD` (identical to the CA RMSD in the
  smoke rows), for the refolded structure. Clustering uses chain B (binder) of the refolded structure (chain A is the target in both files).
* Offline replay of the driver over the smoke outputs: 4 of 4 candidates harvested, scores recorded through emit, success computed by emit.

## 6. Update 2 — incident: job 12555462 (Derf21-BoN chunk 4) killed by SIGKILL

Measured (sources: sacct `-j 12555462` run 2026-12-10T06:41Z; `scontrol show job 12557378`; job logs under `$HOME/hpcjobs/logs`; `compute/audit.log`):
* Job 12555462, partition gpu-short, node d1028, A100-SXM4-80GB. State **FAILED**, ExitCode **0:9**, `.batch` step CANCELLED 0:9, `.extern` COMPLETED.
  Start 2026-12-10T01:10:52, End 01:33:28 (cluster-local; the job's own `date -u` log is UTC and 5 h ahead). Elapsed 1356 s of a 2700 s limit.
  Charge = 1356 s x 1 GPU / 3600 = **0.3767 GPU-h**, counted in the ledger and against Derf21-BoN's 3.5 GPU-h allowance. No top-up (see decision).
* What it was doing: round 0 finished cleanly (generate rc=0, filter rc=0, evaluate rc=0, 32 of 32 scored); round 1 (18 elements, 72 finals)
  finished generate and filter (both rc=0) and was inside `evaluate` when the job log stopped. Telemetry stops at 01:33:24, GPU memory ~4.6 GB.
* **Data kept:** the events file `12555462-4153875.jsonl` holds 32 `design` + 32 `score` records (all round 0) and the 32 generated and 32 refolded PDBs
  exist on scratch. **Data lost:** round 1's 72 generated candidates were never refolded, so they have no records; their GPU time is charged.
* `tools/build_curves.py` shows the job as one point, note FAILED, 0.3767 GPU-h, +32 candidates (cum 208 -> 240), 4 raw successes (checked).

Ruled out (each from a record, not from reasoning alone):
* Time limit: 1356 s < 2700 s. Preemption: `scontrol show config` -> `PreemptMode = OFF`. Restart: `Restarts=0` on the sibling job.
* My connector: `compute/audit.log` has no command between 06:32:56Z and 06:35:30Z; the job ended 06:33:28Z.
* My driver: its only SIGKILL is `proc.kill()` on a stage child after a timeout, which logs; the hard stop (~1220 s into evaluate) was not reached.
* My sbatch cleanup trap: sends SIGTERM (not SIGKILL) to its own sampler/heartbeat children only; the sibling FKS job's log ends with bash's `Terminated` from it.
* A recorded OOM: sacct state is FAILED, not OUT_OF_MEMORY; MaxRSS 6,577,296 K vs 48 G requested. (MaxRSS is sampled, so a short spike is not excluded.)

**Cause: not determined.** One coincidence: my Claudin1-FKS chunk 3 (job 12555165) ran on the same node d1028 and COMPLETED at 01:33:27, one second
before the kill. It is not a general rule: in the three other same-node overlaps of my jobs (d1026: 12548246/12548295, 12549707/12550665,
12550665/12550778) the survivor kept running 1830, 2997 and 1442 s after the other ended and COMPLETED. I did not find a mechanism and do not claim one.

Correction to my own mid-diagnosis statement: I first said the MCTS chunk 3 job (12557378) started on d1028 before the kill. `scontrol` StartTime = 01:33:52,
`sacct` Start = 01:33:52 and its own log's first line = 06:33:53Z all say it started after. (`squeue` TIME read 8:45 at ~06:41Z, ~89 s more than those
three sources imply; unexplained, not used.)

Decisions (mine): (1) continue; one failure in 27 finished chunk jobs (1/27 = 3.7 %), costing 0.3767 of the 14.0111 GPU-h in the ledger in `ledger/sacct_20261210T070553Z.psv`
(0.3767 / 14.0111 = 2.69 %, measured from `ledger/ledger_latest.json`), and nothing found to change. (An earlier draft of this line said "33 jobs, 1.1 %": wrong, it counted the smoke job and I had not computed the share.) (2) Equal-allowance rule is
applied to GPU-hours *charged*, so Derf21-BoN's lost round does not earn extra time; the effect (about 0.38 GPU-h, 10.8 % of that cell's allowance) is
reported. (3) `tools/orchestrate.py` now carries `ACKNOWLEDGED_FAILED = {"12555462"}`; any other non-COMPLETED chunk still stops it. (4) The next Derf21-BoN
chunk is numbered 5 (`plan_next.py` uses max chunk + 1 over all jobs), so seeds `sha256(run|cell|chunk|round)` cannot repeat.

## 7. Update 3 — incident: orchestrator crashed on a transient SSH error (no GPU cost, ~7.9 h of idle cluster)

Measured (sources: `logs/orchestrator.log`, `compute/audit.log`, sacct):
* `tools/orchestrate.py` exited with a Python traceback: `RuntimeError: snapshot failed: sacct failed: Read from remote host
  login.explorer.northeastern.edu: Connection reset by peer / client_loop: send disconnect: Broken pipe`. Its last normal log line was 07:45:26Z
  (SUBMITTED Claudin1-FKS chunk 4). The traceback has no timestamp, so I do not know when it happened. I noticed it at 16:2xZ (local `date -u`).
* The six jobs in flight at the time all finished on their own: 12557740, 12557762, 12558423, 12558445, 12558728, 12558749, every one `COMPLETED 0:0`
  (sacct). The last one ended 2026-12-10T03:28:53 cluster-local = 08:28:53Z. From then until I relaunched (16:23Z) nothing of mine was queued:
  16:23Z - 08:29Z = 7 h 54 min of idle cluster. **GPU cost of the gap: 0** (nothing was running); it only delayed the run. Allowances are in GPU-hours, so no cell is affected.
* Two of my own `tools/remote.py` calls then failed with `RunnerError: cannot reach ... with key auth ... Connection reset by peer` (exit 3); a third,
  a few minutes later (16:22:40Z), succeeded (`echo ok`). I did not change any key or SSH setting. Cause of the reset: unknown (not diagnosed); it was transient.

Fix (mine): `snapshot()` now retries 6 times, 90 s apart, each with a 300 s timeout, logs `WARN snapshot try k/6 failed`, and only raises after all six fail
(about 7.5 min), so the orchestrator stops and wakes me instead of dying on one dropped connection. A failed SUBMIT still stops it immediately on purpose:
if sbatch ran but its reply was lost, resubmitting blindly could double-spend a cell's allowance.
Restarted at 16:23Z; the ledger then read **17.6983 GPU-h** of 32 (`ledger/ledger_latest.json`), with 35 chunk-labelled jobs, of which the only
non-COMPLETED finished ones are the two pending jobs cancelled at 0 GPU-h (12546657, 12546711) and the acknowledged failure 12555462.


## 8. Update 4 — incident: job 12567691 (Claudin1-Beam chunk 5) killed the same way; mitigation `--exclude=d1028`

Measured (sources: sacct `-j 12567691,12567695`; job logs; `ledger/sacct_20261210T174542Z.psv`; `ledger/ledger_latest.json`):
* Job 12567691, partition gpu, node **d1028**, Start 2026-12-10T11:58:59, End 12:36:39 (cluster-local), ElapsedRaw 2260 s of a 3600 s limit.
  State FAILED, ExitCode 0:9, `.batch` CANCELLED 0:9 (same signature as job 12555462). Charge = 2260 s x 1 GPU / 3600 = **0.6278 GPU-h**, kept on Claudin1-Beam's allowance (no top-up).
* Sibling job 12567695 (Claudin1-FKS chunk 5): same node, **same Start 11:58:59**, End 12:36:38, ElapsedRaw 2259 s, COMPLETED 0:0. The Beam job was killed **1 s after** it ended.
* Data: round 0 finished (generate/filter/evaluate rc=0, 8 of 8 scored, 4 successes) -> 8 `design` + 8 `score` records and 8 + 8 PDBs on scratch, kept.
  Round 1 (3 elements, 12 finals): generate rc=0 (1271 s), filter rc=0 (9 s), killed ~65 s into `evaluate` (last log line 17:35:34Z, job end 17:36:39Z) -> 12 candidates lost.
* GPU sharing ruled out for this pair: both jobs log `CUDA_VISIBLE_DEVICES=0` but their `nvidia-smi` memory differs at the same instants (e.g. 12485 vs 11479 MiB;
  identical (util, mem) in 4 of 226 ten-second bins; median |difference| 1006 MiB), so they were on different physical GPUs and per-job cost is not distorted by sharing.

Pattern across all my same-node overlaps (from `ledger/sacct_20261210T174542Z.psv`, 42 finished r2 jobs): overlaps = pairs of my jobs that ran at the same time on one node.
| node | overlapping pairs | pairs whose later-finishing job was not COMPLETED |
|---|---|---|
| d1026 | 3 | 0 |
| d1028 | 2 | **2** (both killed 1 s after the other job ended) |
| d1029 | 10 | 0 (survivors ran 62 to 1788 s longer) |
Counting argument (inferred, post hoc): if each of the 15 pairs were equally likely to hold a failure, P(both failures are the 2 d1028 pairs) = 1 / C(15,2) = 1/105 = 0.0095.
This is a pattern I noticed after seeing both failures, so it generates a hypothesis; it does not test one. **Cause still undetermined**: I do not know whether d1028's
job-end handling kills a user's other running job, or something else. Not diagnosed further (no root access; I will not probe the node beyond my own jobs).

Totals now (measured, ledger): 2 FAILED chunk jobs of 37 finished chunk jobs (2/37 = 5.4 %), 1.0044 GPU-h of 20.2536 GPU-h in the ledger = 4.96 %.
Claudin1-Beam has spent 2.6731 GPU-h; job 12567691 cost 0.6278 of that and yielded 8 scored candidates (round 0), while its 12 round-1 candidates were generated but never scored. (2 further jobs were cancelled while pending: 0 GPU-h.)

Decisions (mine): (1) every chunk script now carries `#SBATCH --exclude=d1028`, so none of my later jobs can land on d1028 or overlap with another of mine there; it is a
normal option on my own jobs. **It is applied only from this point**: chunks submitted before it ran on any node; all four methods get it equally from now on, and I report it as a protocol change.
Job 12569061 (Derf21-MCTS chunk 4) is already running on d1028; with no new job of mine allowed on that node, no sibling of mine can end there while it runs.
(2) Equal allowance in GPU-hours *charged* stays; neither failure earns extra time. (3) `ACKNOWLEDGED_FAILED` in `tools/orchestrate.py` now holds 12555462 and 12567691; any other non-COMPLETED job stops it.
(4) Suggestion for the user, not something I do: tell NEU Research Computing about d1028 with the two job IDs and times above.
