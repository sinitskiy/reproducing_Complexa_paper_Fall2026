# Can This Comparison Be Made Fair? A Critique of the Premise

**Scope:** an assessment of the question *"can inference-time search over a pretrained generative
model outperform BindCraft, BoltzDesign1 and AlphaDesign under a matched compute budget, across 19
targets?"* — written before committing compute, and independent of any published protocol.

**No experiment has been run.** Nothing here reports results.

**Bottom line:** the study is worth doing, but **not as stated**. Three of the threats below are not
fixable by careful execution — they make the headline claim *unidentifiable*, meaning no amount of
rigorous running produces evidence for the sentence being claimed. They are fixable by **reframing
the claim and adding ablations**. The remaining threats are manageable with discipline.

---

## Part I — Threats that break the claim as stated

### T1. Matched *inference* compute hides the asymmetry that most plausibly explains the result

**The problem.** Compute-matching treats compute as one scalar that each method converts into
quality at some rate. But the four arms do not start from the same place.

The search arm is built on a model **pretrained specifically for binder generation**. The three
baselines are built on models pretrained for **structure prediction** — AF2, Boltz — and then
inverted into designers. Matching *inference* compute holds constant the small, late budget and
says nothing about the large, earlier one. Worse, the pretraining asymmetry is not merely unequal
in magnitude; it is unequal in *kind*: one arm's prior was fit to the actual task.

**Why this is fatal rather than annoying.** Suppose the search arm wins at every budget checkpoint.
At least four distinct hypotheses explain that equally well:

1. inference-time search is a better optimisation strategy than hallucination;
2. a binder-specific generative prior beats a repurposed structure predictor, and the search is
   incidental;
3. the prior alone is sufficient and the search contributes little;
4. this particular implementation is better engineered than these particular baselines.

The proposed experiment cannot distinguish them. The claim "inference-time search outperforms
hallucination" is therefore **not identifiable** from the design — it is a statement about
*algorithms* being tested with an experiment that can only compare *systems*.

**Fix — three ablations, without which the claim should not be made:**

- **A1 (search, no special prior):** run the same inference-time search over the predictors the
  baselines use. Isolates the search strategy from the prior.
- **A2 (prior, no search):** sample the generative prior at budget ≈ 0. Isolates how much the
  search adds over the prior.
- **A3 (hallucination, same prior):** initialise a hallucination baseline from the generative
  prior's samples. Tests whether the prior's benefit transfers to the competing strategy.

A1 and A2 are the minimum. With them, "search helps" and "the prior helps" become separately
measurable. Without them, the study measures which *pipeline* is better today — a legitimate and
useful engineering result, but it must be *worded* as that.

---

### T2. Every endpoint is a learned structure predictor, and so is every method

**The problem.** Hallucination *is* adversarial optimisation against a structure predictor's
confidence. Inference-time search *is* adversarial optimisation against a verifier. All four arms
are, by construction, machines for producing inputs that score well under learned structure models.
Scoring the output with a learned structure model is circular.

Holding out the evaluator (as the protocol does) helps, but it is weaker than it looks: AF2-class
models, Boltz-class models and their successors are trained on substantially the **same PDB
distribution**, share architectural motifs, and share inductive biases. Their errors are
**correlated**, so "passes an independent predictor" is a softer constraint than the word
"independent" suggests. Cross-predictor agreement raises the bar; it does not make the bar
physical.

**The perverse interaction with compute-matching.** An arm that spends its matched budget
predominantly on *verifier queries* is spending that budget specifically on the quantity being
measured. Compute-matching can therefore **amplify** exploitation asymmetry rather than neutralise
it: give every arm the same GPU-seconds, and the arm whose mechanism is "query the scorer many
times" converts budget into measured score most directly. This is not hypothetical — it is the
mechanism of search.

**Fix.** Keep the held-out evaluator and the exploitation gap, but stop treating the in-silico
endpoint as ground truth. Add the non-learned axes (interface geometry, physics energetics,
monomer plausibility, specificity against decoys) as **conjunctive** requirements, since a sequence
must then satisfy several unrelated evidence families at once. Report the decoy-target
false-positive rate as a headline number: it is the only thing that tells a reader what a "hit"
is worth.

---

### T3. In-silico success is a proxy of unestablished validity for the decision anyone cares about

**The problem.** The question users actually have is "which tool gets me a real binder per unit of
my budget." The benchmark answers "which tool produces more designs passing a computational
filter." These come apart. De novo binder campaigns routinely find that only a small fraction of
in-silico successes bind experimentally, and — critically — **the ranking of methods by in-silico
hit count need not match their ranking by experimental hit rate**, because different methods fail
in different ways and the filter is blind to some of those ways.

A method producing many designs that sit just past the threshold can beat a method producing few
excellent ones on hit *count*, while losing badly on the thing that matters.

**Fix.** Two changes:

- **Define the endpoint at the decision point.** Not "total unique hits" but "quality of the
  top-*k* designs a user would actually carry forward," for a small pre-registered *k* matching a
  realistic synthesis batch. This is the quantity with decision relevance, and it penalises
  threshold-skimming.
- **State the proxy's status explicitly.** Any conclusion is "under this computational filter,"
  full stop. A strong claim about method superiority requires a wet-lab arm; that is a separate
  study, and this one should be described as generating hypotheses for it rather than settling the
  question.

---

## Part II — Threats that are manageable, but only with deliberate effort

### T4. Comparing a method family against three engineered tools is a category error

