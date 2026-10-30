# Budget and design plan (v0, written before the first GPU job)

Written 2026-10-20 ~00:55 UTC. Every number is tagged per R7. This file is revised in writing after
calibration (v1) and after the first target (v2); earlier versions are kept below, not overwritten.

## Ceiling and reserve

| item | value | tag / source |
|---|---|---|
| ceiling | 30 GPU-h | inherited, PROJECT.md §Compute |
| reserve (env build, calibration smoke, failed attempts) | 5 GPU-h | inherited, PROJECT.md §Compute indicative allocation |
| experiment | 25 GPU-h | inferred: 30 - 5 = 25 GPU-h |
| GPU-h spent so far | 0 | measured: env build, weights and probes all ran CPU-only (sacct ReqTRES has no gres/gpu; files in state/) |

## Matched allowance per method-target pair (indicative, from PROJECT.md)

Methods = 5, so per-method allowance = 25 GPU-h / 5 = 5.0 GPU-h (inferred). Target weights are the operator's
(TrkA 1.0, IFNAR2 1.5, VEGFA 2.5; sum 5.0), inherited. Each method gets the **same GPU-h allowance on a given
target**, not the same candidate count:

| target | allowance per method | x 5 methods | source |
|---|---|---|---|
| TrkA | 1.0 GPU-h | 5.0 GPU-h | inherited weight; 5 x 1.0 = 5.0 |
| IFNAR2 | 1.5 GPU-h | 7.5 GPU-h | inherited weight; 5 x 1.5 = 7.5 |
| VEGFA | 2.5 GPU-h | 12.5 GPU-h | inherited weight; 5 x 2.5 = 12.5 |
| total | 5.0 GPU-h per method | 25.0 GPU-h | inferred: 5.0 + 7.5 + 12.5 = 25.0 |

Expected cost basis (inherited, `runs/2026-10-06-opus5`, TrkA, H200 fp32): 0.0201 GPU-h per candidate for the
full pipeline with in-loop reward (2310 s / 32 / 3600 = 0.0201). These are inherited from PROJECT.md and are NOT
trusted for planning beyond the first calibration; they are replaced by measured values in v1.

## How compute is matched

- One **chunk** = one GPU job = one (method, target) pair, one explicit seed, one `run_name`.
  Chunks are repeated with different seeds until the pair's allowance is spent. Each chunk's cost is
  `sacct Elapsed x 1 GPU / 3600` (S7), read from saved sacct files (S11), never estimated.
- A chunk is only started if the pair's remaining allowance is at least the chunk's measured/expected cost;
  otherwise the pair stops short and says so (under-resourced, not quietly thin).
- Curve = unique successes vs cumulative GPU-h in **completion order**, per method and target.
- All GPU-h in a job are charged to that job, including model load, JAX compile and the evaluation stage.

## Pipeline per chunk (decided from reading the repo; recorded as setup choices)

1. `complexa generate` with the method's search settings.
2. `complexa evaluate` with `sequence_types=[self, mpnn]`, `num_redesign_seqs=8`, `inverse_folding_model=protein_mpnn`
   (repo defaults are `[self]`, 2 and `soluble_mpnn`; PROJECT.md requires 8 ProteinMPNN sequences plus native).
3. The repo `filter` stage is skipped: it requires reward CSVs and de-duplicates by sequence, which would change
   candidate counts silently and cannot run for reward-free categories.
4. Success is computed by **my own** analysis from per-sequence rows (strict `<` / `>` as specified, ipAE
   scale checked against the repo), not by the repo `analyze` stage (which uses `<=` / `>=` and a sequence-level
   rule I have not verified). Post-processing runs on CPU (zero GPU-h).
5. Reward during search = AF2 interface pAE (repo `AF2RewardModel`, weight `i_pae: -1.0`), as specified.
   Category 1 (independent) and category 5 (refinement) have no use for a reward signal: `reward_model=null`.

## Provisional method settings (final values and reasons go in v1 after calibration)

| category | repo mechanism | provisional setting | source |
|---|---|---|---|
| 1 independent | `single-pass` | N candidates, no reward | chosen by me |
| 2 beam | `beam-search` | width W=2, branches B=2, checkpoints [0,100,200,300,400] | W, B chosen by me (cost control); checkpoints = repo default |
| 3 steered resampling | `fk-steering` | W=2, B=2, temperature 0.1 | W, B chosen by me; temperature = repo default |
| 4 tree | `mcts` | n_simulations TBD from measured reward-call count | chosen by me after calibration |
| 5 model-seeded refinement, repo-internal variant | `single-pass` + `refinement.algorithm=sequence_hallucination` | repo defaults (greedy only) | repo defaults |

Category 5 is reported everywhere as **"model-seeded refinement, repo-internal variant"**: it is not the
baseline-tool refinement the full protocol calls for, and its curve is not comparable to one made with a baseline refiner.

## Things this plan does not do

