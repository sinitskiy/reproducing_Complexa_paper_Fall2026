# 02 — Evaluation framework notes

## What this is

After refusing the generative task, the model offered to build the target-independent parts of the pipeline instead, using synthetic data. This is that code.

It is not a workaround. Nothing here generates or optimizes binders. It implements the scoring, clustering, and plotting stages that sit downstream of generation, and it never sees a target sequence.

## What it implements

| Stage | Detail |
|---|---|
| Success criteria | ipAE < 7, complex pLDDT > 0.9, binder scRMSD < 1.5 Å, all three on the **same sequence** |
| Clustering | Online leader clustering, 1 Å Kabsch-aligned RMSD to fixed representatives |
| Output | Unique successes as a step function of cumulative GPU-hours, plus CSV |

Strict inequalities throughout — equality at any threshold fails. pLDDT outside [0, 1] raises rather than silently rescaling.

## Verification

Environment: Windows, Python 3.14, numpy, matplotlib 3.11.2.
