very briefly: the folder with your results, a description of your hybrid method, and whether it worked better than best-of-N and beam search or not.


## Ritwik Mohan - hybrid 50% beam

Results: `ritwik_50pct_beam/`

**Method.** Best-of-N with N=32 run alongside beam search with 32 beams on the same target, both arms' candidates pooled into one set before evaluation and clustered in a single Foldseek run. Total sampling budget equals either pure method (32+32 = 64), so all three are compared at equal compute. Targets: IFNAR2 (easy) and CD45 (hard), 4.5 GPU-h per cell, 31.47 of the 32 GPU-h ceiling, 4,672 candidates.

**Did it work better? No.** The ranking inverts between targets - best-of-N wins 9x on IFNAR2 (201 vs 22 unique), while beam and hybrid beat it 3-4x on CD45 (8 and 7 vs 2). The hybrid never beats both pure methods anywhere. The CD45 hybrid-over-beam margin (8 vs 7) looked like it did, but it does not replicate and is withdrawn: a fresh replicate reverses the ordering, resampling gives P(hybrid > beam) = 0.57, and the two methods never drew the same binder length. What stands is that the hybrid is never the worst method on either target - insurance against choosing wrong, not an improvement.

**Caveat affecting any run of this design.** With `nsamples=1`, binder length is confounded with method, since campaign cost decides how many lengths a method can afford to try. On CD45, 21 of 31 lengths drawn returned zero successes while two returned 64/64. Best-of-N's IFNAR2 lead decomposes into 6.75x length coverage and only 1.35x per-length diversity.