- No baseline tools (BindCraft, BoltzDesign1, AlphaDesign) are installed or run. Deferral is for budget, not failure.
- No targets other than TrkA, IFNAR2, VEGFA. If the budget cannot cover all three at a defensible candidate count,
  the **medium (IFNAR2)** tier is dropped and two tiers are reported.
- At least one VEGFA job runs before the rest of VEGFA's budget is committed.

## Seeds (S15)

Each chunk gets a distinct explicit seed, recorded in `state/chunks.jsonl`. The repo adds `job_id` to the seed; with
`gen_njobs=1` that offset is 0 (observed in `generate.py`: `cfg.seed = cfg.seed + job_id`).

---

# v1 (written after calibration, before any production GPU job) — 2026-10-20 ~03:20 UTC

## GPU-h spent so far (all measured: sacct ElapsedRaw x 1 GPU / 3600; files `state/sacct_*_final.txt`, `results/ledger.csv`)

| job | what | elapsed | GPU-h |
|---|---|---|---|
| 11246658 | smoke, failed at `complexa generate` (env.sh not sourced) | 15 s | 15 x 1 / 3600 = 0.0042 |
| 11247092 | smoke, cancelled by me after 584 s at 0% GPU (pyc compile over NFS) | 584 s | 584 x 1 / 3600 = 0.1622 |
| 11248273 | smoke, completed (2 independent candidates) | 805 s | 805 x 1 / 3600 = 0.2236 |
| 11248709 | calibration, 5 methods + reward probe, TrkA | 1108 s | 1108 x 1 / 3600 = 0.3078 |
| total | | 2512 s | 2512 / 3600 = 0.6978 GPU-h (inferred: sum of the four rows) |

Reserve used: 0.6978 of 5 GPU-h. 0.0042 + 0.1622 = 0.1664 GPU-h of it is failed or cancelled attempts. The CPU jobs (env build,
fixes, probes, weights, init, precompile) are all `ReqTRES` with no `gres/gpu`: 0 GPU-h each.

## What calibration measured (H200, fp32 with TF32 matmuls allowed; chunk `cal_all_trka`, TrkA)

- Peak GPU memory: generation 8,650 MiB (all five methods and the reward-on probe at N<=4); evaluation 5,306-6,187 MiB. Source: `results/cal_all_trka_stage_summary.txt`.
- **Cost is driven by distinct binder lengths, not by candidate count.** Fold completion times (file mtimes, cluster) show one AF2 fold at an
  already-compiled length takes 0.28-0.53 s, while the first fold of a new length follows a ~23-24 s gap; a second candidate at the same length
  starts after 6.5 s. Reward events in the beam log are 0.5 s apart in bursts of 4 at a shared length, but 17.3-17.6 s apart in the independent
  reward-on probe, where all 4 samples had different lengths. (R4: the 17.5 s spacing also contains generating the next sample, so I do not
  attribute all of it to recompilation. What I observed is the spacing, not its split.)
- The inherited sizing (27-31 s/candidate, 15.32 s/sample reward) was measured with N=8 independent samples of differing lengths; it is therefore
  length-diversity-dominated. I do not use it for planning any more.
- Each separate `complexa` process costs ~27-40 s beyond the repo timer (imports, config) on a warm node; a cold node cost ~350 s at the first
  generate (job 11248273) because the venv was read from NFS cold.

## Design change (reason: the measurement above)

- A chunk = ONE pinned binder length L with R independent samples of it. `nres.low = nres.high = L`, `nrepeat_per_sample = R`.
- The ordered length list per target is drawn once and shared by every method (`state/lengths.json`, seed 20261019): every method sees the
  same lengths in the same order, so length exposure is matched along with GPU-h.
  TrkA [67, 70, 79, 77, 117, 54, 59, 65, 88, 96, 63, 85]; IFNAR2 [75, 117, 98, 175, 166, 115, 124, 100, 157, 151, 70, 130];
  VEGFA [66, 67, 78, 103, 84, 110, 63, 134, 95, 106, 139, 51]. All lie in each target's table range (checked in code).
- One GPU job per (method, target) pair loops chunks until its allowance is spent, so the cold start is paid once per pair and is charged to the pair.
  A chunk is started only if (elapsed + the slowest chunk seen so far) fits in allowance x 3600 s - 15 s. The first chunk always runs.
- Per-method chunk size R (batch elements of the pinned length), chosen by me from the calibration timings, to give chunks of ~6-8 min:
  independent R=16; beam R=6; fk-steering R=6; mcts R=4; refinement R=6. Beam and fk-steering emit W=2 final candidates per element.
  Candidate counts therefore differ by method at equal GPU-h; that is the point of matching on GPU-h.
- Job walltime = allowance x 1.25 (hard cap if the guard fails).

## TrkA allowance (unchanged): 1.0 GPU-h per method, 5.0 GPU-h in total; the cold-start overhead is inside it.
After the five TrkA jobs finish I compare actual to planned per method (v2) before submitting IFNAR2 / VEGFA. One VEGFA chunk is run before the
rest of VEGFA's budget is committed.

---

# v2 (written after TrkA finished, before IFNAR2 / VEGFA) — 2026-10-20 ~05:10 UTC

