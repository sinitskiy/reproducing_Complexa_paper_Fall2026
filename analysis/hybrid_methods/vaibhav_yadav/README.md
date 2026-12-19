# Throughput and cost accounting in the Complexa binder-design pipeline

**Vaibhav Yadav — HW14 Subtask 1 (hybrid search method) — 2026-12-17**

---

## Summary

While building an adaptive-probe hybrid search method, the supporting measurements turned
into the more useful result. This note reports them.

Running the Complexa design pipeline on Explorer A100s, **per-candidate cost and
per-candidate success rate both reproduce the values implied by the ref2 replay.** There is
no model deficit and no hardware deficit. What does not reproduce is the number of unique
successes per GPU-hour, and the entire gap is accounted for by **per-invocation startup
cost**.

That cost is paid once per pipeline invocation. A curve whose points are *measured* at chunk
boundaries pays it once per boundary. A curve whose points are *apportioned* from a single
long run pays it once per cell. On a target with five hotspot tasks and twelve curve points,
the difference is about 70% of the budget.

The ref2 curves are reproducible under apportioned accounting and are not reproducible
under measured accounting. This is a statement about the accounting convention, not about
the method.

---

## 1. The cost model

Pipeline cost is affine in the number of candidates:

```
cost(n) = fixed_per_invocation + marginal_per_candidate x n
```

Both terms were measured with a **two-point difference estimator**, which cancels the
constant term:

```
marginal = (t2 - t1) / (n2 - n1)
fixed    = t1 - marginal x n1
```

A single calibration point cannot separate the two: it conflates model loading, AF2
parameter loading and per-candidate work into one number, and over-estimates the marginal.

### Measured on 18_DerF21 (job 12683253, A100 80 GB, `analyze` dropped)

| point | nsamples | batch | candidates refolded | elapsed (s) |
|---|---|---|---|---|
| P1 | 8 | 8 | 16 | 644.9 |
| P2 | 32 | 16 | 64 | 1883.6 |

```
marginal = (1883.6 - 644.9) / (64 - 16) = 1238.7 / 48 = 25.806 s/candidate
fixed    = 644.9 - 25.806 x 16          = 644.9 - 412.9 = 232.00 s/invocation
check    = 1883.6 - 25.806 x 64         = 232.00 s        (consistent)
```

**fixed = 232.0 s/invocation, marginal = 25.81 s/candidate.**

### The marginal is AF2-bound

Decomposing the marginal by pipeline stage:

| stage | marginal (s/candidate) | share |
|---|---|---|
| generate | 14.281 | 55.3% |
| evaluate | 11.444 | 44.3% |
| filter | 0.075 | 0.3% |
| **AF2 total** | **25.725** | **99.7%** |

Of 25.806 s, **25.725 s is AF2 refolding**. Both the generate stage (reward computation) and
the evaluate stage (re-folding and re-scoring) are dominated by it.

**Batching does not help.** Batch sizes of 4, 8 and 16 left the marginal flat. The cost is
per-structure AF2 work, not model forward passes, so amortising a larger batch over one
invocation reduces the *fixed* share only. Running several hotspot tasks per invocation —
which would amortise the fixed cost properly — is **not available**: `task_name` is
single-valued in `cli_runner.py`, and the two-name usage comment in the config is
misleading.

### Measured independently on 24_SpCas9 (job 12685209)

| point | nsamples | candidates refolded | elapsed (s) |
|---|---|---|---|
| chunk 1 | 4 | 8 | 657.045 |
| chunk 2 | 12 | 24 | 1034.198 |

```
marginal = (1034.198 - 657.045) / (24 - 8) = 23.572 s/candidate
fixed    = 657.045 - 23.572 x 8            = 468.47 s/invocation
```

**The fixed cost is target-dependent and roughly doubles on SpCas9** (468 s vs 232 s), whose
cropped target is 220 residues (`A96-174` + `A306-446`). The marginal is slightly lower.
Projections below use each target's own constants where available.

