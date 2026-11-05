# How the Run Was Conducted: Condensed Run Report

> **Run and original report:** Kinshuk ([@sinitskiy](https://github.com/sinitskiy)), executed by an AI agent (claude-opus-5) on NEU's Explorer cluster.
> **This version:** condensed and reformatted by Anukool with Kinshuk's permission. Job logs, local paths, account details and the long command transcript were left out for length and privacy. All numbers shown are unchanged from the original `RUN_REPORT.md`, which remains the full record.

Results are in `RESULTS.md`. This document covers how the run was done and what is wrong with it. Numbers are *measured*, *inherited* from the brief, or *inferred* from other numbers.

---

## 1. Run at a glance

| Item | Detail |
|---|---|
| Task | Inference-time search for protein binder design, 5 strategies x 3 targets = 15 pairs |
| Model repository | `NVIDIA-BioNeMo/Proteina-Complexa` at commit `8fc6f5c8…` |
| Cluster | NEU Explorer, Rocky Linux 9.7, Slurm 23.11.6 |
| GPU used | A100-SXM4-80GB for attestation; H200 for calibration (`hardware_attestation_h200.json`) |
| Precision | fp32 storage with TF32 matmul (the repository uses no bf16 or autocast) |
| Budget | 15.9144 GPU-h charged of a 30.0 ceiling |
| Status | All 15 pairs complete |

---

## 2. Setup problems found along the way

**Two environment failures, both from unpinned dependencies.** The first GPU job failed because the model repo's public build script pins the big packages (jax, jaxlib, torch) but leaves small ones unbounded. A fresh build therefore resolves incompatible versions, reports success, then fails at import time inside the first, most expensive GPU job.

1. `dm-haiku` 0.0.17 needed a newer `jax` than the pinned 0.4.29 (with `chex` and `optax` also too new). Fixed by pinning down to dm-haiku 0.0.12, chex 0.1.86 and optax 0.2.2, because moving jax up would have broken colabdesign and alphafold-colabfold.
2. `atomworks` was unpinned and missing from `pyproject.toml`, and its install failure was swallowed by an `|| echo "Warning"`. It is needed to parse target strings such as VEGFA's `V14-107,W14-107`.

Cost: 0.2044 GPU-h, all in the failed calibration job. Every repair ran on CPU partitions at zero GPU cost.

**Quota.** No per-user quota tool worked on this cluster. Instead the run recorded free space and a 1 GiB write test that succeeded on `/scratch`, `/home` and `/tmp`.

**GPU request.** The run asked for `gpu:a100:1` explicitly, since a bare `gpu:1` can land on a V100 or T4 that lack bf16.

---

## 3. Targets

All three matched the brief field for field.

| Target | Tier | Target input | Hotspots | Binder length |
|---|---|---|---|---|
| TrkA | easy | X282-382 | X294, X296, X333 | 50–120 |
| IFNAR2 | easy | A1-103 | A45, A73, A75, A77, A89, A91 | 60–175 |
| VEGFA | hard | V14-107,W14-107 | W81, W83, W91 | 50–140 |

The brief itself is inconsistent: it mentions a "medium" tier that its own table does not contain. The run followed the explicitly named allocation (two easy, one hard).

**Scope query.** Midway, the operator said the brief had been updated to 19 targets. The agent checked and found the file byte-identical, and the brief says "do not widen the set". After the operator overrode this, the run planned 19 targets (95 pairs), but measurement showed that was unaffordable and it was narrowed back to the brief's 3. The agent notes its cost model overestimated large-target cost, so 19 targets may have been more affordable than concluded.

---

## 4. The chain-identification audit (the most consequential finding)

The model repository never identifies the binder chain from structure. It relies on conventions: "the binder is the last chain alphabetically" (about ten sites, including the metric code for binder scRMSD, interface pAE and clustering), hardcoded `"A"`/`"B"` defaults, or positional slicing.

Hazards for the two-chain VEGFA target:

- Binder chain id is computed by alphabet arithmetic. With target chains V, W it yields `"X"`, which does not exist in the generated complex, and downstream selections come back empty.
- For multi-target complexes, six interface metrics are set to a literal `0` (not NaN), which passes thresholds and pollutes averages. This run disables those metrics.
- The refolded complex fuses V and W into one block, so generated and refolded chains are paired by file order.
- The chain-repair script requires exactly `{"A","B"}` and silently skips everything else.

The convention happens to work for VEGFA because the binder is assigned index `max(target indices)+1`, giving chains A, B, C with `sorted()[-1]` = C. That is a property of this generation path, not a guarantee.

**What the run did instead.** `verify_chains.py` identifies chains by content (CA count and residue sequence against the target PDB) and fails the job if verification fails. It was self-tested on three fixtures (normal layout, binder-first layout, empty chains). VEGFA is a homodimer (V and W identical), so V versus W rests on file order, and the verifier flags this explicitly. The binder itself is unambiguous.

**A correction to the brief's prediction.** The brief predicted a wrong chain id would make every design its own cluster. Here clustering is external Foldseek, so the failure is instead silent exclusion: files with empty binder chains are dropped and the denominator shrinks. NaN metrics lose a design rather than creating a false positive.

---

## 5. Repository defaults overridden to match the brief

| Setting | Repo default | This run |
|---|---|---|
| Sequence types | `self` | `self` and `mpnn`, reported separately |
| Redesign sequences | 2 | 8 |
| Inverse folding model | `soluble_mpnn` | `protein_mpnn` |
| ipAE test | `<=` | `<` |
| pLDDT test | `>=` | `>` |
| Seeds | fixed | distinct per job |
| Search algorithm | `best-of-n` | set per category |
| Monomer, ESM and designability metrics | on | off (cost decisions, not science) |
| GPU request | bare `gpu:1` | `gpu:a100:1` |

The ipAE scale was checked in code: the stored value is pAE/31 and is multiplied back before the `< 7` test.

---

## 6. Metric checks

Observed ranges over all 410 evaluated candidates show each threshold discriminates:

| Metric | ProteinMPNN range | Native range |
|---|---|---|
| Complex pLDDT | 0.462–0.965 | 0.572–0.959 |
| ipAE (after x31) | 3.844–27.962 | 3.906–28.148 |
| Binder scRMSD | 0.205–4.807 | 0.036–4.132 |

**Designs exactly on a threshold.** Five of 410 candidates sit at pLDDT = 0.900 exactly. Only one changes verdict between the repo's `>=` and the brief's `>`: an IFNAR2 independent-sampling native-sequence design (ipAE 5.828, scRMSD 0.442). IFNAR2 independent sampling therefore reports 8 native successes, not the 9 the unmodified repository would give. That is the entire measurable effect of the override: 1 of 820 candidate-category pairs.

**Folding setup.** The in-loop reward and the evaluation refold use the same AF2-multimer configuration: 3 recycles, templating on, initial guess on, and a single AF2 model (`models=[0]`, no ensemble). For the native-sequence category their agreement is therefore procedural, not independent confirmation.

---

## 7. Clustering method

Foldseek was not installed and the repo's chain selection is unreliable, so the run uses its own `cluster_successes.py`:

1. Superimpose each complex on the shared target chains (Kabsch, CA atoms).
2. Measure binder-to-binder distance as symmetric mean nearest-neighbour CA distance, defined for binders of different lengths.
3. Single-linkage clustering at **2.0 Å**.

Every pairwise decision is logged as structural or shortcut. The 2.0 Å threshold was chosen by the author with no external source, and no sensitivity sweep was run, so all "unique" counts depend on it.

---

## 8. Budget (measured, from `sacct`)

| Item | GPU-h |
|---|---|
| Calibration, attestation, smoke (two failed calibrations charged in full) | 1.1078 |
| Experiment, every attempt | 14.7886 |
| of which produced kept output | 10.5853 |
| of which produced discarded output (TrkA retries) | 4.2033 |
| Analysis and transfer jobs that should have been zero | 0.0147 |
| **Total charged** | **15.9144** |
| Remaining of 30.0 *(inferred)* | 14.0856 |

The ledger covers 36 GPU jobs. Six failed or cancelled jobs account for 4.6 GPU-h, or 29% of the total. Environment build (4726 s) and weight downloads ran on CPU and cost zero GPU-hours, so they are not in any cost-per-success figure.

---

## 9. Calibration measurements

Job on an H200 at fp32 with TF32:

| Quantity | Value |
|---|---|
| Generation, reward off | 234 s per invocation (N=8, warm); 593 s (N=4, cold) |
| Generation with reward | 287 s (N=4, warm) |
| Evaluation per candidate | 73.5 s *(inferred: 294 s / 4)* |
| Per AF2 refold | 8.17 s *(inferred: 294 s / 36)* |
| Peak VRAM (generation, evaluation) | 8650 MiB, 6189 MiB |
| GPU utilisation | 87–100% |

Peak VRAM is 6.0% of the H200's 143,771 MiB and is the same at N=4 and N=8, so time rather than memory was the constraint.

**One measurement failed.** The reward loop's added cost "by difference at the same batch size" came out negative because the first stage paid cold start (model load, JIT compile, cold cache). The slope and fixed-cost fit were discarded as nonsensical, and the figure is reported as absent rather than estimated.

---

## 10. Known limitations

- **The difficulty finding rests on one hard target** (VEGFA); it is a reversal seen once.
- **No error bars:** one seed per pair, no replication.
- **Unique counts depend on the 2.0 Å threshold** with no sensitivity analysis.
- **Curve interior points are reconstructed**; only endpoints are measured on both axes.
- **Matched allowance, not matched realised compute:** utilisation ran 14–72%.
- **Reward-loop cost** was never measured cleanly (see section 9).
- **The refinement method's per-candidate cost is unmeasured**; its allowance was enforced by timeout.
- **No cross-family comparison:** BindCraft, BoltzDesign1 and AlphaDesign were not run, because their environments could not be built within the budget.
- **Reduced precision was not tested**, so the possible ~2.6x bf16 speedup and its effect on quality are unknown.
- **Eight analysis and transfer jobs ran on GPUs** despite headers saying zero cost (0.01472 GPU-h); the ledger is unaffected because it reads `AllocTRES`.
- **The ledger's first `sacct` window was wrong** and dropped early charges until widened to a day before the run.
- **Provenance gaps:** the connector directory was not a git repo, an expected skill file was absent, and no operator checksum existed for the briefs.
- **Nothing was pushed:** no remote was declared, so the repository was committed locally only.
