# Week 4 Plan

**Week 3 outcome this is built on:** six runs, zero scores. Every failure was environment,
hardware, quota or policy — never search strategy. The plan is ordered to reach the first real
score as early as possible.

---

## 0. Before Monday

### 0.1 Resolve AGENTS.md vs EVALUATION_PROTOCOL.md conflict — Sat 11pm

CRITICAL, blocks everything. Confirm which success criteria and evaluation pipeline govern the
actual GPU runs. Gates §2 — guardrails can't be finalised while the criteria are contested.

**Claimed by:** Srushti Patil

---

## 1. Compute: GPU access + documentation — Mon 4pm

Design connector scripts so the agent can reach a GPU from any of three backends. Explorer is
primary; the other two are fallbacks if Explorer is down or won't give us the GPU we need.
Two possible pathways: (a) run agentic AI in one step all the way from the beginning to the end (conceptually better, but more risky and may not work for our resources); 
(b) run in three steps: agentic AI to prepare input files for GPU-heavy computations; manually submit computations on GPUs; run agentic AI to process the results of these computations on GPUs (more complicated, but higher probability of success).

### 1.1 One-step pathway on HPC connector (Explorer) + documentation

**Claimed by:** Venkat Neelraj Nitta/Thaneesh Shanand

### 1.2 One-step pathway on RunPod connector + documentation — fallback

**Claimed by:** Vishak Shashikumar

### 1.3 One-step pathway on AWS connector + documentation — fallback

**Claimed by:**

### 1.4 Three-step pathway on HPC connector (Explorer) + documentation

**Claimed by:Venkat Neelraj Nitta/Thaneesh Shanand** 

### 1.5 Three-step pathway on RunPod connector + documentation — fallback

**Claimed by: KINSHUK SINGH** 

### 1.6 Three-step pathway on AWS connector + documentation — fallback

**Claimed by:Poornima Tagaram**

---

## 2. AGENTS.md guardrails — Mon 4pm → Mon 10pm

Source: `AGENTIC_RUN_ANATOMY.md` has the week-3 evidence per rule. Lift it, don't redo it.

### 2.1 Survival guardrails — stay on in both A/B arms

What makes a run finish at all: preflight checks, environment attestation, resumable jobs,
GPU-hour ledger. Turn these off and the run simply dies — that is week 3, six times over.

**Claimed by:** Ritwik Mohan

### 2.2 Trust guardrails — the arm that carries information

What makes the numbers believable: a `source` field on any constant not measured this session,
directory isolation, status claims citing a command and exit code. Without them a run still
completes, but can produce correct-looking values with invented provenance.

**Claimed by:** Jiahe Cao

### 2.3 GPU connection steps, from #1

**Claimed by:** Venkat Neelraj Nitta

### 2.4 Preflight / environment checks

**Claimed by:** Vaibhav Yadav

### 2.5 Smoke_test_AGENTS.md

A cut-down brief — one target, one method — used for the §3.1 dry run, so the guardrails get
exercised before any GPU time goes into the full sweep. Same guardrails as the real brief, only
the scope shrinks.

**Claimed by:** Jiahe Cao

### 2.6 Final check — errors and gaps in AGENTS.md and Smoke_test_AGENTS.md

Scientific review of the brief before any run uses it. 

**Claimed by: Jeziel Auguste/Kevar Griffin**

---

## 3. Agentic run + figures — Mon 10pm → Wed 4pm

Rerun with #1's access and #2's prompt. Document as in week 3.

### 3.1 Dry run to confirm #1 and #2 are working — Tue 10am

Important: rework #1 or #2 accordingly. Only after this, #3.2.

**Claimed by:** Venkat Neelraj Nitta/Jiahe Cao

### 3.2 Complete run — Wed 4pm

**Claimed by:**Venkat Neelraj Nitta

---

## 4. Analysis — Wed 4pm → Thu 11am

Report at the Thursday standup.

### 4.1 Week 4 agentic runs analysis

**Claimed by:** Jiahe Cao

### 4.2 Scientific evaluation of week 4 Agentic runs

**Claimed by: Jeziel Auguste/Kevar Griffin**

---

## Parallel and unblocked

Nothing below needs a GPU or waits on anything above.

### 5. Project-specific Questions for Takeda

**Claimed by: Everyone**


## 6. Scope decision: targets and compute budget

**Claimed by:** Kinshuk Singh



### 7. Run manual for bio students

Update `Claude_Code_Desktop_Manual.docx` (or a new `.md`) with screenshots, documenting the
actual GPU run process so other groups can reproduce it. Named deliverable. Write alongside §1
and §3, finalise after the run.

**Claimed by: Thaneesh Shanand**

---

*Drafted by Srushti Patil and Venkat Neelraj Nitta, Oct 3; revised by AVS, Oct 3->4*
