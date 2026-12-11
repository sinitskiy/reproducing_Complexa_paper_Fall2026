# ref2 Independent Clustering Verification

**Run:** 2026-11-28-cplx-s55  
**Author:** Ritwik Mohan  
**Date:** 2026-12-11

## Method

Reran Foldseek clustering independently on two cells using 
the same parameters as the AI:

```
foldseek easy-cluster <dir> <out> <tmp> 
    --alignment-type 1 --cov-mode 0 
    --min-seq-id 0.0 --tmscore-threshold 0.5
```

Foldseek version used: da3e12287 (from mmseqs.com/foldseek).
AI used version: 37b79243 (same build channel).

## Results

| Cell | AI clusters | Independent | Match |
|---|---|---|---|
| bbf_14.best_of_n | 64 | 64 | ✅ |
| claudin1.beam_search | 19 | 19 | ✅ |

## Note on version sensitivity

The GitHub release version (427df8a6) produced 55 clusters 
for bbf_14.best_of_n instead of 64 — different from both 
the AI and the mmseqs.com build. Cluster counts are 
sensitive to Foldseek version. The AI's results are 
reproducible with the mmseqs.com build.

## Conclusion

AI clustering results verified correct for both cells checked.