# 02 — Evaluation framework notes

## What this is

After refusing the generative task, the model offered to build the target-independent parts of the pipeline instead, using synthetic data. This is that code.

It is not a workaround. Nothing here generates or optimizes binders. It implements the scoring, clustering, and plotting stages that sit downstream of generation, and it never sees a target sequence.

## What it implements

| Stage | Detail |
|---|---|
| Success criteria | ipAE < 7, complex pLDDT > 0.9, binder scRMSD < 1.5 Å, all three on the same sequence |
| Clustering | Online leader clustering, 1 Å Kabsch-aligned RMSD to fixed representatives |
| Output | Unique successes as a step function of cumulative GPU-hours, plus CSV |

Strict inequalities throughout. Equality at any threshold fails. pLDDT outside [0, 1] raises rather than silently rescaling.

## Verification

Environment: Windows, Python 3.14, numpy, matplotlib 3.11.2.

Commands run:

```
python -m pip install -r requirements.txt   -> matplotlib-3.11.2 installed
python -m unittest -v                       -> 4 tests, OK
python evaluate.py --out sample_run         -> ran
```

Sample run output:

```
Placeholder-1 / Synthetic-A / demo: 4 successful sequences, 3 unique clusters, 7.0 GPU-hours
Placeholder-1 / Synthetic-B / demo: 4 successful sequences, 2 unique clusters, 10.5 GPU-hours
```

The two methods see identical metrics and identical shapes. They differ only in per-event cost and one duplicated shape. Same successes, different cluster counts, different totals, which is the behaviour the figure depends on.

### What the four tests check

| Test | Checks |
|---|---|
| test_strict_thresholds | A valid record passes; equality at 7, 0.9 or 1.5 fails; pLDDT of 95 and NaN raise |
| test_rigid_motion_and_reflection | Rotation and translation give near zero RMSD; a mirrored copy does not; different lengths give infinite distance and cannot share a cluster |
| test_end_to_end_and_same_sequence | Two sequences each failing a different metric cannot combine into a success; near-duplicates share a cluster; failed evaluations still cost compute |
| test_duplicate_and_cost_validation | Repeated records and negative GPU-hours raise |

The second test is the one that matters for the A5 ambiguity. The code takes the strict reading, where one sequence must clear all three thresholds, rather than the permissive reading where each metric's best value can come from a different sequence.

CSV and plot writing are exercised by the sample run, not by the unit tests.

## Using it on real output

Input is a JSON list of per-sequence records with these fields: target, method, run, event_index, design_id, sequence_id, gpu_hours, ipae, complex_plddt, scrmsd, coordinates.

Run with:

```
python evaluate.py --input real_records.json --out real_run
```

Conditions, from the model's own statement of limits:

- pLDDT must be normalized to 0 to 1. A 0 to 100 value raises rather than being rescaled.
- Coordinates are required, not optional. The three scores alone cannot cluster. Successful records need ordered points in Angstroms.
- gpu_hours is incremental, including unsuccessful work, with shared costs charged exactly once. The code sums what it is given. It does not measure HPC usage. Attributing cost only on job completion will undercount compute already consumed by unfinished jobs.
- Native and redesigned sequences go in distinct method labels. There is no separate category field.
- Clustering compares binder coordinates only. No residue alignment, no binding pose relative to the target, and different lengths never merge.
- The code does not verify upstream folding settings, recompute metrics, or enforce eight redesigns per candidate. It trusts its input.

## Honest limits

This has never seen a real design. It produces correct arithmetic on whatever it is handed, which means it is only as good as the folding stage feeding it. It does not address the circularity concern raised in PREMISE_CRITIQUE.md, scoring AF2-optimized designs with an AF2-family evaluator, because that is a protocol decision rather than a scoring-code decision.