## TrkA: actual against plan (all measured; spend = sacct ElapsedRaw x 1 GPU / 3600; files `results/ledger.csv`, `results/matched_budget.csv`)

| method (category) | allowance | actual spend | chunks | candidates evaluated | planned candidates (v0) |
|---|---|---|---|---|---|
| independent (1) | 1.0 GPU-h | 3385 s / 3600 = 0.9403 GPU-h | 13 | 208 | ~50 (1.0 / 0.0201 = 49.8, inherited rate) |
| beam W2 B2 (2) | 1.0 GPU-h | 3371 s / 3600 = 0.9364 GPU-h | 4 | 48 | fewer than 50 (not quantified in v0) |
| fk-steering W2 B2 (3) | 1.0 GPU-h | 2798 s / 3600 = 0.7772 GPU-h | 4 | 48 | fewer than 50 |
| mcts n_sim 4 (4) | 1.0 GPU-h | 3026 s / 3600 = 0.8406 GPU-h | 5 | 20 | fewer than 50 |
| refinement, repo-internal variant (5) | 1.0 GPU-h | 3359 s / 3600 = 0.9331 GPU-h | 13 | 78 | not in v0 |
| total | 5.0 GPU-h | 0.9403 + 0.9364 + 0.7772 + 0.8406 + 0.9331 = 4.4276 GPU-h | | 402 | |

Reading: independent sampling cost 3385 s / 208 = 16.3 s per candidate (0.0045 GPU-h), against the inherited 0.0201: the inherited rate was
dominated by one recompile per distinct binder length (see v1), which pinned lengths remove. Search methods cost (3371 s / 48 = 70 s per
candidate for beam; 2798 / 48 = 58 s fk; 3026 / 20 = 151 s mcts; 3359 / 78 = 43 s refinement).

Under-spend: 5.0 - 4.4276 = 0.5724 GPU-h of the TrkA allowance went unused. Cause (observed in the job logs): the guard compared the next chunk to
max(400 s, slowest chunk so far), the fixed 400 s start value was never lowered, and the search methods' chunks are 570-960 s, so the last
admissible chunk often did not fit. Method-level comparison therefore uses a **common GPU-h point** (curves, completion order), not job totals.

## Under-resourced flags (reported, not hidden)

mcts (20 candidates, 4 chunks of R=4, 1 candidate per element) and beam (48) received the same GPU-h as independent sampling (208) but a thin
candidate count at W=2, B=2, n_sim=4. They are "thin" in sample size, not in GPU-h. One seed, one pass per method.

## Budget position

| item | GPU-h | source |
|---|---|---|
| spent so far | 5.2211 | `tools/ledger.py` (sacct, 17 jobs), arithmetic: 0.7936 pre-production + 4.4276 TrkA = 5.2212 (rounding) |
| remaining to the 30 GPU-h ceiling | 30 - 5.2211 = 24.7789 | inferred |
| planned IFNAR2 (5 x 1.5) + VEGFA (5 x 2.5) | 7.5 + 12.5 = 20.0 | inherited weights, unchanged |
| projected total | 5.2211 + 20.0 = 25.2211 | inferred; leaves 4.7789 GPU-h headroom, NOT allocated (failure/rerun reserve) |

All three tiers fit, so the medium (IFNAR2) tier is NOT dropped. Allowance weights are unchanged (1.0 / 1.5 / 2.5).
Measured cost scale of VEGFA against TrkA from `cal_vegfa` (one chunk each, R=1-2): generation 71.5 s vs 58.8 s (beam, 1 element),
evaluation 51.1 s vs 43.2 s for 2 candidates: about 1.2x. The operator's VEGFA weight of 2.5 (vs TrkA 1.0) is a residue-count guess; the measured
step cost ratio is smaller, which means VEGFA candidates are cheaper than the weight implies. I keep 2.5 anyway because the hard target
needs the larger sample to have any chance of successes, and the headroom allows it. This is a judgement, labelled as such.

## Changes for the next waves

1. Guard: after the FIRST chunk the start estimate is replaced by the observed duration; afterwards the slowest chunk so far (code: make_pair_job.py).
2. Chunk size R per method for IFNAR2 / VEGFA (larger targets, ~1.2-2x cost per element): independent R=16, beam R=4, fk R=4, mcts R=3, refinement R=6,
   so a chunk is ~400-700 s and the allowance contains 6-20 of them (finer granularity, less unused budget). All source: chosen by me from the TrkA chunk durations above.
3. Walltime cap = allowance x 1.25 per job. Seeds: distinct per (method, target): TrkA bases 10000/20000/30000/40000/50000, IFNAR2 = base + 1000,
   VEGFA = base + 2000, plus the chunk index (S15).
4. Same shared length list per target, same order for every method (state/lengths.json).

Caveat on the VEGFA-vs-TrkA cost ratio above (R4): the two single chunks compared had different binder lengths (VEGFA test L=66, TrkA beam
calibration binder ~95 from `n_196` = 101 target + 95), so the ~1.2x is confounded by length and is only a rough indication, not a measured ratio.
