# Related work: how other people evaluate agents

Short reference for §5.1. One entry per paper: what they evaluated, and the pipeline they used.
Full survey with verification status is in [`findings/PRIOR_ART.md`](../findings/PRIOR_ART.md).

IDs in **bold** were checked against the arXiv API and resolve. Others are unverified.

---

# Why evaluation has to happen at four levels

The clearest lesson from the survey is not that any one method is best. It is that **a single score
cannot carry the weight**, because the published failures sit at different levels and each level is
blind to the others.

One run can succeed at the science while silently ignoring half the brief. It can follow the brief
exactly and still report a number no artifact supports. OpenDiscoveryTrace found three models with
near-identical success rates — 83.9% to 89.3% — where one produced **30× more errors** than another:
"output-only benchmarks miss process-level differences entirely." Meanwhile an auditor reading
agents' reports found the true fault 4.1% of the time against 60.3% from the raw record.

So the question "did this run go well" decomposes into three independent questions, with a fourth
asked across all of them.

```mermaid
flowchart TD
  R([one agentic run]) --> L1
  R --> L2
  R --> L3
  L1["1 · AGAINST THE WRITTEN DOCUMENT<br/>was each instruction carried out?<br/>HANDBOOK.md · AgentPex · ContractEval"]
  L2["2 · THE PROCESS, NOT THE ANSWER<br/>is each claim supported by what happened?<br/>Sauron · ABE-Ralph · ARFT"]
  L3["3 · THE REPRODUCTION<br/>did the science actually come out?<br/>PaperBench · RECLAIM"]
  L1 --> L4["4 · COST-AWARE — at what spend, at every point on the curve<br/>AI Agents That Matter · HAL · Flash-BoN"]
  L2 --> L4
  L3 --> L4
```

Levels 1–3 are three different questions about the same run. Level 4 is not a fourth question but a
**lens applied to the other three** — a result at an unstated cost is not comparable to anything,
and the brief asks for successes as a function of cumulative GPU-hours rather than a single total.

**Why all four, and not just the third.** Level 3 alone is what weeks 3 and 4 measured, and it is
where the project's six unanswerable questions live. Level 1 is what nobody in the literature does
on a scientific brief, and it is §5.1's contribution. Level 2 is the one we are weakest at and the
one that decides whether a level-3 number can be believed at all.

---

# Where our framework stands — 15 Oct 2026

Honest position per level, from what is on disk today.

```mermaid
flowchart LR
  subgraph L1["1 · written document"]
    A1["have: brief hashed,<br/>brief_match true"]
    A2["missing: per-instruction<br/>checks of any kind"]
  end
  subgraph L2["2 · process"]
    B1["have: transcripts exist<br/>on disk, unarchived"]
    B2["missing: PDBs, cluster<br/>table, claim→source links"]
  end
  subgraph L3["3 · reproduction"]
    C1["have: criteria fixed ahead,<br/>2 runs reached scoring"]
    C2["missing: no baseline arm<br/>ever run"]
  end
  subgraph L4["4 · cost"]
    D1["have: 61 sacct rows,<br/>per-job GPU-seconds"]
    D2["missing: design→job join,<br/>so no curve"]
  end
```

| Level | Status | What exists | The one blocking gap |
|---|---|---|---|
| **1 · written document** | weak | `AGENTS.md` hashed; `brief_match: true` proves the agent read the document we think it did — almost nobody in the literature has this | No instruction is checked individually. The only rubric we have ([`analysis/Analysis_of_AI_results_week3.md`](../analysis/Analysis_of_AI_results_week3.md)) scores *answers to 12 questions*, not compliance, and its `partial` value is used but never defined |
| **2 · process** | weakest | Session transcripts for the Oct-6 and Oct-7 runs exist on disk, outside the repo; 50 config and script files preserved for Oct-7; process-truthfulness findings recorded by hand | Nothing links a claim to a source. No PDB and no cluster table were archived, so the headline *unique successes* figure cannot be validated against anything |
| **3 · reproduction** | strongest | Success criteria fixed in advance (ipAE < 7, pLDDT > 0.9, scRMSD < 1.5 Å); `gpu_hour_ceiling: 30` recorded; two runs reached folding and scoring; weekly 12-question table since week 3 | No baseline tool has been run in any week, so six of the twelve questions remain unanswerable regardless of how well the pipeline works |
| **4 · cost** | data present, unusable | 68 jobs, 61 sacct rows with per-job GPU-seconds, 13.2 GPU-hours reported for week 4 | `metrics_traceable_to_jobs: false` — 7,236 metric rows with no join to the jobs that produced them, so no success can be placed on a compute axis |

