# Evaluation Protocol: Inference-Time Search vs. Hallucination Baselines for Protein Binder Design

**Status:** Design specification. **No experiment has been run.** No results appear in this document.
**Date:** 2026-09-27

---

## 0. The question, stated testably

> Under a matched end-to-end compute budget, does inference-time search over a pretrained
> generative binder model produce more validated binder designs than BindCraft, BoltzDesign1,
> or AlphaDesign, across 19 targets?

Two words carry all the difficulty: **"matched"** and **"validated."** Almost every way of
operationalising them naively produces a comparison that is biased toward whichever method you
happen to be promoting. Sections 2 and 3 are dedicated to making them non-gameable. The rest of
the design follows from those two choices.

This protocol is written to be **pre-registered**: every threshold, budget checkpoint and
hyperparameter is fixed and committed before the first design is generated. Nothing below may be
changed after seeing outcomes; deviations get logged as amendments with timestamps.

---

## 1. Methods under comparison

| Arm | Family | Optimisation target (declared, not inferred) |
|---|---|---|
| `search` | Inference-time search over pretrained generative model | generative prior + search verifier |
| `bindcraft` | Gradient hallucination | AF2-Multimer |
| `boltzdesign1` | Structure-predictor inversion | Boltz |
| `alphadesign` | Non-gradient / evolutionary hallucination | AF2-class predictor |

Each arm must **declare its in-loop predictors in writing before runs begin**. This declaration is
what Section 3 keys off. An arm that quietly queries a predictor it did not declare invalidates
its own results — so the harness logs every model invocation and the declaration is checked
against the log, not taken on trust.

---

## 2. Matched compute: definition

### 2.1 What is measured

**Unit: GPU-seconds on one pinned GPU SKU, single-tenant, one arm at a time.**

The budget is charged **end-to-end**. Everything an arm does to turn a target into its final
proposed design list counts:

- backbone/complex generation
- inverse folding / sequence design
- **every in-loop verifier or predictor call**
- internal filtering, ranking, reranking
- restarts, retries, and failed trajectories
- any per-target adaptation the arm performs

### 2.2 What is *not* charged

Only three things, and each is excluded because it is **shared identically** across arms:

1. **Held-out evaluation** (Section 3) — charged to the benchmark, not to any arm.
2. **One-time setup** — weight downloads, environment build, container pull.
3. **Target preprocessing** — MSAs, template search, structure cleanup, computed **once per
   target and reused by every arm** from a shared read-only cache.

Sharing (3) matters: if each arm computed its own MSAs, an arm that happens to use a cheaper MSA
path would look better for a reason that has nothing to do with binder design quality.

### 2.3 Why in-loop verifier calls must be charged

This is the most common way a compute comparison silently breaks.

Inference-time search spends most of its budget calling a verifier — that is the entire mechanism.
Hallucination methods spend most of their budget on forward/backward passes through a structure
predictor. If you charge "generation" but not "verification," you have defined the accounting rule
so that the search arm's primary cost is invisible. The comparison then measures the accounting
rule, not the methods.

So: **a model forward pass costs the same whoever makes it and whatever it is called.**

### 2.4 Budget is a curve, not a point

Arms differ in fixed startup cost and in how they scale. A single budget point can be chosen —
deliberately or accidentally — to favour any arm. Therefore:

- Run each arm to a **maximum budget** `B_max` per target, checkpointing its design list at
  **pre-registered fractions** of `B_max`: `{1/16, 1/8, 1/4, 1/2, 1}`.
- The primary result is a **success-vs-budget curve** per target and per arm.
- Comparisons are read off at every checkpoint. An arm "wins" only if it leads across the
  budget range, not at one hand-picked value.
- `B_max` is set per difficulty stratum (Section 5), identical across arms within a stratum,
  and fixed before runs.

### 2.5 Hardware discipline

Same GPU SKU, driver, container, and single-tenancy for every arm. No arm may run concurrently
with another on the same device. Clock/thermal state logged. Any arm that cannot run on the pinned
SKU (e.g. insufficient VRAM) is reported as such rather than silently given different hardware.

---

## 3. Validated design: definition

### 3.1 The central threat

Every arm here optimises against a learned structure predictor. Hallucination methods are known to
produce sequences that score superbly under the predictor they optimised and markedly worse under
any other. A "success rate" computed with a predictor that sits inside some arm's optimisation
loop therefore measures **adversarial exploitation of that predictor**, not binder quality — and it
rewards whichever arm optimised that predictor hardest.

### 3.2 Hard separation rule

> **The held-out evaluator must not appear in the optimisation loop of *any* arm — including the
> inference-time-search arm.**

Given the declarations in Section 1 (AF2 for `bindcraft`/`alphadesign`, Boltz for `boltzdesign1`),
the held-out evaluator must be **neither AF2-class nor Boltz**, and the `search` arm's verifier must
be chosen so that it is not the evaluator either.