---

## 2. The success rate reproduces

On 18_DerF21, 80 candidates, scored under the criteria in `rules.json`
(ipAE < 7 A after the repo's own `scale: 31.0`, complex pLDDT > 0.9, scRMSD < 1.5 A;
Foldseek `easy-cluster --alignment-type 1 --tmscore-threshold 0.5` on the extracted binder
chain alone, `chain_input_verified: true`):

| quantity | measured |
|---|---|
| candidates | 80 |
| distinct sequences | 76 |
| raw successes | 15 (**18.75%**) |
| unique successes after clustering | 12 (**15.0%**) |
| cluster collapse | 20% |

Inverting ref2's reported result through the measured marginal gives the rate ref2 must
have achieved:

```
implied candidates = 5.36 h x 3600 / 25.806 s = 747.7
implied rate       = 144 / 747.7              = 19.26%
```

**18.75% measured against 19.26% implied.** The pipeline is producing successful binders at
the expected rate. Applying the same inversion across the replay gives a plausible,
sensibly ordered spread of per-target rates across all 13 targets
(`data/ref2_implied_rates.csv`): 0% on the three targets ref2 reports as complete failures
(Betv1, CbAgo (PAZ), HER2-AAV), 0.65% on CD45, 1.59% on SpCas9, rising to 34.12% on
IFNAR2. The implied candidate counts cluster tightly in 745–765 because every cell was
given about the same budget, which is what the inversion should produce if the constant is
right. Source: `results_per_target.csv`, column `pure_best_of_n`.

---

## 3. The arithmetic of the shortfall

With `k` curve boundaries, `T` hotspot tasks pooled into one budget, and budget `B`:

```
candidates(k) = (B - T x fixed x k) / marginal
```

Each boundary costs a full pipeline startup, **per task**, because tasks cannot share an
invocation.

### Derf21 — 5 hotspot tasks, B = 5.5 GPU-h = 19800 s, Derf21 constants

```
candidates(k) = (19800 - 5 x 232 x k) / 25.806 = (19800 - 1160k) / 25.806
```

| boundaries `k` | candidates | proj. unique @ 15% | proj. raw @ 18.75% | ref2 = 144 |
|---|---|---|---|---|
| 1 | 722.3 | 108.3 | **135.4** | short |
| 4 | 587.5 | 88.1 | 110.1 | short |
| 8 | 407.7 | 61.1 | 76.4 | short |
| 12 | 227.9 | 34.2 | 42.7 | 24–30% of ref2 |

**Derf21 is unreachable at any boundary count.** Even at `k = 1` — a single measurement,
no curve at all — and even crediting the *raw* success rate rather than the post-clustering
unique rate, the ceiling is **135.4 against ref2's 144**. The absolute ceiling ignoring
startup entirely is `19800 / 25.806 = 767` candidates, i.e. 115 unique at 15%.

At `k = 12`, startup consumes `5 x 232 x 12 = 13920 s` of 19800 s — **70% of the budget** —
before a single candidate is produced.

### SpCas9 — 1 hotspot task, SpCas9 constants

```
candidates(k) = (19800 - 468.47k) / 23.572
```

| boundaries `k` | candidates |
|---|---|
| 1 | 820.1 |
| 4 | 760.5 |
| 8 | 681.0 |
| 12 | 601.5 |

ref2's implied candidate count is `5.41 x 3600 / 25.806 = 754.7`. At 12 boundaries we reach
**601.5, or 80% of ref2's**, giving `601.5 x 1.59% = 9.6` unique against ref2's 12.

**SpCas9 is reachable at 12 boundaries.** One task instead of five is the whole difference.

### Measured versus apportioned accounting

The two conventions differ by exactly the startup term:

| convention | startup paid | Derf21 candidates at k=12 |
|---|---|---|
| measured at each boundary | `T x fixed x k` | 227.9 |
| apportioned from one run | `T x fixed x 1` | 722.3 |