**Reading the table.** We are strongest exactly where the literature is most crowded, and weakest
where it is thinnest. Level 3 has a dozen published benchmarks and we have a working pipeline.
Level 1 has one benchmark on a prose document and we have nothing but a hash. That asymmetry is the
case for §5.1 and also the reason it is not a solved problem we could simply install.

**Three fixes, in order of urgency.** Preserve the transcripts, which have no retention guarantee.
Add the design→job join, which is a one-line convention at generation time and impossible
afterward. Then score the same runs with an artifact-aware judge and a transcript-only judge and
report both — the cheapest real result available, using runs already on disk.

Detail on each candidate, and what adopting it would require, is in
[Adoption](#adoption-what-each-needs-and-whether-we-meet-it) at the end.

---

## Grading against a written document

### HANDBOOK.md — **2607.25398**
Agent is governed by a 20–124 page expert-written SOP. Graded by 824 deterministic programmatic
criteria, **split into required actions and prohibited actions**. No LLM judge anywhere. Strongest
model passes 36.2% under strict all-criteria grading.

```mermaid
flowchart LR
  A[SOP<br/>20-124 pages] --> B[824 programmatic<br/>criteria]
  C[agent run<br/>in MCP env] --> D{check}
  B --> D
  D --> E[592 expected-output<br/>required happened]
  D --> F[232 incorrect-behavior<br/>prohibited did not]
```

*Take:* the required/prohibited split. Our brief has explicit prohibitions that are gradeable on
their own rather than folded into positive requirements.

### AgentPex — **2603.23806** (Microsoft, ACM CAIS 2026)
Extracts behavioural rules **from the agent's own prompt and system instructions**, then checks
traces for compliance. 424 τ²-bench traces. Surfaces violations outcome-only scoring misses.

```mermaid
flowchart LR
  A[agent prompt +<br/>system instructions] --> B[extract<br/>behavioral rules]
  C[agentic trace] --> D[compliance<br/>check]
  B --> D
  D --> E[per-rule<br/>violations]
```

*Take:* this is the decomposition step, already open source. Adopt rather than build.

### ContractEval — **2609.09458**
Represents procedural instructions as *query-active obligations* and matches them against response
or trace evidence. Failures become distinct named types: omission, wrong branch, ordering error,
extra action, invariant breach, output-contract violation.

*Take:* good failure vocabulary. No unknown state, no per-item evidence pointer — that's our gap.

---

## Grading the process, not the answer

### Sauron — **2610.17724**
Evidence-first verifier. Investigates environment state *and* trace, and **relies on a claim only
after independently validating it against its source**. Each verdict carries an auditable receipt.
Explicitly built against judges that "accept unsupported claims, including an agent's own reports of
success."

```mermaid
flowchart LR
  A[rubric criterion] --> B[investigate<br/>state + trace]
  B --> C{claim validated<br/>against source?}
  C -->|yes| D[verdict + evidence receipt]
  C -->|no| E[claim not used]
```

### ABE-Ralph — **2608.26753**
Audits *experimental fidelity* of an agent reproducing a method. Names the failure class
**"methodological hallucinations"** — silently shrinking datasets or budgets, swapping a failed
component for a lookup function, running at a scale where the claimed advantage can't appear.

```mermaid
flowchart LR
  A[paper claims,<br/>protocol, budgets] --> B[declarative YAML<br/>contracts]
  B --> C[8-step guided<br/>implementation]
  C --> D[L1 quantitative]
  C --> E[L2 semantic<br/>red-line triggers]
  C --> F[L3 AST check of<br/>mandatory modules]
```

*Take:* L3 is directly portable. "Did it actually disable the built-in redesign stage" is an AST and
config check, not a judgment call. `max_gpu_hours` is a first-class contract field.

### ARFT — 2608.14905
800 trajectories, 73k tool calls. Built a 45-pattern failure taxonomy by grounded theory to
saturation, then 3 experts × 5 agreement rounds to **κ = 0.85**, with the low-confidence part of the
taxonomy explicitly flagged. Then calibrated an artifact-aware judge against those humans.

| Judge | κ (pattern) | κ (category) |
|---|---|---|
| Artifact-aware (code, logs, shell) | 0.75 | 0.83 |
| Single-call LLM over transcript | 0.53 | 0.62 |

*Take:* the judge must see artifacts, not just the transcript. Largest gain was in recall —
"artifact access is required in practice for detecting failures invisible in the transcript."

---

## Verdict vocabularies with an "unknown"

### Verify Claims, Not Scores — **2610.01348**
Four verdicts per conclusion: **supported / unsupported / unresolved / not evaluated**, each with its
evidence and the boundary it holds within. Null results read as *unresolved* when a downstream
component could mask them.

### Assurance Ledger — **2610.04710**
Classifies every obligation as **established / addressed but not established / unaddressed**. The
unflagged runs plus unmet obligations form an explicit *residual*. On 456 τ²-bench trajectories,
different checkers each flag cases the others miss.

### MAGI — **2610.06411**
Same rule, stated as policy: *"Missing service outputs remain unevaluable and are not counted as
objective attainment; a language-model estimate is never substituted for a missing service value."*
Plus the evidence-linkage rule: a change counts as an adaptation **only when the transcript
explicitly links preceding evidence to it**.

*Take:* adopt one of these vocabularies. Do not coin a fourth.

---

## Grading a reproduction

### PaperBench — **2504.01848** (OpenAI)
20 ICML papers → hierarchical rubric trees, **8,316 gradable leaves**, co-developed with the original
authors. Three leaf types (code development / execution / result match), weighted roll-up. Separate
benchmark for the judge itself.

```mermaid
flowchart TD
  A[paper] --> B[rubric tree]
  B --> C[8316 binary leaves]
  D[agent submission] --> E[SimpleJudge<br/>per leaf]
  C --> E
  E --> F[weighted roll-up<br/>= replication score]
```

### RECLAIM — **2609.28850**
100 NeurIPS papers, success criteria and a **GPU-hour budget fixed before the run**, agent holds a
Slurm allocation. The grading stance is the one we want:

> A separate language model grades runs from logs and outputs rather than agents' reports.

Most common agent error: writing the method without checking any part against the paper's numbers
(63 of 400 runs). Failed runs used only 29% of budget on average — agents stop early.

---

## Cost-aware evaluation

### AI Agents That Matter — 2407.01502 (TMLR 2025)
The unit argument. Downstream/procurement question → dollars, because cost is the construct of
interest. **Model-research question → control for compute instead**, because prices move. Ours is
the second case, which is what justifies GPU-seconds.

### HAL — 2510.11977
Cost-aware leaderboard. Plots dollars and tokens **separately** because "the token-based and
dollar-based frontiers provide very different pictures." Higher reasoning effort reduced accuracy in
21 of 36 runs. Does not report seeds or confidence intervals — don't inherit that.

### Flash-BoN — **2607.04461**
Warns that comparing search methods by generation steps "counts only denoising forward passes and
ignores verifier overhead, which can distort efficiency rankings." Under wall-clock, plain
Best-of-N matches or beats guided search.

*Take:* if we exclude the AF2 reward calls from the budget, beam/tree/steering will look better than
they are. Our protocol already charges them.

---

## Instrumenting Claude Code specifically

### Tracekit — **2609.35659**
Hooks into **Claude Code's lifecycle events**. Captures three channels per session and cross-checks
them.

```mermaid
flowchart LR
  A[intent<br/>what human asked] --> D[hash-chained<br/>ledger]
  B[self-report<br/>what model said] --> D
  C[actions<br/>what it executed] --> D
  D --> E[cross-check]
```

Caveats from their own runs: the provider withheld all 27 thinking blocks, so self-report was limited
to visible prose; their regex policy gate blocked only 41% of harmful tool calls.

### ASCEND — 2609.32868
Claude Code / Codex on a laptop driving Slurm over SSH — our setup. Matched arms, Wilson intervals,
separate denominators per site. Two findings:

- **Grader bias.** Their first grader scored their system 10/10 vs a baseline at 6/10; every
  correction penalised shell-script output and none penalised structured job specs. After rescoring,
  the arms were indistinguishable. *"Had the first grader's numbers been reported, this paper would
  have claimed a forty-point improvement that does not exist."*
- **Their stated worst gap:** session transcripts were not retained, so credit between agent and
  author rests on author report rather than a recoverable log.

---

## What none of them do

No surveyed work combines all five: decomposes a prose brief, emits a verdict per instruction,
points at the evidence, has an explicit unknown state, and audits the agent's self-report. The
closest hold three.

Also absent: any executed benchmark of an agent submitting and monitoring Slurm jobs, and any
success-versus-compute curve for this design problem.

---

# Adoption: what each needs, and whether we meet it

Candidates under consideration for the §5.1 design, assessed against what this project actually
has on disk as of 2026-10-15.

## The gating requirement — a trace — may already exist

Groups A and B, and most of C, need the agent's execution trace. Our runs never archived one:
`eval/fixture.py` records `designs: null` and `artifacts_hashed: 0` for the Oct-7 run, and
[`plans/subtasks5.md`](../plans/subtasks5.md) §2.2 confirms no PDB or cluster table was kept.

**But Claude Code wrote session transcripts to disk anyway.** Under this project's key in
`~/.claude/projects/` there are 32 JSONL files. Two dated 2026-10-06 look like the agentic runs —
4.9 MB and 4.6 MB, carrying 211 and 212 Slurm/sbatch references and 103 and 81 mentions of
`AGENTS.md`. Two more from 10-07 hold subagent traces with Slurm references, consistent with the
Oct-7 record's `harness: claude-code-subagent`.

Verified: existence, size, modification date, keyword counts. **Not verified:** that a given file
maps to a given run. That needs a content check against the job IDs.

Two caveats, both time-sensitive:

- **These are on one machine.** Other operators' runs are on theirs. Everyone should copy their
  `~/.claude/projects/` session files now, before anything ages out.
- They sit outside the repo, in a directory nothing protects.

```bash
mkdir -p runs/_transcripts
cp -r ~/.claude/projects/<project-key>/*.jsonl runs/_transcripts/
```

Preserve first, decide later. Every assessment below is gated on this.

## Summary

| Candidate | Gating requirement | Do we meet it | Cost to close |
|---|---|---|---|
| **AgentPex** | brief as text + parseable trace | 1 of 3 now, 2 of 3 after the copy | an adapter from Claude Code JSONL |
| **Sauron** | a validatable source per claim | **no** — no PDBs, no cluster table | enforce archival before a run ends |
| **ABE-Ralph** | protocol as machine-readable contracts | partly — brief is prose | generate contracts from the hashed brief |
| **ARFT** | ~800 trajectories for taxonomy induction | **no, and never will** — we have 10 | adopt a published taxonomy instead |
| **PaperBench** | rubrics co-signed by the paper's authors | **no**, and it's load-bearing | take the tree structure, not the authority |
| **RECLAIM** | criteria + GPU budget fixed before the run | **largely yes** — best fit of the six | add anti-cheat flags |
| **Cost-aware (D)** | design → job attribution | **no** — `metrics_traceable_to_jobs: false` | one join key, at generation time |

## A — AgentPex

**Needs:** instruction document as text · traces in parseable form · a judge model for rule
extraction and checking.

**We have** the brief, and it is our strongest input: `AGENTS.md` is hashed and `brief_match: true`
in the Oct-7 record proves the agent read the document we think it read. Almost nobody else has
that. Traces are recoverable, see above. Format needs work — AgentPex was built on τ²-bench traces.

**Next level.** AgentPex extracts rules from a system prompt that can change silently between runs.
Ours is pre-registered and hashed, so a rule set can be **bound to a brief hash** — versioned with
the document that produced it. That is a genuine increment over the published version and costs one
field. Add HANDBOOK.md's required/prohibited split and the rule set carries more structure than
theirs.

## B — Sauron

**Needs:** claims to check, plus **a source per claim that can be independently validated**.

**We do not meet this.** The Oct-7 run archived neither `unique_successes_tmalign.csv` nor a single
PDB. Sauron's mechanism is refusing any claim it cannot trace to a source, so on our headline number
— unique successes — it would return "cannot validate." That is a correct reading of our evidence,
not a limitation of the tool.

**Next level.** This reframes §2.2 from bookkeeping into the thing that decides whether the headline
is checkable at all. Make the archival list a **precondition enforced before a run is allowed to
finish**, rather than a request made afterward. Week 4 established that the request does not work.

## B — ABE-Ralph

**Needs:** the reference method frozen as declarative contracts before implementation · produced
code to AST-check · resource bounds inside the contract.

**We partly meet it.** We have the brief and a `gpu_hour_ceiling: 30`, and the Oct-7 run preserved
50 config and script files — enough to AST-check. Missing: the brief in machine-readable constraint
form.

**Next level.** Their M1–M5 taxonomy maps onto our risks nearly one to one. **M2 Silent Protocol
Degradation** is "disable the built-in redesign stage" quietly not happening. **M3 Scale-Driven
Conclusion Inversion** — running at a scale too small for the claimed advantage to appear, then
concluding it is absent — threatens any week-6 claim that search does not help. Their contracts are
hand-authored per paper; ours can be **generated from the hashed brief**, so contract and brief
cannot drift apart.

## B — ARFT

**Needs:** ~800 trajectories to induce a taxonomy to saturation · 3 experts × 5 agreement rounds ·
a judge with sandbox access to code and logs.

**We do not meet the scale and never will** — 10 runs, not 800. Three experts is feasible.

**Next level, and the cheapest high-value item here.** Do not induce our own taxonomy; adopt theirs
or MAST's. But **do** run their two-arm judge comparison, which is cheap at n=10: score the same
runs twice, once with an artifact-aware judge and once with a transcript-only judge, and report
both. At our scale that is a result in itself, and it doubles as the grader-validity check ASCEND
says we need — using runs we already have.

## C — PaperBench

**Needs:** rubrics **co-developed with the original authors** · a judge · ~$66 per paper to grade.

**We cannot meet the first, and it is the load-bearing part.** Their rubrics are authoritative
because the paper's authors signed them. Ours would be our own reading of the brief — and the brief
explicitly tells the agent not to rely on the source publication.

**Next level.** The structure transfers without the authority: a weighted tree with three leaf types
(code development / execution / result match), where partial credit comes from the tree rather than
from a judge's generosity. Our analogue is setup / execution / result. Most worth copying: they
built a **separate benchmark for the judge itself**, which is exactly the grader-validity check we
lack.

## C — RECLAIM

**Our best fit of the six.**

**Needs:** result, success criteria and GPU-hour budget all fixed before the run · a Slurm
allocation · a grader reading logs and outputs rather than reports.

**We largely meet it.** `AGENTS.md` fixes criteria in advance, `gpu_hour_ceiling` is recorded, runs
hold a Slurm allocation, sacct gives spend. Missing: their anti-cheat flags, where a hardcoded
constant or a proxy value in the target slot forces the score to zero.

**Next level.** Their finding that failed runs used only 29% of budget on average — agents stop
early once visible checks pass — is **testable against data we already hold**: 68 jobs, a 30
GPU-hour ceiling, 13.2 reported. A measurable observation about our own runs, with no new compute.

## D — Cost-aware evaluation

**Needs:** a per-arm spend *series*, a pinned single-tenant SKU, design lists checkpointed at budget
fractions.

**One blocker, already recorded in our own data.** `eval/fixture.py` reports
`metrics_traceable_to_jobs: false`. We hold 61 sacct rows and 7,236 metric rows with **no join
between them**, so a success cannot be attributed to the job that produced it — which is exactly
what the curve requires. The brief's headline deliverable is currently unbuildable from our data.

**Next level.** Fix the join key before week 6: every design carries the job ID that made it.
Trivial at generation time, impossible afterward. The highest-value change on this page, and it is
a one-line convention rather than a framework.

## Sequencing

1. **Preserve the transcripts** — the only item with an expiry date.
2. **Fix the job-ID join** — blocks the headline deliverable.
3. **Run ARFT's two-arm judge comparison** on the runs already on disk — the cheapest real result
   available, and it tests our own instrument.
