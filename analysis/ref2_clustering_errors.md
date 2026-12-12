# ref2 Clustering Verification Notes

**Run:** 2026-11-28-cplx-s55  
**Author:** Ritwik Mohan  
**Date:** 2026-12-08

## Method

All 14 `cluster_wd_*.tar.gz` files were copied from:
`/courses/ALY6980.202710/shared/agenticAI_run_Takeda_ref2_2026-11-27/scratch_files/work/`
and extracted on Explorer. Each folder was checked for 
Foldseek output in `draw0_out/`.

Result: 12 of 14 folders had output. Two did not.

## Findings

**bbf_14.best_of_n** (`cluster_wd_12216323`):
- `draw0_in/` contains 94 PDB files; `draw0_out/` is empty
- Job 12216323 failed with Foldseek SIGILL on node c3017 
  (Intel Xeon E5-2680 v2, no AVX2 support)
- Documented in RUN_REPORT.md section 4 item 15
- Successful retry in job 12216342; superseded by 
  `rerun.bbf_14.best_of_n` (98 clusters, per_cell.csv)

**crsas6.best_of_n** (`cluster_wd_12245666`):
- Only `success.tsv` present; no draw folders created
- `success.tsv` contains 1 line — a partial write, not 
  1 successful design
- Job crashed at `cluster_and_record.py` line 58 on 
  ambiguous binder chain (chains A and B both length 145)
- Documented in RUN_REPORT.md section 4 item 23
- Successful retry in job 12245717: 81 successes, 
  61 clusters

## Conclusion

Both failures are documented in RUN_REPORT.md section 4 
(items 15, 22, 23). The physical state of the cluster 
working directories is consistent with what the run 
report describes. No discrepancies found.