Nothing about the model changes between these rows. Measured-boundary accounting is the
stricter standard, and on a multi-hotspot target it is strictly more expensive by a factor
that grows linearly in the number of curve points. **A curve reported under one convention
should not be compared point-for-point against a curve reported under the other.**

---

## 4. C1 probe result (24_SpCas9), stated as measured

Job 12685209, A100 80 GB (d1029). Best-of-N probe, 1.5 GPU-h budget.

| quantity | measured |
|---|---|
| chunks | 5 (4 with rc=0) |
| closed at | **1.4489 GPU-h** of 1.5000 (undershoot 184 s) |
| candidates | 82 |
| distinct sequences | **82 / 82** |
| raw successes | **0** |
| unique successes | **0** |
| `chain_input_verified` | true |

The probe deliberately undershoots: a boundary is evaluated at the last point at or below
1.5 GPU-h, so overshooting would evaluate the probe on more than its budget. The run stopped
with 63 s remaining against a 468 s fixed cost — no further chunk could fit. The miss is
recorded rather than hidden.

**Against ref2's `bon@1.5h = 2`:** at ref2's implied SpCas9 rate of 1.59%, 82 candidates
predicts `82 x 0.0159 = 1.30` successes, and `P(0) = e^-1.30 = 27.2%`. Zero is therefore
consistent with ref2's rate. It is **not** evidence of a deficit, and at n=1 it is not
evidence of agreement either. It is reported as measured.

**The switch decision is unaffected.** The threshold of 12 was fit on the ref2 replay and
does not transfer to this run's throughput scale — but 0 lies below every threshold in the
7–18 separation window, so the switch to beam search fires regardless of where in that
window the threshold sits. SpCas9 is robust to the non-transfer; Derf21 would not have been
(its probe would read roughly 11–22 on this scale against ref2's 46, straddling 12 by
chunk-count arithmetic alone).

---

## 5. Status and limits

**No baseline or hybrid cell completed.** Cells C2 and E were cancelled by Slurm when C1's
`afterok` dependency went unsatisfiable; cell D remains held. GPU-hours consumed: **7.29**
(Stage 0 0.58, Stage 1 attempt 1 4.38, calibration probe 0.70, C1 cluster-bug 0.18, C1
rerun 1.45).

Two blockers are open and documented in `data/defects.json` as D11 and D12:

- **D11 — variable binder length.** `nres` is `UniformInt(70, 150)` drawn per design, and
  persisted seed tensors are binder-only padded to each invocation's batch maximum
  (observed dims 139, 149, 150, 149, 124, 112), so they cannot be concatenated. Beyond the
  crash, warm-starting beam search requires a seed whose length matches the beam slot's; the
  probe produced 31 distinct lengths out of 81 possible, so roughly 2 of 5 slots would find
  a match. Resolving this requires a decision on pinning `nres`, which changes the design
  distribution relative to ref2.
- **D12 — JAX/AF2 OOM on an 80 GB A100.** No XLA memory variables are set, so JAX
  preallocates and intermittently fails to instantiate a CUDA graph while torch holds the
  flow-matching model. Stochastic: chunk 3 failed and chunk 4 at identical `nsamples`
  succeeded. Cost 1029 s for zero candidates, 20% of the probe budget. Fixing it will shift
  the cost constants, which must then be re-measured.

### Limits on the result reported here

1. **The success rate is measured on one target (Derf21) at n=80.** The agreement with
   ref2's implied 19.26% is a single comparison, not a validated correspondence.
2. **The cost constants are measured on two targets and differ between them** by a factor
   of two in the fixed term. Projections for other targets would need their own calibration.
3. **The ref2 implied rates are an inversion, not a reported quantity.** They assume ref2
   paid the same 25.806 s/candidate marginal. If ref2 ran on different hardware or with
   `analyze` enabled, the implied candidate counts shift and the rates with them.
4. **The SpCas9 probe is n=1 with zero successes.** It cannot resolve a 1–3 success gap, as
   anticipated before the run.
