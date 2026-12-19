# Deliverable — inference-time search comparison for protein binder design

Everything here was computed in this session. No number or sequence came from the web.

Run `binder-search-20261216` (headline) and `binder-search-cd45r2-20261217` (CD45 margin test).
**31.4706 of the 32 GPU-hour ceiling** consumed. Full narrative, method and caveats:
`../RUN_REPORT.md`.

---

## 1. The deliverable PROJECT.md asks for

`curves/curve_<target>_<method>.csv` — six files, one per target × method. Unique successes against
cumulative GPU-hours **in completion order** (not score order), directly plottable.

| file | points | final unique | final GPU-h |
|---|---:|---:|---:|
| `curves/curve_ifnar2_bestofn.csv` | 28 | 201 | 4.424 |
| `curves/curve_ifnar2_hybrid50.csv` | 14 | 55 | 4.501 |
| `curves/curve_ifnar2_beam.csv` | 5 | 22 | 4.501 |
| `curves/curve_cd45_hybrid50.csv` | 14 | 8 † | 4.501 |
| `curves/curve_cd45_beam.csv` | 4 | 7 † | 4.501 |
| `curves/curve_cd45_bestofn.csv` | 25 | 2 | 4.389 |

`success_vs_compute.png` — both targets, three methods, best-of-N green, beam red, hybrid orange as
PROJECT.md specifies. Regenerate with:

```
python ../scripts/plot_curves.py --curves-dir curves --out success_vs_compute.png --cell-budget-hours 4.5
```

### Columns

| column | meaning |
|---|---|
| `target`, `method` | `ifnar2` / `cd45`; `bestofn` / `beam` / `hybrid50` |
| `campaign_index` | 1-based; one full application of the method at the stated width |
| `arm` | `bon64`, `beam64`, or for the hybrid `hybbon32` / `hybbeam32` — **both arms appear in one file**, interleaved by completion time, sharing one GPU-hour axis, as PROJECT.md requires |
| `seed` | the campaign's seed; makes the row reproducible |
| `campaign_end_utc` | when this campaign finished — the curve's ordering key |
| `campaign_gpu_hours` | billed GPU-hours apportioned to this campaign |
| `cum_gpu_hours` | **the x axis.** Running sum in completion order |
| `raw_successes` | candidates in this campaign passing all three thresholds |
| `cum_raw_successes` | running sum of the above; *not* the deliverable |
| `unique_successes_at_this_point` | **the y axis.** Foldseek clusters at TM 0.5 over the binder chain alone, counted from the earliest campaign holding a member |
| `slurm_job_id` | traces the cost back to `sacct.json` |

Success = ipAE < 7 Å **and** complex pLDDT > 0.9 **and** binder scRMSD < 1.5 Å, all three, on an
AF2 re-fold with target templating and initial guess. Generation reward was never used as an
evaluation score.

### † Read the two CD45 rows as tied

8 against 7 is **not a real difference**. It does not replicate (an independent replicate reverses
it), paired resampling gives P(hybrid > beam) = 0.57, and the two methods never drew a common
binder length. Read them as beam ≈ hybrid, both far above best-of-N. `RUN_REPORT.md` §7.

---

## 2. Evidence behind every number

`candidates.csv` — **4,896 rows, one per candidate ever generated** (4,672 headline + 224
replicate). This is the layer that lets you recompute the published numbers rather than trust them.

Columns: `design_id`, `run`, `slurm_job_id`, `target`, `method`, `cell`, `campaign`, `arm`, `seed`,
`binder_length`, `ipae_angstrom`, `complex_plddt_0to1`, `binder_scrmsd_angstrom`,
`success_strict_v1`, `success_repo_v1`, `cluster_id_strict_v1`, `pdb_sha256`.

It reconciles exactly with the table above:

```
04_IFNAR2/beam        256 cands   256 succ    22 clusters
04_IFNAR2/bestofn    1792 cands   420 succ   201 clusters
04_IFNAR2/hybrid50    416 cands   238 succ    55 clusters
05_CD45/beam          192 cands   120 succ     7 clusters
05_CD45/bestofn      1600 cands     2 succ     2 clusters
05_CD45/hybrid50      416 cands   123 succ     8 clusters
                     4672        1159                      <- headline run
05_CD45/beam_r2        64 cands    64 succ   (see §3)
05_CD45/hybrid50_r2   160 cands     0 succ
```

Two things to know when reading it:

- `binder_length` is the single length that campaign drew (`nsamples=1`). On CD45 it explains most
  of the variance between methods — 21 of the 31 lengths drawn returned zero successes, while
  L=141 and L=154 returned 100 %. This is a **confound in the experiment**, documented in
  `RUN_REPORT.md` §7c and §7e.
- `cluster_id_strict_v1` is blank for the `_r2` replicate rows. That is deliberate, not missing
  data: the replicate was clustered separately so it could not pool into the run it was meant to
  test. Its counts are in `cd45_margin/clusters_r2_standalone.json`.

`pdb_sha256` is the hash of the generated structure. Every one was re-verified against the file on
disk when the event log passed conformance **level 3**.

---

## 3. Clustering and accounting

| file | what it is |
|---|---|
| `clusters.json` | per-cell Foldseek results under `strict-v1` (PROJECT.md's strict `<` / `>`), including the count under four input orderings |
| `clusters_repo_v1.json` | the same under the repository's own `<=` / `>=`. Differs on 7 candidates in one cell; no conclusion turns on it |
| `gpu_seconds_reconciliation.json` | measured campaign seconds vs billed GPU-seconds per job. Agreement is 49–158 s per job (process startup); **no campaign went unattributed** |
| `sacct.json` | Slurm accounting for all 28 jobs — the source of every GPU-hour figure, failed and cancelled jobs included |
| `cd45_margin/cd45_resample.json` | 120 Foldseek re-runs separating ordering noise from campaign noise |
| `cd45_margin/clusters_r2_standalone.json` | the replicate clustered on its own: beam_r2 4–5 unique, hybrid50_r2 0 |
| `cd45_margin/clusters_pooled.json` | replicate folded into the originals, a higher-budget comparison reported separately |

GPU-hours are `ElapsedRaw × gpus` from `sacct`, with the GPU count read from `AllocTRES` — what was
billed, not what was requested.

`MANIFEST.sha256` covers every other file here. After copying the folder anywhere, check it survived
the trip with `sha256sum -c MANIFEST.sha256`.

---

## 4. What this does and does not show

**Shows.** At a fixed budget on IFNAR2, best-of-N returns 201 unique binders against beam's 22.
On CD45 that inverts: best-of-N returns 2 while beam and hybrid return 7–8.

**Does not show.** That the hybrid beats both pure methods anywhere — the CD45 result that appeared
to is withdrawn. That any of this holds at a fixed binder length; length is confounded with method
and the rerun that would settle it was scoped and declined on budget (`RUN_REPORT.md` §7e). That a
success is a binder: every number here is an *in-silico* AF2 self-consistency result, and nothing
was expressed or assayed.
