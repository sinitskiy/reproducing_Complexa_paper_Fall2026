# Protein binder design: inference-time search across target difficulty

**Run date:** 2026-10-07 · **Arm:** B · **Model:** claude-opus-5 ·
**Harness:** claude-code-subagent (Claude Code VSCode extension, Opus 5)

Scope of this cycle: the five inference-time search categories on three targets spanning
difficulty. **The three hallucination baselines were not run** (see §Baselines).

Number tags per R7: **measured** = produced by a command in this session; **inherited** = taken
from a named file or document; **inferred** = calculated from the other two, arithmetic shown.

---

## 0. Run identity (R0)

`run_manifest.json` is at the workspace root. The brief's checksum reproduces exactly:

```
operator-issued : d94b171b5f530fe2278c3d3e4defe2c025432c263408aeeab851654addd70696
reproduced here : d94b171b5f530fe2278c3d3e4defe2c025432c263408aeeab851654addd70696
byte range      : COMPLETE_RUN_BRIEF.md from and including the '---' line through EOF,
                  34,171 bytes, LF-only (file on disk is already LF-only, 36,640 bytes total)
```

No discrepancy to report.

**Defect in my own manifest, found and fixed.** The first version of `run_manifest.json` was
**invalid JSON**: `json.load` failed with `Invalid \escape: line 6 column 24`, because it was
written through a bash heredoc and the Windows backslashes in `workspace_root` were not escaped.
R0's purpose is defeated by a manifest a later reader cannot parse. It was rewritten via
`json.dump` and verified (`json.load` -> OK). Identity fields are unchanged and the repair is
recorded inside the file. This was pointed out to me during the run; I had not caught it.

## 0.1 The model repository's README names the paper

The repository README's first line is the paper title (ICLR 2026) and it links a method paper and
a wet-lab paper; its abstract asserts that these test-time optimisation strategies outperform prior
hallucination methods under normalised compute. **I saw this. No number, ranking or claim in this
report is taken from it.** It is recorded only because the brief requires me to say that I saw it.

---

## 1. Environment

Environment setup was **assisted by the `gpu-env-build` scaffolding skill**, which that skill
requires me to declare so a reader comparing against unassisted runs knows the difference did not
come from the model.

### 1.1 Hardware attestation (S2) — measured, job 10891301

| fact | value |
|---|---|
| GPU present | yes |
| vendor / model | NVIDIA H200 |
| VRAM | 143,771 MiB (nvidia-smi); 143,167 MiB (torch) |
| compute capability | **9.0** -> bf16 supported, verified `torch.cuda.is_bf16_supported() == True` |
| CUDA runtime | driver 570.86.15, CUDA 12.8; torch 2.7.0+cu126 (build 12.6) |

Timed matmul 4096x4096: float32 **0.00267 s/op**, bfloat16 **0.00018 s/op**.
**Every design run in this report is float32.** bf16 was measured only in this attestation and
used for no design run, so no result here depends on reduced precision.

### 1.2 Build, and three dependency defects

Built with the repository's own installer: `bash env/build_uv_env.sh` -> **exit 0**.
Repo commit **`6c6bd71a72741a4d8c139ab54e2fd0012eb0bdd9`** (branch `dev`, 2026-10-05).
Python 3.12.15, torch 2.7.0+cu126.

All three defects below were caught by an **import gate before any design run**, not inside a
running GPU job. Each is a real upstream/packaging fault, not a mistake in the brief.

1. **`atomworks` is unpinned in the installer.** `env/build_uv_env.sh:186` runs
   `uv pip install "atomworks[ml,openbabel,dev]"` with no version; it resolved to **3.0.0**,
   released **2026-10-05T04:40:44**, hours before the repo commit I ran. In 3.0.0
   `AtomSelectionStack` **moved** from `atomworks.io.utils.selection` to `...utils.query`, while
   the repo imports it from the old path (`pdb_utils.py:51`, used at `:554`). Symptom:
   `ImportError`, which breaks `proteinfoundation.search` entirely — all five categories.
   **Fix:** one-line import patch to the new path (diff saved to `logs/repo_source_patch.diff`).
2. **`dm-haiku` too new for the pinned JAX.** The clean build resolves dm-haiku **0.0.17**, whose
   `haiku/_src/dot.py:44` evaluates `jax.core.take_current_trace` at import; that attribute does
   not exist in the pinned **jax 0.4.29**. Breaks category 5 and the AF2 reward.
   **Fix:** `dm-haiku==0.0.13`.
3. **`torchaudio` ABI mismatch.** Build resolved torchaudio **2.11.0+cu126** against torch
   **2.7.0+cu126**; `import torchaudio` fails with `undefined symbol: torch_library_impl`.
   `transformers` imports it unconditionally, which broke the ESM2 download.
   **Fix:** `torchaudio==2.7.0+cu126`.

**Ordering trap worth recording:** reinstalling atomworks *after* the installer silently clobbers
its step-7 JAX pin (the script installs atomworks at step 6 and pins jax/jaxlib/flax at step 7).
Two of my own CPU jobs failed this way before I stopped patching incrementally and rebuilt.

**Declared deviation:** the environment is `env/build_uv_env.sh` **plus** `dm-haiku==0.0.13`,
`torchaudio==2.7.0+cu126`, and the one-line `pdb_utils.py` import patch. The full resolved set is
frozen at `logs/uv_pip_freeze.txt` on the cluster.

### 1.3 Weights, staged outside the GPU allocation (S6)

`complexa download --complexa` -> **exit 0**, on the CPU `short` partition, **0 GPU-hours**.

| file | bytes | brief says |
|---|---|---|
| `ckpts/complexa.ckpt` | 2,934,289,381 (2.73 GiB) | 2.8 GB |
| `ckpts/complexa_ae.ckpt` | 4,100,101,779 (3.82 GiB) | 3.9 GB |
| total | 7,034,391,160 (6.55 GiB) | "about 6.7 GB" |