5. Cell C ran with `persist_final_state=True` and cell A without it; `persist_overhead_s`
   and `seed_persist_s` are carried on the cost axis and are **not** subtracted. Both
   hybrids were to be conditioned on a single shared probe draw and would inherit its luck —
   unresolvable at n=1.
6. **Derf21 was dropped** from the live run on the measured reachability finding above, not
   for convenience. It was the control arm (expected to stay with Best-of-N), not the
   contribution.
7. No HW14-specific specification exists. Success criteria were transcribed from
   `PROJECT_ref2.md:75-77` and `PROJECT_ref3.md:53-56`, which state them identically; the
   method rules came from a Teams message. See `rules.json`.

---

## Appendix — defect catalogue

Full records in `data/defects.json`. Twelve defects; `cost_gpu_h` is GPU time that produced
no usable curve point.

| id | defect | origin | GPU-h |
|---|---|---|---|
| D1 | `--gres=gpu:a100:1` does not pin VRAM; cell B OOM'd on a 40 GB node for all 23 chunks | edit | 1.37 |
| D2 | Calibration estimator structurally dead — both chunks used the same `n`, so `dn = 0` | edit | 0.00 |
| D3 | Chunks never resized; branches gated on the `None` left by D2 | edit | 0.00 |
| D4 | Cumulative cluster namespace collapsed — design ids are reused across invocations | edit | 0.00 |
| D5 | Clustering ignored the success filter; reported `cluster_count` was not the metric | edit | 0.00 |
| D6 | Fixed seed on every chunk — 64 rows held 11 distinct sequences | edit | 1.47 |
| D7 | Warm-start seed count incompatible with resized chunks (introduced by the D6 fix) | edit | 0.00 |
| D8 | Lineage key merged distinct designs across chunks (introduced by the D6 fix) | edit | 0.00 |
| D9 | `cluster()` staged files using a path as a filename (introduced by the D4 fix) | edit | 0.18 |
| D10 | `NameError` on `origins` (introduced by the D8 fix) | edit | 0.00 |
| D11 | Variable binder length; seed tensors cannot be concatenated | task property | 1.45 |
| D12 | JAX/AF2 OOM on an 80 GB A100 | environment | 0.29 |

*(D1–D8 were catalogued during the run; D9–D12 were found afterwards and extend the same
numbering.)*

### The pattern

**Ten of the twelve defects were introduced by editing existing code. None came from a file
written fresh.** The three files authored from scratch in this run —
`recompute_ledger.py`, `cluster_probe.py`, `calib_probe.py` — ran correctly on first
execution. D11 is a property of the task rather than a defect, and D12 is an environment
default.

The mechanism is consistent across all ten: **replacing a block leaves the rest of the
function still referring to what was removed.** D9 and D10 are the clearest cases — in both,
the correct form had already been written elsewhere in the same change set, and the edited
file was the one that kept the stale reference.

Three further observations:

- **Fixes introduce defects at a meaningful rate.** D7 and D8 were introduced by the D6 fix,
  D9 by the D4 fix, D10 by the D8 fix. Four of twelve are second-order.
- **`py_compile` cannot catch this class.** D10 is a `NameError` on a live code path and
  passes every static check. Runtime execution against representative data is the only
  check that finds it; after D10 this was made the standard before submission.
- **One defect masked another.** D8 was invisible while D6 was present: under a fixed seed,
  two chunks' `orig0` genuinely were the same design, so merging them was correct. The
  lineage key only became wrong once the data stopped repeating. A degenerate dataset can
  make an incorrect invariant look sound.

Of the 7.29 GPU-hours consumed, **4.76 are attributable to defects** and produced no usable
curve point.

---

## Files