This constraint binds hardest on the arm under test. If the search arm's verifier were the
evaluator, the benchmark would be measuring self-consistency and would be guaranteed to favour it.
Any result produced under such a configuration should be discarded. Stating this in advance is the
point of pre-registration.

The evaluator's weights and version are **pinned and frozen before any run**.

### 3.3 The exploitation gap is a reported result

For every arm, report both:

- **in-loop score** — under that arm's own declared predictor
- **held-out score** — under the frozen evaluator

and their difference, the **exploitation gap**. A large gap means the arm is producing
predictor artifacts. This is diagnostic and belongs in the results, not in a footnote.

### 3.4 Primary endpoint: conjunctive "validated hit"

No single confidence number is trustworthy, because any single number is exactly what some arm
optimised. A design counts as a **validated hit** only if it passes **all** of the following, which
are deliberately drawn from *independent* evidence families. Fooling one learned model is
achievable; simultaneously satisfying an unrelated learned model, a physics energy function, and
hard geometric constraints is a substantially higher bar.

| # | Axis | Criterion | Why it is not redundant |
|---|---|---|---|
| C1 | Held-out learned confidence | interface confidence + interface predicted error, frozen evaluator | independent model family |
| C2 | Interface geometry | buried surface area within calibrated range; shape complementarity above threshold | pure geometry, no learned model |
| C3 | Physics energetics | interface ΔG and ΔG-per-buried-area below threshold | force field, not ML |
| C4 | Epitope compliance | interface contacts the **specified hotspot set** (Section 4.3) | answers "bound the right place" |
| C5 | Monomer plausibility | binder predicted **alone** is confidently folded and agrees with its bound conformation | rejects designs that only exist in complex |
| C6 | Specificity | does not score as a hit against decoy targets (Section 6) | rejects promiscuous/sticky designs |
| C7 | Developability | no extreme hydrophobic patch, no aggregation-prone composition, no unpaired cysteines | rejects degenerate sticky solutions |

C4 and C5 deserve emphasis because they are routinely omitted. Without **C4**, an arm can quietly
relocate to an easier epitope and still be scored a success — which makes the hotspot constraint
decorative. Without **C5**, an arm can propose a binder that is only structured when glued to its
target, which is not a usable molecule.

### 3.5 Thresholds are calibrated, not asserted

Inheriting magic numbers for confidence cutoffs is how benchmarks acquire hidden bias. Instead,
**every threshold in C1–C3 is calibrated before any design is generated**, on a control set:

- **Positives:** experimentally determined complexes, spanning the same interface-size and
  fold-class range as the 19 targets, held out from consideration otherwise.
- **Negatives:** (a) non-cognate pairings of those same chains, (b) scrambled-sequence binders,
  (c) decoy targets from Section 6.

Thresholds are set to a **pre-registered false-positive rate on the negative control set** (target:
**FPR ≤ 5%** for the conjunctive endpoint). This makes the endpoint's stringency an empirical,
stated property rather than a number someone liked. The calibration set, its FPR curve, and the
resulting thresholds are frozen and published with the protocol.

### 3.6 Counting: unique hits, not raw hits

Arms differ enormously in how much they duplicate themselves. Raw hit counts reward mode collapse.

- Cluster validated hits by **sequence identity** and by **structural similarity** of the binder.
- The reported quantity is **unique validated hits** = number of clusters, at a pre-registered
  identity/similarity cutoff.
- Additionally report cluster-size distribution and hits' novelty against known natural binders for
  the same target, so that "rediscovered a known binder" is visible rather than counted as a win.

---

## 4. Targets

### 4.1 The 19

`BBF-14`, `Betv1`, `CbAgo (PAZ)`, `CD45`, `Claudin1`, `CrSAS6`, `Derf21`, `Derf7`, `HER2-AAV`,
`IFNAR2`, `PD-1`, `SpCas9`, `BHRF1`, `IL7RA`, `PD-L1`, `SARS-CoV-2 RBD`, `TrkA`, `VEGFA`, `Insulin`.

### 4.2 Curation (to be executed; nothing fabricated here)

Structures, chain IDs, construct boundaries and hotspot residues are **not yet resolved** and are
deliberately left unfilled. They will be curated from primary structural data, and each entry will
record: source structure and chain, resolved construct range, any modelled gaps, glycosylation and
membrane context, oligomeric state, and the provenance of the chosen epitope. I am not filling in
identifiers from memory — a wrong identifier would silently redefine the experiment.

Curation rules fixed now:

- **Identical inputs for every arm.** Same structure file, same chain, same construct boundaries,
  same hotspot set. Distributed as one immutable per-target bundle with a checksum.
- **One epitope per target**, fixed in advance. Multiple epitopes are separate benchmark entries,
  never a free choice made by an arm.
- **Binder length range** fixed per target and identical across arms — length is a strong
  confounder, since longer binders trivially bury more surface.
- Targets requiring context an arm cannot represent (membrane, glycan, large assembly) are flagged
  as such; an arm that cannot represent it is reported as a structural limitation, not a failure.

