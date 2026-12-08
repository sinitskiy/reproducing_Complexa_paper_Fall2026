# Errors in ref2 Clustering Results

**Run:** 2026-11-28-cplx-s55  
**Analyzed by:** Ritwik Mohan  
**Date:** 2026-12-08

## Error 1: bbf_14.best_of_n clustering job failed repeatedly

**Job ID:** 12216323  
**Label:** CPU cluster wave 1 (bbf_14 x4)  
**Stage:** admin (failed before Foldseek ran)  
**Elapsed:** 5 seconds  
**Start:** 2026-11-28T10:30:37  
**End:** 2026-11-28T10:30:42  

**Observation:** `draw0_in/` contains 94 PDB files ready for 
clustering. `draw0_out/` and `draw0_tmp/` exist but are 
completely empty. The job was retried by the operator across 
multiple days (Nov 28 – Dec 4) and failed every time with 
the same 5-second elapsed time in the admin stage.

**Impact:** No clustering output for bbf_14.best_of_n — 
cluster representatives are missing for this cell.

---

## Error 2: crsas6.best_of_n clustering never attempted

**Job ID:** 12245666  

**Observation:** `success.tsv` contains only 1 successful 
design. No `draw0_in`, `draw0_out` or `draw0_tmp` folders 
were created. Clustering was never attempted.

**Likely cause:** Only 1 successful design — below the 
minimum threshold to run Foldseek clustering (need at least 
2 structures to cluster).

**Impact:** No clustering output for crsas6.best_of_n.