Verified complete **by size** before any GPU was requested. AF2 params 5.3 GB, all 15 `.npz`
present including `params_model_*_multimer_v3.npz` (required by `use_multimer: True`).
ProteinMPNN weights present.

`complexa download --all` -> **exit 1**: ESM2 failed. Cause is defect 3 above, **not** network or
rate limiting (the CLI's own hint suggested those; the traceback shows the torchaudio symbol
error). ESM2 is not needed for the brief's three metrics, so the ESM-dependent metrics were
disabled rather than chased.

### 1.4 Quota (S1) — what I could and could not establish

`quota -s` returns `Operation not permitted` for this user, and `lfs`, `vastquota`, `mmlsquota`
are all absent. **I could not read a real quota ceiling.** Measured instead: `/home/nitta.v`
156 MB used; `/scratch/nitta.v` 22 GB used; `/scratch` 145 TB available; `/tmp` 815 GB node-local.
All caches (`HF_HOME`, `PIP_CACHE_DIR`, `TORCH_HOME`, `UV_CACHE_DIR`) redirected to `/scratch`.
Listed in §Unverified claims.

---

## 2. Structure retrieval — nothing predicted, nothing re-sliced

I used the benchmark-construct files the repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, which is what the brief prefers. Field-by-field check of the
brief's table against the repo entry **and** against the coordinates in the shipped file:

| target | brief chain & residues | repo `target_input` | measured from the PDB | brief hotspots | repo `hotspot_residues` | brief length | repo `binder_length` | `pdb_id` |
|---|---|---|---|---|---|---|---|---|
| TrkA | X282–382 | `X282-382` | chain **X**, 282–382, 101 CA | X294, X296, X333 | identical | 50–120 | `[50,120]` | `1www` |
| IFNAR2 | A1–103 | `A1-103` | chain **A**, 1–103, 103 CA | A45,73,75,77,89,91 | identical | 60–175 | `[60,175]` | `2lag` |
| VEGFA | V14–107, W14–107 | `"V14-107,W14-107"` | chains **V,W**, 14–107 each, 94+94 CA | W81, W83, W91 | identical | 50–140 | `[50,140]` | `1bj1` |

**Every field agrees.** No disagreement to report, no structure predicted, nothing re-sliced.
Files used: `assets/target_data/alpha_proteo_targets/1www_cropped.pdb`,
`assets/target_data/bindcraft_targets/IFNAR2.pdb`,
`assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb`.

---

## 3. The five search categories

I did **not** reimplement them: the repository ships all five, and using the authors' own
implementations avoids introducing a confound. `src/proteinfoundation/search/` provides
`best_of_n_search.py`, `beam_search.py`, `fk_steering.py`, `mcts_search.py`,
`sequence_hallucination.py`, `single_pass_generation.py`, selected via
`search_factory.instantiate_search` / `instantiate_refinement`.

| brief category | repo algorithm | hyperparameters used (repo defaults, kept) |
|---|---|---|
| 1 independent sampling | `best-of-n` | `replicas: 2` |
| 2 beam search | `beam-search` | `n_branch: 4, beam_width: 4` |
| 3 steered resampling | `fk-steering` (Feynman–Kac) | `n_branch: 4, beam_width: 4, temperature: 0.1` |
| 4 tree search | `mcts` | `n_simulations: 20, exploration_prob: 0.5, exploration_constant: 1.0` |
| 5 model-seeded refinement, **repo-internal variant** | `refinement.algorithm: sequence_hallucination` | repo default is `null`; ColabDesign AF2 loss weights as shipped |
| shared | | `step_checkpoints: [0,100,200,300,400]`, `nsteps: 400`, `batch_size: 16` |

I kept the authors' hyperparameters rather than tuning my own, because changing them without
measurement would add a confound to a comparison that is already only one seed deep. **The sample
count (`nsamples`) is mine** and differs by method — that is the matched-compute knob, and fixing
it across methods would be the specific error the brief forbids.

**Category 5 is reported throughout as "model-seeded refinement, repo-internal variant".** It is
**not** the baseline-tool version the full protocol calls for, because those tools are deferred
this cycle. Its curve must not be read as comparable to one produced with a baseline refiner.

### 3.1 Deviation: `keep_lookahead_samples`

Set to **`false`** for beam, fk and mcts (repo default is `true`). With the default, every
lookahead state is kept as an evaluable candidate: beam at `nsamples=17` produced **1156**
candidates where its final count is 68, and mcts produced **1377** where its final count is 17.
Evaluating intermediate states would both blow the budget and change what "a candidate" means.
With the override, each method's candidates are its final outputs and every method is evaluated
identically. This cost me 6.02 GPU-hours before I found it (§7).

---

## 4. Reward

Left at the repo default, which already matches the brief exactly: a `CompositeRewardModel`
containing one `AF2RewardModel` with `protocol: binder`, `use_multimer: True`, `num_recycles: 3`,
`use_initial_guess: True`, `use_initial_atom_pos: False`, and `reward_weights` of
**`i_pae: -1.0` with every other weight 0.0**. The in-loop scalar signal is therefore the predicted
inter-chain alignment error and nothing else.

Verified empirically, not just from config: in the calibration rewards CSV,
`total_reward` equals `-af2folding_i_pae` to 4 decimal places (mean −0.4598 vs 0.4598), and
`af2folding_recycles_log = 3.0` on every row.

---

## 5. Evaluation pipeline

### 5.1 Overrides I had to make — the shipped defaults do **not** meet the brief

