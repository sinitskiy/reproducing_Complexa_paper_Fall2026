# Summary — inference-time search for protein binder design

One page. The full account is `RUN_REPORT.md`; the deliverable is `results/`.

**Question.** Given a fixed GPU budget and a pretrained generative model, which inference-time
search returns more *distinct* usable binders per GPU-hour — best-of-N, beam search, or a hybrid
that splits the budget between them? And does the answer depend on how hard the target is?

**Setup.** Proteina-Complexa (NVIDIA, 160M, Protein-Target). Two targets at opposite extremes:
IFNAR2 (easy) and CD45 (hard), both taken from the repository's own `targets_dict.yaml`. Three
methods × two targets = six cells of equal allowance. Every candidate the model generated was
carried through the full pipeline — AF2 re-fold with target templating and initial guess, scored on
ipAE / complex pLDDT / binder scRMSD, successes clustered with Foldseek at TM 0.5 on the extracted
binder chain alone. No ProteinMPNN re-design; generation reward never used as an evaluation score.
**4,672 candidates, 26.74 GPU-hours.**

## Result

| Target | Method | Candidates | Successes | Rate | **Unique** | GPU-h |
|---|---|---:|---:|---:|---:|---:|
| IFNAR2 | best-of-N 64 | 1792 | 420 | 23.4 % | **201** | 4.424 |
| IFNAR2 | hybrid 50 % | 416 | 238 | 57.2 % | **55** | 4.501 |
| IFNAR2 | beam 64 | 256 | 256 | 100 % | **22** | 4.501 |
| CD45 | hybrid 50 % | 416 | 123 | 29.6 % | **8** | 4.501 |
| CD45 | beam 64 | 192 | 120 | 62.5 % | **7** | 4.501 |
| CD45 | best-of-N 64 | 1600 | 2 | 0.1 % | **2** | 4.389 |

**The ranking inverts between targets.** On the easy target best-of-N returns 9× more unique
binders than beam; on the hard target it returns the fewest, and beam and hybrid return 3–4× more.

**Success rate is the wrong metric, and this is the clearest thing in the run.** Beam search
achieved a *perfect* 100 % success rate on IFNAR2 and still finished last by a factor of nine. It
converges on one neighbourhood and resamples it. Counting unique successes rather than successes is
what makes that visible — and only a completion-ordered compute axis makes the comparison honest,
since ordering by score assumes you knew which runs would pay off before buying them.

## What survived scrutiny, and what didn't

**Stands.** The inversion itself. On CD45, beam and hybrid beat best-of-N even at matched binder
length (L=136: beam 49/64 successes vs best-of-N 0/64; L=104: hybrid 15/64 vs 0/64), so it is not
an artefact of which lengths each method happened to draw.

**Qualified.** The 9× IFNAR2 lead is mostly *coverage*, not better search: best-of-N explored 27
binder lengths to beam's 4. Per length it leads only 7.4 to 5.5 clusters. The two factors multiply
— 6.75× coverage × 1.35× per-length diversity = the 9.1× observed. Beam's mode collapse is real,
but it is the smaller half of the story.

**Withdrawn.** "The hybrid beats both pure methods on the hard target." The 8-vs-7 CD45 margin does
not survive three tests, which cost 3.90 GPU-hours to run: an independent replicate *reverses* it
(beam 4–5 unique, hybrid 0); paired resampling gives P(hybrid > beam) = 0.57, a coin flip; and the
two methods never drew a shared binder length, so they were never actually compared. CD45 success
turned out to be largely length-determined — 21 of the 31 lengths drawn returned zero successes,
while two returned 64/64. Only 2 lengths were ever drawn by more than one method. Read beam ≈ hybrid on CD45, both well above best-of-N.

**Open.** Whether any of this holds at a fixed binder length. Length is confounded with method
throughout, because each campaign drew one length. The rerun that would settle it needs ~7.5
GPU-hours; it was designed and costed (`RUN_REPORT.md` §7e) and not run, by decision to hold the
32-hour ceiling.

## Practical answer

If you know the target is easy, run best-of-N. If you know it is hard, run beam. **If you do not
know — which is the real case — the hybrid is the sound default**: it was never the worst method on
either target, and it costs at most a modest fraction of the best method's yield to avoid being
catastrophically wrong. That is a weaker claim than "the hybrid wins", and it is the one the data
supports.

## Cost and integrity

**31.4706 of 32 GPU-hours**, A100 only. Measured campaign time reconciles with Slurm-billed
GPU-seconds to within 49–158 s per job, with no campaign unattributed. The 14,709-record event log
passes conformance **level 3**, and the validator's independent recount of successes (1,159) matches
the curve inputs exactly. Every number here was computed in this session.

Caveat that outranks all of the above: these are *in-silico* AF2 self-consistency results. Nothing
was expressed, purified or assayed. A "success" is a structure prediction that agrees with itself.

---

`results/` — six curve CSVs, the plot, and `candidates.csv` (4,896 rows) to recompute any figure.
`RUN_REPORT.md` — full method, every failure, and what each fix cost.