### 4.3 Hotspot compliance (criterion C4)

The hotspot set is part of the target bundle. C4 requires that a pre-registered minimum fraction of
the designed interface contacts lie within the specified epitope. This is what makes the constraint
real.

---

## 5. Difficulty stratification, fixed in advance

Aggregate success across 19 heterogeneous targets is dominated by the easy ones and is unstable.
Each target is assigned to a stratum **before any runs**, from target properties only — never from
observed outcomes:

- **Stratum A (well-precedented soluble domains):** convex/groove epitopes on stable soluble
  domains with abundant precedent.
- **Stratum B (moderate):** smaller or flatter epitopes, weaker precedent, moderate flexibility.
- **Stratum C (hard by construction):** minimal exposed surface (e.g. a tight-junction membrane
  protein's short extracellular loops), heavy glycosylation, very large multi-domain targets, small
  flexible disulfide-rich hormones.

Stratum assignment and the reasoning for each target are committed with the protocol. `B_max`
is set per stratum. Results are reported **per target** and **per stratum**; a single pooled number
across all 19 is reported only as a secondary summary, never as the headline.

---

## 6. Controls

These are not optional garnish — without them the primary endpoint has no interpretable scale.

1. **Decoy targets (false-positive rate).** Run every arm, at identical budget, against targets the
   designs should *not* bind. A pipeline that yields "hits" on decoys at a meaningful rate has an
   endpoint that does not mean what it claims. Also used for C6 and for threshold calibration.
2. **Scrambled hotspots.** Same target, randomised epitope. Success here indicates the arm is
   ignoring the constraint.
3. **Positive control complexes.** Known binder/target pairs pushed through the *evaluation*
   pipeline to confirm it recognises real binders (endpoint sensitivity).
4. **Random/naive baseline.** Sequences from a trivial generator through the identical evaluation
   path, establishing the floor.
5. **Budget-zero control.** Each arm's unoptimised first samples, isolating how much the search or
   hallucination actually contributes over the prior.

Controls 1 and 3 together convert the endpoint from an arbitrary cutoff into a measurement with a
known operating point.

---

## 7. Statistics

Success is a **rare binary event**, so the analysis is built for that, and power with 19 targets is
genuinely limited — this is stated up front rather than discovered afterwards.

- **Replication:** each (arm, target) run with `n` pre-registered independent seeds. Seeds are
  the unit of variance; a single run per cell cannot support any claim.
- **Primary comparison:** paired by target — each baseline against `search` on the same target,
  same budget checkpoint. Paired **Wilcoxon signed-rank** over the 19 targets on unique validated
  hits, plus a **sign test** as a distribution-free fallback.
- **Effect size:** report the paired per-target difference with bootstrap CIs, not just a p-value.
  Also report the number of targets won/tied/lost — with 19 targets this is often more informative
  than any test statistic.
- **Multiplicity:** three baseline comparisons × five budget checkpoints. Primary endpoint is fixed
  as `search` vs each baseline at a **single pre-registered primary checkpoint**; all others are
  explicitly secondary, with Holm correction within the primary family.
- **Per-target uncertainty:** exact (Clopper–Pearson) intervals on per-target success proportions.
- **Pre-registered power statement:** with 19 paired targets, a sign test detects a consistent
  advantage only if it holds on roughly 14+ targets. The study is therefore powered to detect
  *broad, consistent* superiority, and **not** powered to resolve small differences or
  target-specific effects. Any observed small difference must be reported as inconclusive.

---

## 8. What a result may and may not say

A finding that `search` leads the baselines under this protocol supports:

> "Under matched end-to-end compute, on these 19 targets, inference-time search produced more
> unique designs passing a held-out, control-calibrated in-silico filter."

It does **not** support claims about experimental binding affinity, expression, stability, or
developability. Every endpoint here is computational. In-silico binder metrics are known to
correlate imperfectly with wet-lab success, so the protocol's output is a **prioritisation signal
and a methods comparison**, not a prediction of experimental outcome. Experimental validation is a
separate study with a separate design.

Negative and inconclusive outcomes are reported with the same prominence as positive ones. Per-arm
failure modes — crashes, OOM, timeouts, targets an arm cannot represent — are reported explicitly
rather than dropped, since silently dropping failures inflates the surviving arm's apparent rate.

---

## 9. Execution requirements

This protocol is hardware-independent by design, but executing it is not. Realistically it needs a
multi-GPU CUDA cluster: four arms × 19 targets × multiple seeds × five budget checkpoints, where
each individual hallucination trajectory is itself many forward/backward passes through a structure
predictor. BindCraft alone documents a CUDA requirement and a ≥32 GB GPU-memory recommendation, and
its own guidance is that hundreds to thousands of trajectories per target may be needed.

The environment this specification was written in — an Apple Silicon laptop, 16 GB unified memory,
no CUDA device, 24 GB free disk — cannot execute any arm of it.