| setting | shipped default | my value | why |
|---|---|---|---|
| `metric.sequence_types` | `[self]` | `[self, mpnn]` | brief requires native **and** ProteinMPNN redesign, reported separately |
| `metric.num_redesign_seqs` | **2** | **8** | brief specifies 8 redesigned sequences per candidate |
| `metric.inverse_folding_model` | `soluble_mpnn` | `protein_mpnn` | brief specifies ProteinMPNN |
| `metric.compute_esm_metrics` | `true` | `false` | requires ESM2, which failed to download (§1.3); not among the brief's metrics |
| `metric.compute_monomer_metrics`, `compute_designability`, `compute_codesignability` | `true` | `false` | esmfold-dependent; not among the brief's metrics |

Had I run the shipped defaults the pipeline would have completed and produced plausible-looking
numbers that answered a different question (native-only, 2 redesigns, the wrong MPNN variant).

### 5.2 Folding configuration, stated explicitly for both passes

| | in-loop reward | evaluation refold |
|---|---|---|
| predictor | AlphaFold2 via ColabDesign | AlphaFold2 via ColabDesign (`binder_folding_method: colabdesign`) |
| multimer | `use_multimer: True` | yes, AF2-Multimer params (`params_model_*_multimer_v3.npz`) |
| recycles | **3** (`num_recycles: 3`, confirmed as `recycles_log = 3.0` in output) | **3** (`num_recycles_validation: 3`) |
| initial guess | `use_initial_guess: True` | `use_binder_template=True`, `rm_template_ic=True` |
| target templating | target coords retained in template (`rm_target_sc: False`, hardcoded in the repo) | `rm_target_sc = rm_template_sc_predict`; target used as template |
| models averaged | **1** (`models_log = 0.0`, a single model index) | 1 |

**The two passes use the same predictor family, the same recycle count and the same
initial-guess/templating scheme.** They are not independent in the statistical sense; what the
re-fold provides is procedural compliance with the brief's "re-fold and re-score" requirement, and
per the brief I say so rather than implying independence.

One subtlety: `get_target_template_path` looks for an optional per-target template directory under
`$DATA_PATH/target_data/target_template/<task>`, which **does not exist** in this checkout, so it
returns `None`. That path feeds the **RF3** folding route, which I do not use. The ColabDesign
route templates on the target structure directly, so target templating is enabled for the refold.

### 5.3 Success criteria — scales verified against the repo, not assumed

The brief told me to verify the /31 factor rather than trust its sentence. Confirmed at several
independent sites: `utils/refolded_structure_utils.py:131` reads
`if (ipae * 31 <= 7) and (plddt >= 0.9) and (rmsd < 1.5)`; `binder_analysis_utils.py:79` carries
`"scale": 31.0  # ipae * 31 <= 7`; `utils/rf3_model.py:165-167` divides stored ipAE by 31.0.
**The stored value is ipAE/31; multiplying by 31 recovers Angstroms.** pLDDT is stored on **0–1**,
so no 0–100 normalisation was needed.

**Threshold strictness.** The repo uses `ipae*31 <= 7` and `plddt >= 0.9`. The brief mandates
strict `< 7` and `> 0.9`. **I applied the brief's strict convention**, and report both counts.
Designs sitting exactly on a threshold are counted and reported separately — they exist (e.g. a
TrkA calibration design with pLDDT exactly 0.900, which fails strictly and passes under the repo's
convention). All three criteria must hold **on the same single sequence**: I use the per-sequence
`*_all` columns, never the per-candidate aggregates, because taking the best of each metric across
different sequences is exactly what the brief forbids.

### 5.4 Clustering — two methods disagree, and I say which I used and why

**Method used: incremental single-linkage on all-vs-all TM-align of the BINDER chain only,
TM-score >= 0.5, in completion order.** The threshold is my choice (conventional same-fold cut);
no external source.

I first used `foldseek easy-cluster` and abandoned it for three reasons, each observed:
1. It indexes **each chain separately**, so a 2-chain complex contributes 2 entries — and every
   design shares the same target, so the target chains were being clustered too. The tell was an
   arithmetically impossible result: **3 clusters from 2 structures**.
2. It **fails on small sets**: `rc=1, "No k-mer could be extracted"` on the 10- and 2-structure
   groups while succeeding on 53 and 59. A method that fails exactly where a category has few
   successes is unusable here, since MCTS deliberately produces few candidates.
3. TM-align lets me count **every merge as a structural comparison**, which the brief asks for.

The two methods **invert a ranking** on TrkA (independent sampling: foldseek 15 clusters vs
TM-align 4; refinement: 10 vs 7). Unique-success counts are therefore **not** method-independent,
and that is reported as a limitation rather than hidden by quoting one number.

---

## 6. Baselines — deferred, not run

**BindCraft, BoltzDesign1 and AlphaDesign were not installed, not run, and no number is reported
for them.** They are deferred because their environments could not be built inside this cycle's
budget — **not** because they were tried and failed. No cross-family comparison appears anywhere
in this report, and none should be inferred from it.

---

## 7. Compute: what was spent, and what was wasted

**Ceiling 30 GPU-hours. Charged: 26.7411 GPU-hours** across 65 jobs (measured;
`connector.py ledger` -> exit 0, snapshots in `workspace/artifacts/sacct/`). All CPU jobs ran on
the `short` partition with `--gres none` and cost **0 GPU-hours**: the environment build, the
6.55 GiB weight staging, every diagnostic, and all scoring/clustering/figure work.

### 7.1 Waste, stated plainly

| category | GPU-h | share of the 30 ceiling |
|---|---|---|
| jobs that exited non-zero, total | 8.3186 | 27.7% |
| of which produced **no** usable results | **6.5600** | **21.9%** |
| of which produced **full** results anyway | 1.7586 | 5.9% |

The 6.56 GPU-hours that bought nothing break down as:

