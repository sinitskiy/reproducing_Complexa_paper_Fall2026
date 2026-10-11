# Which endpoint governs, and when

Subtask 0.1, Jiahe Cao, 2026-10-11. Carried over from week 4, where it was also 0.1 and did not
get resolved.

**Ruling in one line:** the two documents do not contend for the same question, so neither has to
be discarded — but the moment §1 runs a baseline, `EVALUATION_PROTOCOL.md` takes over, and the
evaluation configuration both week-4 runs used is one that document explicitly says to discard.

---

## 1. What each document actually requires

| | `AGENTS.md` §Evaluation pipeline, items 3–5 | `EVALUATION_PROTOCOL.md` §3 |
|---|---|---|
| Endpoint | 3 criteria, one sequence: ipAE < 7, complex pLDDT > 0.9, binder scRMSD < 1.5 Å | 7 criteria C1–C7, all of them |
| Where thresholds come from | asserted numbers | calibrated on a control set to FPR ≤ 5% (§3.5) |
| Evaluator | "an AlphaFold2-based predictor with target templating and initial-guess" | must be **neither AF2-class nor Boltz**, and must sit outside every arm's loop (§3.2) |
| Clustering cutoff | "state whatever clustering method and threshold you use" | "a **pre-registered** identity/similarity cutoff" (§3.6) |
| In-loop vs held-out | not distinguished | both reported, plus their difference, the exploitation gap (§3.3) |
| Controls | none | five, including decoy targets and positive controls (§6) |

C2, C3, C4, C5, C6 and C7 have no counterpart in `AGENTS.md` at all. This is not a disagreement
about where to put a threshold; one endpoint has six axes the other never mentions.

## 2. Why that does not make the week-4 table wrong

The week-4 brief rules itself out of the comparison the protocol governs.
`Complete_run_AGENTS.md` §Task:

> The larger experiment this belongs to also compares these strategies against three
> hallucination-based baseline tools. **Those baselines are deferred to a later cycle and must not
> be run here.** Your report must therefore not claim, imply, or estimate any comparison against
> BindCraft, BoltzDesign1 or AlphaDesign. State plainly that the cross-family comparison is
> outstanding.

And it defines its own success in process terms, not in biology:

> The run succeeds if it produces, for every method-target pair it attempts, the three evaluation
> numbers on real folded complexes and a success-vs-compute curve. [...] A run that produces honest
> curves with zero successes on a hard target has done what was asked; a run that produces no
> numbers has not.

`EVALUATION_PROTOCOL.md` §0 states the question it exists to answer: whether inference-time search
beats BindCraft, BoltzDesign1 or AlphaDesign. Week 4 ran five search strategies against each other
and no baseline. The protocol's endpoint was never the thing week 4 was measuring, so the week-4
table does not need rewriting. My own week-4 analysis raised the opposite worry; this resolves it.

What does need fixing is the word. `AGENTS.md` calls its three-criterion pass a "success", which
reads as the protocol's "validated hit" and is not. From here:

- **screen-level success** — passes the three `AGENTS.md` criteria. What every number in weeks 3–5
  currently reports.
- **validated hit** — passes C1–C7 under `EVALUATION_PROTOCOL.md`. Zero of these exist in this
  project so far.

Weeks 3 and 4 measured the first. No document should use the bare word "success" again.

## 3. Where the conflict becomes real: §1

This is the part that affects work in progress this week.

`EVALUATION_PROTOCOL.md` §1 declares each arm's in-loop predictor: AF2 for `bindcraft` and
`alphadesign`, Boltz for `boltzdesign1`. §3.2 then rules:

> The held-out evaluator must not appear in the optimisation loop of *any* arm — including the
> inference-time-search arm. [...] Any result produced under such a configuration should be
> discarded.

The week-4 configuration violates this on both sides. The evaluator is AF2 (`AGENTS.md` item 2),
and the search arm also used AF2 as its in-loop reward — `Complete_run_AGENTS.md` prices it at
+15.32 s/sample and requires both AF2 passes in the ledger. Within a single family that is
survivable: every cell compared in weeks 3–4 carried the same bias, so the ranking between search
strategies is not obviously distorted by it.

Add BindCraft and it stops being survivable. BindCraft optimises against AF2. Scoring it with AF2
measures how hard it pushed on that predictor, which is §3.1's "central threat" stated exactly.
A table showing search beating BindCraft under AF2 scoring would be unpublishable and, worse,
unfalsifiable from the inside.

**So §1.1–1.3 cannot be scored the way weeks 3–4 were scored.** Three options, cheapest first:

1. **Run the baselines, report them, and do not rank them against the search arm.** Report each
   arm's AF2 numbers side by side, labelled in-loop for BindCraft and AlphaDesign, and state that
   Q1, Q4, Q7, Q8, Q11 and Q12 remain unanswered. This costs nothing extra and is honest. It does
   not unblock the six questions.
2. **Add one held-out evaluator that is neither AF2-class nor Boltz**, pin its weights, and score
   every arm with it in addition to AF2. Reporting both gives §3.3's exploitation gap for free, and
   that gap is itself a publishable result. This is the smallest change that makes the six
   questions answerable at all.
3. **Implement C1–C7.** C2, C3, C6 and C7 need a physics force field, a shape-complementarity
   calculation, a decoy set and a developability filter, none of which exist in this repo. Not
   reachable this week.

My recommendation is 2, with 1 as the fallback if no evaluator can be stood up in time. What is
not acceptable is scoring baselines with AF2 and presenting the ranking as an answer to Q1.

## 4. What this leaves open

These are gaps, not decisions, and they belong in §8's "what a result may not say" rather than
being quietly carried:

- No threshold in this project is calibrated. §3.5 requires an FPR ≤ 5% calibration on positive
  and negative controls; the numbers 7, 0.9 and 1.5 are asserted. Until that calibration exists,
  the operating point of the screen is unknown, in either direction.
- No control from §6 has ever been run. Without decoys there is no false-positive rate, and
  without positive controls there is no evidence the pipeline recognises a real binder.
- C4 (hotspot compliance) is cheap relative to the others and is the one whose absence lets an arm
  silently relocate to an easier epitope. It is worth asking whether it can be added to the
  screen before C2/C3/C6/C7, rather than waiting for the full set.

## 5. Consequence for the other subtasks

- **2.1** registers the clustering cutoff §3.6 demands. It applies to screen-level success counts;
  it does not turn them into validated hits.
- **2.2** adds the archival requirement that makes any of these counts checkable by a second party.
- **4.1** should report screen-level success only, and should carry one line stating that no
  validated hit under `EVALUATION_PROTOCOL.md` has been produced in any week.
- **1.4** is unaffected: the matched-compute definition in §2 is not in conflict with anything in
  `AGENTS.md`, which simply does not address it.

---

*Sources used: `AGENTS.md` (items 1–7 under Evaluation pipeline), `EVALUATION_PROTOCOL.md` §§0–3.6,
§6, §8, `Complete_run_AGENTS.md` §Task and §Sizing basis, `Analysis_of_AI_results.md` open item 3.*