| path | contents |
|---|---|
| `data/throughput_measurements.csv` | the four raw calibration points |
| `data/cost_constants.csv` | derived fixed/marginal per target, stage decomposition |
| `data/reachability.csv` | candidates and projected successes by boundary count |
| `data/ref2_implied_rates.csv` | ref2 unique successes inverted through the marginal |
| `data/c1_probe_ledger.csv` | C1 probe, one row per chunk boundary |
| `data/calibration_probe.json` | calibration probe raw output (job 12683253) |
| `data/calibration_clustering.json` | Foldseek clustering of the calibration candidates |
| `data/findings.json` | machine-readable summary of everything above |
| `data/defects.json` | full defect catalogue D1–D12 |
| `../../../ledgers/` | append-only per-chunk ledgers, including the defective runs |
| `../../../events/` | provenance: import hashes, env pin, smoke attestation, warm-start diff |
| `../../../rules.json` | scoring policy, citations, and recorded limits |

---

# Part 2: the offline analysis that produced the 1.5 h probe

The live run above existed to test a switch rule derived offline, with no
GPU time, from `analysis/ref2_curve_points.csv` (924 rows, 13 targets,
both arms time-resolved).

## Venkat's rule, and what I changed

His rule: run best-of-N for 4 GPU-h, count unique successes after
clustering; 16 or more stay on best-of-N, fewer switch to beam. The
probe's results stay on the curve.

I changed the probe length, not the logic. 4 GPU-h is longer than the
decision needs.

## Method

Replayed both policies over the recorded curves. `best_of_n_first_attempt`
excluded as a superseded rerun; each target compared at the horizon both
arms reached (~5.4 GPU-h). Betv1 returns zero from every method, so there
is no right answer there: 12 decided targets, not 13.

## Result

| probe | hard-target max | easy-target min | LOO threshold | LOO accuracy |
|---|---|---|---|---|
| 1.0 h | 4 | 10 | 7-9 | 12/12 |
| 1.5 h | 6 | 18 | 11-14 | 12/12 |
| 2.0 h | 6 | 23 | 14-18 | 12/12 |
| 4.0 h | 9 | 46 | 27-31 | 12/12 |

Thresholds are fit leave-one-out: calibrated on 11 targets, evaluated on
the held-out one, rotated. 1.0 h holds too, but with a margin of ~3
designs; 1.5 h (margin ~5) is the recommended operating point.

The 4 h row is worth noting: LOO puts the threshold at 27-31, not 16.
Venkat's 16 classifies correctly anyway because the gap there is wide,
but it was not calibrated.

## Does it beat best-of-N and beam search?

Identical to Venkat's rule on all 7 easy targets. The difference is
entirely on the 5 hard ones, where switching 2.5 h earlier hands beam
more budget:

| target | pure best-of-N | pure beam | Venkat (4 h, 16) | mine (1.5 h, 12) |
|---|---|---|---|---|
| CD45 | 5 | 9 | 4-8 | 6-9 |
| CbAgo (PAZ) | 0 | 1 | 0 | 1 |
| Claudin1 | 15 | 19 | 9-13 | 12-18 |
| HER2-AAV | 0 | 2 | 1 | 1 |
| SpCas9 | 12 | 18 | 7-14 | 15-17 |

Beats or matches on all 5, loses nowhere. But on hard targets both
hybrids still trail pure beam (Claudin1 19 vs 12-18, SpCas9 18 vs 15-17):
the probe is not free. A shorter probe shrinks that gap without removing
it, and pure beam is only the right choice if you already know the target
is hard, which is what the probe exists to find out.

## Why the ranges

On a switch the total is bracketed, not exact: cluster IDs in ref2 are
namespaced per cell, so the union of probe and post-switch clusters
cannot be computed from repo data. Low = `max(branch)`, high = sum.
Non-switch rows are exact. Totals across targets are omitted — IFNAR2
alone contributes 257 and would swamp a sum.

## Reproduce

    python3 replay.py        # per-target curve table
    python3 decide_early.py  # probe-length sweep
    python3 loo.py           # leave-one-out validation
    python3 policies.py      # per-target comparison + results_per_target.csv