"Inference-time search over a pretrained generative model" is a *family* with many free choices
(verifier, search operator, budget allocation, acceptance rule). BindCraft, BoltzDesign1 and
AlphaDesign are *specific pipelines* with years of accumulated heuristics, internal filters and
restart logic.

This asymmetry cuts in a predictable direction: the proponent's arm gets explored; the baselines
get run once at defaults. This is the standard under-tuned-baseline failure, and in ML benchmarking
it reliably manufactures margins that evaporate under independent replication.

There is also an endpoint mismatch. Each baseline ships its **own** acceptance criteria. Impose a
uniform external criterion and you run the tools outside their designed operating point, where
their internal filters are miscalibrated. Use each tool's own criteria and you are counting
incommensurable things.

**Mitigation:** run baselines at author-recommended settings for the target class; give every arm
the same tuning allowance and **charge tuning to the budget**; report both under the uniform
external endpoint *and* under each tool's native acceptance criteria; and where feasible have
baselines configured by someone without a stake in the outcome.

### T5. Nineteen heterogeneous targets support only coarse conclusions

Success is a rare binary event with large per-target variance, and these targets are not
exchangeable draws from any population — a four-pass tight-junction membrane protein, a 51-residue
disulfide-rich hormone and a well-precedented immune-checkpoint ectodomain are not three samples of
one experiment.

Consequences: a paired test over 19 targets detects only **large, consistent** effects (roughly, a
win on 14+ targets); pooled success rates are dominated by the easy stratum; and nothing supports
generalisation beyond these 19.

**Mitigation:** per-target and per-stratum reporting as primary, pooled numbers as secondary only;
pre-registered difficulty strata; multiple seeds as the unit of variance; a power statement written
*before* running, so an underpowered null is not later spun as equivalence.

### T6. Train/test contamination is likely and mostly unmeasured

Several of the 19 — PD-L1, PD-1, SARS-CoV-2 RBD, VEGFA, IFNAR2 — are among the most structurally
characterised targets in existence, with many deposited complexes. A generative model pretrained on
PDB multimers has very likely seen binders to these exact targets, or close homologs. The baselines
inherit a subtler version of the same exposure through their structure predictors.

Undetected, this lets partial memorisation be scored as design success — and it will not be evenly
distributed across arms, since the arm with a binder-specific prior has the most direct exposure.

**Mitigation:** report, for every hit, its novelty against known binders for that target and
against the arm's training distribution where that is knowable; stratify results by target
precedent; treat high-precedent targets as a separate stratum from the start.

### T7. Target selection is a convenience set with visible skew

The 19 lean toward immunology, allergens and well-studied ectodomains. If any part of the set was
chosen with knowledge of where a method performs well, the comparison is selection-biased. Even
absent that, the set's composition determines the answer: shift the mix toward Stratum C and the
ranking may invert.

**Mitigation:** fix and publish the target list and the selection rationale before runs; report
per-stratum results so a reader can reweight; state plainly that conclusions are conditional on
this mix.

### T8. "Compute-matched" may not be the practitioner's constraint

GPU hours are cheap next to protein synthesis and characterisation. For most users the binding
constraint is how many constructs they can order, not how many GPU-seconds they can spend. A
benchmark organised entirely around matched GPU-compute is answering a question about *algorithmic
efficiency* — legitimate and scientifically interesting — that is not the question about
*practical utility*.

These are different studies. Matched-compute answers "which algorithm converts compute into quality
faster." Matched-design-count answers "given that I will order *k* constructs, whose *k* should I
order." **Report both axes**; do not let a win on one be read as a win on the other.

---

## Part III — What this study can honestly deliver

Rewritten so that it is supported by the design (with the T1 ablations included):

> On 19 targets, under an end-to-end compute budget matched across arms and a held-out,
> control-calibrated in-silico endpoint, we compare inference-time search over a pretrained
> generative binder model against three hallucination pipelines, and we separate the contribution
> of the pretrained prior from the contribution of the search.

That is a real, publishable, decision-relevant result. What it does **not** deliver, and should not
be written as delivering:

- that the winning method produces binders that bind — no experimental arm exists;
- that inference-time search beats hallucination *as an idea* — unless A1/A2 are run;
- that the ranking generalises beyond these 19 targets and this target mix;
- that small or target-specific differences are real — the design cannot resolve them.

**Recommended sequence.** Run the ablations and controls on a **small pilot stratum first**
(a handful of targets spanning easy/hard), confirm the endpoint's false-positive rate on decoys
is acceptable, and only then spend the full budget. If the decoy false-positive rate is high, the
endpoint is not measuring binder quality and the full 19-target run would produce a precise number
with no meaning — the most expensive possible way to learn nothing.

---

## Appendix — Threat summary

| # | Threat | Severity | Fixable by execution? |
|---|---|---|---|
| T1 | Pretraining asymmetry confounds prior vs. search | **Fatal to claim** | No — needs ablations A1/A2 |
| T2 | All arms and the endpoint are learned structure predictors | **Fatal to claim** | No — needs reframing + non-learned axes |
| T3 | In-silico proxy validity unestablished for the real decision | **Fatal to claim** | No — needs wet-lab arm or narrowed wording |
| T4 | Method family vs. three engineered tools; baseline tuning | High | Partly — tuning discipline, dual endpoints |
| T5 | 19 heterogeneous targets, rare binary events | Moderate | Yes — stratify, replicate, power statement |
| T6 | Train/test contamination on high-precedent targets | High | Partly — novelty analysis, precedent strata |
| T7 | Convenience target set, selection skew | Moderate | Yes — pre-register list, per-stratum reporting |
| T8 | Compute-matching may be the wrong practical axis | Moderate | Yes — report both axes |