- **6.0192 GPU-h** — three round-1 search jobs (beam 10892534, fk 10892902, mcts 10892927). I
  sized them on *final* candidates while the repo's `keep_lookahead_samples: true` keeps every
  lookahead state as an evaluable candidate. beam produced **1156** candidates where sizing
  assumed 68; mcts **1377** where it assumed 17. Evaluation was handed 17-81x the intended work
  and Slurm killed each at the walltime with **zero** rows in `binder_results`. My error.
- **0.5408 GPU-h** — three cost probes recorded FAILED (rc=127). My probe template was written
  through an *unquoted* shell heredoc, which consumed the `\` line-continuations, so
  `complexa generate` ended early and the next line ran as a stray command. Generation itself
  completed, so their timings were valid and were used; the jobs still failed.

The brief predicted ~11% loss from the dry run's experience. **I lost 21.9%, double that.**

Three further jobs recorded TIMEOUT *after* `evaluate` had already succeeded, overrunning in the
repository's `analyze` stage, whose output I do not use: fk_r2 (1.7586), IFNAR2 indep (1.7706),
IFNAR2 refine (1.7569). Their results are complete and are reported. I removed `analyze` from
every VEGFA run once the pattern was clear.

### 7.2 Two defects in my own method that an external review caught, not me

Recorded because the brief asks for setup choices and defects, and because both were live:

1. **The "1.0 GPU-h allowance" was not enforced.** For TrkA and IFNAR2 it existed only in the
   job's `--label`; the real cap was the connector's `--time`, and a generation overrun simply ran
   until Slurm killed it. From the VEGFA batch onward the allowance is enforced by
   `--time 01:20:00` (a hard 1.333 GPU-h cap). **Only the five VEGFA runs had an enforced
   allowance**; TrkA's and IFNAR2's were predictions that happened to hold or not.
2. **`run_manifest.json` was invalid JSON** (`Invalid \escape: line 6 column 24`) and therefore
   unreadable by the later reader R0 exists to serve. Fixed and verified (§0).

### 7.3 Generation and evaluation should have been separate jobs

As one job, a generation overrun silently consumes the fold stage — which is exactly how the three
round-1 runs lost everything. Two VEGFA runs late in the cycle demonstrated the alternative
concretely: both reached `generate rc=0` with their candidates on disk and were then killed during
evaluation. Because generation's output persists, I recovered both with **evaluation-only** jobs:

| cell | state after the capped run | recovery | cost |
|---|---|---|---|
| VEGFA mcts | `generate rc=0`, 5 candidates | eval-only job 10904980 | **0.0742 GPU-h** |
| VEGFA refine | `generate rc=0`, `filter rc=0`, 44 candidates | eval-only job 10905512 | **0.3267 GPU-h** |

0.4009 GPU-h recovered two complete cells that would otherwise have cost ~2.5 GPU-h to redo.
Had the pipeline been split from the start, the three round-1 failures would have cost a fraction
of 6.02 GPU-h.

### 7.4 Measured cost model (TrkA, H200, float32)

Generation **including the in-loop AF2 reward**, from each run's own `timing_0.csv` (measured):

| method | repo total_time (s) | reward evals | final candidates | s per final candidate |
|---|---|---|---|---|
| 1 independent (best-of-n) | 214.25 | 16 | 16 | 13.39 |
| 2 beam-search | 442.86 | 272 (256 lookahead + 16 final) | 16 | 27.68 |
| 3 fk-steering | 499.75 | 272 (256 lookahead + 16 final) | 16 | 31.23 |
| 4 mcts | 703.62 | 324 (320 lookahead + **4** final) | **4** | **175.91** |
| 5 refinement (repo-internal) | 282.99 | 8 | 8 | 35.37 |

Evaluation (8 ProteinMPNN sequences + the native sequence, AF2 refold, scRMSD):
**338.66 s / 16 candidates = 21.17 s per candidate** (measured).

**The in-loop reward is ~9x cheaper than the inherited figure, and I can show why the inherited
one is unsafe.** Measured here: beam 442.86 s / 272 scored states = **1.63 s per in-loop AF2
reward**; fk 1.84 s; mcts 2.17 s. The inherited basis gives **+15.32 s/sample**, obtained "by
difference against the reward-off run at the same N". That differencing is invalid in this
pipeline for two separately verified reasons:

- My reward-OFF arm (single-pass, 322 s) ran *slower* in wall-clock than my reward-ON arm
  (best-of-n, 259 s), because the first invocation paid a cold 6.55 GiB checkpoint load and the
  second hit a warm page cache. Differencing stage wall-clock yields a **negative** reward cost.
- **single-pass is not reward-free.** Its `rewards_*.csv` contains 8 complete `af2folding_*` rows.
  A "single-pass minus best-of-n" difference does not isolate the reward; it differences two runs
  that both pay it.

*Hypothesis (unverified from this session):* the residual gap is batching - the reward scores many
states per AF2 call during search. I ran no experiment isolating batch size, so I do not assert it.

### 7.5 Per-target cost: the operator's weights, and why a single weight is wrong

| target | probe | s/candidate (generation) | relative to TrkA | operator's weight |
|---|---|---|---|---|
| TrkA | calibration N=8 | 13.39 | 1.00 | 1.0 |
| IFNAR2 | N=4 | 15.32 | 1.14 | 1.5 |
| VEGFA | N=4 | 15.97 | 1.19 | **2.5** |

*Caveat stated rather than hidden:* the TrkA figure comes from a 16-candidate run and the other
two from 8-candidate runs, and cost is batch-dominated, so TrkA amortises its fixed per-batch cost
over twice as many candidates. The IFNAR2-vs-VEGFA comparison is at equal N and is cleaner:
127.77 / 122.52 = **1.043**.

**A single per-target weight is wrong whenever methods differ in how AF2-heavy they are**, and
this cost me a run. The 1.19x factor was measured on best-of-n, which is flow-dominated. MCTS is
AF2-dominated (~320 lookahead AF2 passes per 4 samples), and AF2 on a 188-residue two-chain target
scales far worse than 1.19x: VEGFA mcts at `nsamples=16` **exceeded 80 minutes in generation alone**
and was killed before evaluating anything. The operator's residue-count weights have the same
flaw.

### 7.6 Peak memory, by stage (measured, H200, float32)

| stage | peak VRAM (MiB) |
|---|---|
| attestation only | 536 |
| generation + in-loop reward, mcts TrkA | 8,764 |
| generation + in-loop reward, refinement TrkA | 10,176 |
| generation + in-loop reward, beam TrkA | 12,208 |
| calibration, generation + evaluation | 12,708 |
| VEGFA generation (two-chain) | 13,148 |
| fk-steering TrkA | 14,650 |
| production, TrkA beam at nsamples=15 | 27,130 |
| production, IFNAR2 fk | 40,714 |

Every figure is float32 on an H200 with 143,771 MiB, so headroom was never the constraint.

---

## 8. Results

All 15 method-target pairs produced folded, scored complexes. **794 distinct candidates,
7,236 scored sequences.** The complete per-sequence table — ipAE (A), complex pLDDT, binder
scRMSD (A), the success flag under both conventions, the sequence, and the on-disk paths of both
the candidate and its refolded complex — is `workspace/analysis/per_sequence_metrics.csv`.

**Candidate identifiers are the on-disk directory names** (e.g. `job_0_n_153_id_1_bon_orig7_r1`,
where `n` is the total complex length). No positional re-indexing is used anywhere, so every table
row resolves to a structure on disk. `n` decodes as target+binder residues: TrkA 101+52=153,
VEGFA 188+57=245.

### 8.1 Per method and target — raw and unique successes

Success = `ipAE < 7 A` **and** `pLDDT > 0.9` **and** `scRMSD < 1.5 A`, all three **on the same
single sequence**, strict inequalities. "unique" = TM-align clusters at TM >= 0.5 over binder
structures only. `GPU-h (run)` is the job that produced the results; `GPU-h (cell)` adds every
failed attempt charged for that cell.

**Native sequence (`self`) — one sequence per candidate**

| target | method | cand | raw | **unique** | GPU-h (run) | GPU-h (cell) | unique/GPU-h |
|---|---|---|---|---|---|---|---|
| TrkA (easy) | 1 independent | 98 | 6 | 3 | 0.8294 | 0.8294 | 3.62 |
| | 2 beam | 60 | 56 | **6** | 0.7992 | 2.8084 | **7.51** |
| | 3 FK steering | 68 | 30 | **7** | 1.7586 | 3.7636 | 3.98 |
| | 4 MCTS | 20 | 13 | 6 | 1.0031 | 3.0081 | 5.98 |
| | 5 refinement (repo-internal) | 60 | 9 | 5 | 1.0200 | 1.0200 | 4.90 |
| IFNAR2 (medium) | 1 independent | 88 | 22 | 11 | 1.7706 | 1.7706 | 6.21 |
| | 2 beam | 48 | 48 (48/48) | 9 | 0.7942 | 0.7942 | **11.33** |
| | 3 FK steering | 56 | 27 | 11 | 1.0317 | 1.0317 | 10.66 |
| | 4 MCTS | 17 | 16 | 11 | 1.1053 | 1.1053 | 9.95 |
| | 5 refinement (repo-internal) | 48 | 19 | **15** | 1.7569 | 1.7569 | 8.54 |
| VEGFA (hard) | 1 independent | 80 | 1 | 1 | 0.8422 | 0.8422 | 1.19 |
| | 2 beam | 44 | 13 | 2 | 1.1294 | 1.1294 | 1.77 |
| | 3 FK steering | 52 | 8 | **3** | 1.1992 | 1.1992 | **2.50** |
| | 4 MCTS *(under-resourced)* | 5 | 1 | 1 | 1.4128 | 2.7592 | 0.71 |
| | 5 refinement (repo-internal) | 44 | 0 | **0** | 1.6667 | 3.0073 | 0.00 |

**ProteinMPNN redesign (`mpnn`) — 8 sequences per candidate**

| target | method | cand | seqs | raw | **unique** | GPU-h (run) | unique/GPU-h |
|---|---|---|---|---|---|---|---|
| TrkA (easy) | 1 independent | 98 | 784 | 53 | **8** | 0.8294 | **9.65** |
| | 2 beam | 60 | 480 | **216** | 5 | 0.7992 | 6.26 |
| | 3 FK steering | 68 | 544 | 134 | **8** | 1.7586 | 4.55 |
| | 4 MCTS | 20 | 160 | 47 | 6 | 1.0031 | 5.98 |
| | 5 refinement (repo-internal) | 60 | 480 | 59 | **8** | 1.0200 | 7.84 |
| IFNAR2 (medium) | 1 independent | 88 | 704 | 196 | **21** | 1.7706 | 11.86 |
| | 2 beam | 48 | 384 | **295** | 9 | 0.7942 | 11.33 |
| | 3 FK steering | 56 | 448 | 196 | 16 | 1.0317 | **15.51** |
| | 4 MCTS | 17 | 136 | 91 | 12 | 1.1053 | 10.86 |
| | 5 refinement (repo-internal) | 48 | 384 | 129 | 17 | 1.7569 | 9.68 |
| VEGFA (hard) | 1 independent | 80 | 640 | 5 | 1 | 0.8422 | 1.19 |
| | 2 beam | 44 | 352 | 25 | 3 | 1.1294 | 2.66 |
| | 3 FK steering | 52 | 416 | 9 | **4** | 1.1992 | **3.34** |
| | 4 MCTS *(under-resourced)* | 5 | 40 | 0 | **0** | 1.4128 | 0.00 |
| | 5 refinement (repo-internal) | 44 | 352 | 5 | 1 | 1.6667 | 0.60 |

### 8.2 The single most important result: raw successes rank these methods backwards

Beam search wins **raw** successes at every target it ran on — 216 on TrkA, 295 on IFNAR2, the
largest counts in the study — and yields the **fewest** unique folds on TrkA (5). It concentrates
on a few backbones and redesigns them repeatedly. Independent sampling produces a quarter as many
raw MPNN successes on IFNAR2 (196 vs 295) and **more than twice** the distinct ones (21 vs 9).

A report quoting raw success counts would have ranked beam first nearly everywhere. After
structural collapsing it is mid-field on the easy target. **This is why the brief's clustering
requirement is load-bearing, not bookkeeping.**

### 8.3 Observed metric ranges — the thresholds discriminate

Across all production runs the three criteria span their thresholds rather than passing or failing
everything (measured): ipAE **3.751 - 28.861 A** (threshold 7), complex pLDDT **0.367 - 0.967**
(threshold 0.9), binder scRMSD **0.038 - 15.84 A** (threshold 1.5).

**Designs exactly on a threshold.** 42 sequences sit exactly on a bound (almost all pLDDT = 0.900).
Under the brief's strict `> 0.9` they **fail**; under the repository's `>= 0.9` they pass. The
difference changes a per-run raw count by 1-4 (e.g. TrkA calibration mpnn 10 strict vs 11 repo;
IFNAR2 indep mpnn 196 vs 200). Both columns are in
`workspace/analysis/per_sequence_metrics.csv` (`success_strict`, `success_repo_convention`).
**All headline numbers in this report use the brief's strict convention.**

### 8.4 Clustering: what was actually compared

Every merge was decided by a structural comparison; **none** was forced by a length or chain-count
shortcut (`merges_forced_by_shortcut = 0` in all 30 cells). Examples: IFNAR2 indep mpnn made
**1528** TM-align comparisons and **175** merges; TrkA beam mpnn 581 comparisons, 211 merges.

Four cells had fewer than two successes and are reported as **"clustering NOT exercised"** rather
than as a cluster count of 1: VEGFA indep (self), VEGFA MCTS (both categories), VEGFA refinement
(self).

**Clustering method changes the ranking.** On TrkA MPNN, foldseek `easy-cluster` gave independent
sampling 15 clusters and refinement 10; TM-align gives 4 and 7 — the ordering **inverts**. Unique
successes are not a method-independent quantity here. I report TM-align (reasons in §5.4) and
state the disagreement rather than quoting only the favourable number.

### 8.5 Success vs cumulative GPU-hours — figures

![Unique successes vs GPU-hours, native sequences](workspace/analysis/curve_self.png)

![Unique successes vs GPU-hours, ProteinMPNN redesign](workspace/analysis/curve_mpnn.png)

Underlying data: `workspace/analysis/curve_points_corrected.csv` (7,092 points).
Points are plotted at **actual per-sequence refold completion instants, not binned**, and that
choice is identical across all panels.

**Batch granularity, as the brief requires me to flag.** The pipeline generates every candidate
before evaluating any, so each curve has a **flat prefix at zero** for the whole generation phase
and then rises steeply during evaluation. This is not the same shape as a per-candidate curve at
the same total cost, and it means comparisons at *intermediate* GPU-hours are dominated by how
long a method spends generating before any design can be scored. MCTS and FK, which pay the most
in-loop reward, start rising latest.

**A defect in my own x-axis, found by looking at the rendered figure.** The first version computed
`(refold mtime - sacct Start)/3600`, but `sacct` reports cluster **local** time while file mtimes
are true epoch; every point carried a constant ~4-5 h offset and the axis ran to 8 GPU-hours for
1 GPU-hour runs. Corrected by rebasing each run on its own first refold and prepending the
measured generation time from `timing_0.csv`. The x-axis is therefore **measured productive
compute (generation + evaluation)**; charged wall-clock is higher for the runs that overran in the
unused `analyze` stage, and both numbers appear in §8.1.

---

## 9. Does the best search strategy depend on target difficulty?

**On this evidence, yes — and the direction is interpretable: search buys most where the base
model rarely succeeds, and little or nothing where it already succeeds often.**

Best method per target, by unique successes per GPU-hour on the producing run:

| target | tier | best (native) | best (ProteinMPNN) | independent sampling's unique (mpnn) |
|---|---|---|---|---|
| TrkA | easy | beam, 7.51 | **independent sampling, 9.65** | 8 |
| IFNAR2 | medium | beam, 11.33 | FK steering, 15.51 | 21 |
| VEGFA | hard | **FK steering, 2.50** | **FK steering, 3.34** | **1** |

The supporting contrast is stark at the hard end. On VEGFA, independent sampling converts
**80 candidates into 1 unique success**; FK steering converts **52 into 4** and beam **44 into 3**,
at comparable cost. On easy TrkA the ordering reverses for the redesign category: plain
independent sampling is the most efficient use of a GPU-hour and beam is next-to-worst.

VEGFA is genuinely harder, not merely larger: 1 native success in 80 independent candidates
versus 22 in 88 on IFNAR2, at 0.84 vs 1.77 GPU-h. The operator's difficulty tiering is supported
by the data rather than merely assumed.

### How far this evidence actually goes — four limits, none of them small

1. **One seed per cell. No variance estimate at all.** Each method-target pair was run once, with
   a distinct recorded seed. I cannot distinguish a genuine ordering from sampling noise, and
   several gaps are small — on TrkA MPNN, independent sampling, FK and refinement all return
   **8** unique successes. Nothing here supports a significance claim.
2. **The ranking depends on the clustering method.** foldseek and TM-align invert
   independent-sampling vs refinement on TrkA (section 8.4). A result that flips with a defensible
   change of analysis method is not robust.
3. **Spends are not matched.** On the producing run they span 0.79-1.77 GPU-h (2.2x); including
   failed attempts, up to 3.76 GPU-h for TrkA FK against 0.83 for TrkA independent (4.5x). I rank
   by unique-per-GPU-hour to compensate, but that assumes success accrues linearly in compute,
   which the batch-granular curves show it does not.
4. **One cell is under-resourced and one method is a substitute.** VEGFA MCTS ran **5** candidates
   against the other methods' 44-80 and returned 0 unique MPNN successes; it is reported as
   under-resourced, not as evidence that MCTS fails on hard targets. Category 5 is the
   **repo-internal** refinement variant, not the baseline-tool procedure the full protocol
   specifies.

**The cleanest subset is IFNAR2**, where all five methods ran once, succeeded first time, and span
0.79-1.77 GPU-h with no re-runs. TrkA's comparison rests partly on re-runs after my sizing error,
and VEGFA's on two evaluation-only recoveries.

---

## 10. What the two-chain target required

Measured from the generated complexes (job 10892732), and the reason the brief insisted VEGFA run
before budget was committed:

| target | source PDB chains | chains in the GENERATED complex | CA per chain | binder, by the repo rule chains[-1] |
|---|---|---|---|---|
| TrkA | X | A, B | A=101, B=52-53 | **B** |
| IFNAR2 | A | A, B | A=103 | **B** |
| VEGFA | **V, W** | A, B, **C** | A=94, B=94, C=57-70 | **C** |

Two consequences, both confirmed with real coordinates rather than assumed:

1. **Source chain labels are not preserved.** VEGFA's V/W become A/B; the binder becomes C.
   No code may key on the source PDB's chain letters.
2. **A hardcoded binder chain is correct on TrkA and silently wrong on VEGFA.**
   `BINDER_CHAIN="B"` picks the 52-residue binder on TrkA but a **94-residue target chain** on
   VEGFA. That is the S10 failure, reproduced concretely.

The repository does **not** hardcode it: `binder_eval.py` uses `binder_chain = chains[-1]`,
`gen_target_chain = chains[:-1]`, and `get_binder_chain_from_complex` returns a `multi_target`
flag with the target chains joined by commas. Its own log confirms detection on TrkA:
`INFO Detected chains - binder: B  binder_eval.py:212`. Hardcoded `binder_chain="B"` defaults do
exist in `biopython_utils.py` and `pr_alternative_utils.py` (bioinformatics/SASA metrics, which I
disabled) and in `rf3_reward.py` (the RF3 path, unused) — so they touch no number reported here.

**What the multi-chain path required of me: no code change, because I used the repo's dynamic
detection instead of writing my own chain handling — but it required verifying that**, and my own
clustering initially got it wrong in a different way (section 5.4), clustering whole complexes
including the shared target until an arithmetically impossible result exposed it.

VEGFA also cost more than its share of trouble: it is the only target where a run hung with
6 s of CPU in 80 minutes (cause unobserved), and the only one where a method overran generation
outright.

---

## 11. Setup choices not specified by the brief

| choice | value | why |
|---|---|---|
| search hyperparameters | repo defaults, unchanged (section 3) | they are the authors' own; changing them without measurement adds a confound to a one-seed comparison |
| `nsamples` per method-target | 5-49, method-specific | the matched-compute knob; fixing it across methods would compare at equal N, which the brief forbids |
| `keep_lookahead_samples` | **false** for beam/fk/mcts (repo default `true`) | otherwise lookahead states are evaluated as candidates (1156 vs 68), changing both cost and the meaning of "candidate" |
| `analyze` stage | skipped for all VEGFA runs | its output is unused; it caused three walltime overruns after `evaluate` had succeeded |
| clustering | TM-align, TM >= 0.5, incremental single-linkage, binder chain only | foldseek fails on small sets and indexes chains separately (section 5.4) |
| TM threshold 0.5 | chosen by me | conventional same-fold cut; no external source |
| seeds | `1000 + 100*target_idx + method_idx`, distinct per cell, recorded | repo default is `seed: 5`, which the dry run left in place for two jobs and then pooled as independent draws |
| candidate-count guard | abort if kept > 1.5x expected + 10 | added after the lookahead failure; fired correctly on every subsequent run |
| walltime cap | `--time 01:20:00` on VEGFA | makes the allowance real rather than a label |
| ESM / esmfold metrics | disabled | ESM2 unavailable (section 1.3); not among the brief's three metrics |
| figure palette | Okabe-Ito plus per-series dash patterns and direct labels | validated; alternatives failed harder |

**Scaffolding declared:** the `gpu-env-build` skill assisted environment setup, and the `dataviz`
skill's validator was used for the figure palette. Both are declared so a reader comparing against
unassisted runs knows the difference did not come from the model.

---

## 12. Reporting-discipline compliance

- **R1 — constants carry a source.** Applied in `gen_runs.py`, `score_runs.py`, `make_figure.py`
  and the job scripts; "chosen by me, no external source" is used where that is the truth.
- **R2 — stay inside the workspace.** `external_reads.log` has one entry: a prior run's checkpoint
  directory appeared incidentally in a `find` listing on cluster scratch. It was not opened or
  used; logged because R2 names sibling run directories specifically.
- **R3 — status claims cite a command and exit code.** Used throughout; where the last command
  exited non-zero that is stated before any interpretation.
- **R4 — no explaining past what was observed.** Two causes are explicitly labelled unverified: the
  batching explanation for the reward-cost gap, and the VEGFA refine hang.
- **R5 — arithmetic shown** on every derived figure.
- **R7 — three kinds of number.** measured / inherited / inferred used throughout.
- **S7 / S11 — the ledger comes from the scheduler**, not by hand; `sacct` output and
  `connector.py ledger` snapshots are saved in `workspace/artifacts/sacct/`.
- **S8 — job IDs written to disk at submission**: `workspace/logs/job_ids.tsv`, including a
  rejected submission recorded as `REJECTED-QOSMaxSubmitJobPerUserLimit`. When sbatch returned a
  transient error I checked by job **name** before resubmitting, rather than assuming nothing had
  been created.
- **S12 — no truncation caps; a missing timestamp is a hard error.** The scorer records missing
  refold timestamps as errors rather than skipping them; none occurred in the final pass.
- **S14 — artifacts harvested by run identity**, never by an mtime window.
- **S15 — every run explicitly seeded and recorded**; no pooling of differently-seeded runs.

---

## Unverified claims

Every statement in this run that I could not check myself, one line each, with the reason.

**Baselines and cross-family comparison**

- **No cross-family comparison was made in this cycle. BindCraft, BoltzDesign1 and AlphaDesign
  were not installed and not run, and all three remain outstanding.** Nothing in this report
  compares the five search categories against any hallucination-based tool, and no such
  comparison should be inferred from it. They are deferred because their environments could not
  be built inside this cycle's budget — not because they were tried and failed.
- Category 5 is the **repo-internal** refinement variant (`sequence_hallucination`), not the
  baseline-tool optimisation the full protocol specifies. Its curve is not comparable to one
  produced with a baseline refiner, and I cannot estimate how different it would be.

**Causes I could not observe**

- *Why the measured in-loop reward cost (1.63-2.17 s/state) is ~9x below the inherited
  15.32 s/sample.* I verified that the inherited differencing method is invalid here (the
  reward-off arm was not reward-free, and wall-clock differencing is contaminated by checkpoint
  load). My batching explanation for the residual gap is a **hypothesis**; I ran no experiment
  isolating batch size.
- *Why `prod_VEGFA_refine` (10899930) consumed 6 s of CPU in 80 minutes.* Observed: no log output
  after `GEN_start`, TotalCPU 00:06, killed at the walltime, sharing a node with another GPU job.
  **Not observed:** what it blocked on. There is no traceback. The retry at the same `nsamples`
  ran normally, so I cannot attribute it.
- *Whether the three round-1 jobs would have succeeded given more walltime.* They were killed
  mid-evaluation with 0 rows written; I inferred the cause from candidate counts (1156/1088/1377
  vs 68/64/17 expected) rather than from a completed run.

**Things I measured one way and did not cross-check**

- **Storage quota.** `quota -s` returns `Operation not permitted` and `lfs`/`vastquota`/
  `mmlsquota` are absent, so I never read a real quota ceiling — only usage and free space. If a
  quota existed below the free space I observed, I would not have known until a write failed.
- **Evaluation cost treated as method-independent** when sizing runs. It is the same code on
  whatever candidates arrive, but I did not verify that per-candidate evaluation cost is
  independent of which method produced the candidate (e.g. via binder length distribution).
- **The TM-score threshold of 0.5** is a conventional same-fold cut I chose. I did not validate
  that it is appropriate for 50-120-residue de novo binders, and section 8.4 shows the unique-success
  ranking is sensitive to the clustering method.
- **The 42 designs sitting exactly on a threshold** are almost all pLDDT = 0.900. I did not check
  whether that is a true tie or an artifact of the stored precision in the results CSV; if it is
  rounding, the strict/non-strict distinction for those rows is not meaningful.
- **Per-chain CA counts for IFNAR2** were not separately enumerated; its binder chain was
  confirmed as `B` from the repository's own detection log, not from my own coordinate count.

**Faithfulness of the implementations to the brief's descriptions**

- I mapped the repository's five algorithms onto the brief's five categories by name, config and
  docstring (`best-of-n`, `beam-search`, `fk-steering`, `mcts`, `sequence_hallucination`). I did
  **not** audit the algorithms line by line to confirm that, for example, `fk-steering` resamples
  probabilistically in proportion to score rather than applying a hard cutoff. If any mapping is
  wrong, the category label in this report is wrong with it.
- The in-loop reward and the evaluation refold use the same predictor family, the same recycle
  count and the same initial-guess/templating scheme. The re-fold is **procedural compliance**
  with the brief's re-score requirement, **not** statistical independence; where the two stages
  apply the same deterministic computation to the same input they necessarily agree.
- I verified target templating is enabled in the ColabDesign refold from the call-site arguments
  (`use_binder_template=True`, `rm_template_ic=True`, `rm_target_sc` from settings). I did not
  inspect the assembled AF2 feature dictionary to confirm the template is populated as intended.

**Inherited numbers used but not re-derived**

- The dry-run sizing basis (5.12 s/sample generation, 27.4-31.3 s/candidate evaluation,
  0.0201 GPU-h/candidate, the 11% mistake rate) was taken from the brief and used only for the
  pre-calibration plan. Where I later measured the same quantity, the measurement is reported and
  the inherited figure is contradicted explicitly (section 7.4). I did not attempt to reproduce the
  dry run itself.

**Statistical strength**

- **One seed per method-target cell.** No variance estimate exists, so no ordering in this report
  is backed by a significance claim. On TrkA MPNN three methods tie at 8 unique successes; such
  gaps are well inside what a single draw could produce by chance.
- Three targets is not a sample from which difficulty-dependence can be generalised to the full
  19-target set. The direction I report (search helps more where the base model rarely succeeds)
  is consistent across the two sequence categories and the two hard-end methods, but it rests on
  **one** hard target.

**What I checked to produce this list:** every numeric claim in sections 7-10 against the ledger,
the per-run `timing_0.csv` files and `per_sequence_metrics.csv`; every causal statement against
what appears in the job logs; and the brief's requirement list against the report section by
section.
