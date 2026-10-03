# Subtasks, Week 4 (Reproducing Complexa, Didi et al. ICLR 2026)

Draft for discussion — ownership to be finalized by the professor Sat 11pm.

A1. Resolve AGENTS.md vs. EVALUATION_PROTOCOL.md conflict — CRITICAL, blocks A2
Confirm which success-criteria/evaluation pipeline governs the actual GPU runs. Flagged last
week; must be settled before any run starts.
Claimed by: Srushti Patil
Deadline: Sat Oct 3, 11pm

A2. Secure and verify GPU access — CRITICAL, blocks A3
Confirm working GPU access (HPC/cloud) sufficient for a subset of targets at up to ~1/3 of the
max GPU-hours on the Fig 7/8 axes.
Claimed by: (unclaimed)
Deadline: Sun Oct 4, 6pm

A3. Run agentic AI on GPU — CRITICAL, depends on A1, A2
Execute the AGENTS.md prompt on real GPU hardware for a chosen subset of targets. Must be
structured to scale to the full 19 targets / full budget later. Share all intermediate
scripts/logs/outputs, not just final results.
Claimed by: (unclaimed)
Deadline: Tue Oct 6, 6pm

A4. Produce Fig. 7 / Fig. 8 analogue images — depends on A3
Generate the two deliverable plots (unique successes vs. GPU-hours) from A3's real run data.
Claimed by: (unclaimed)
Deadline: Wed Oct 7, 12pm

A5. Analysis_of_AI_results.md (new file) — depends on A3, A4
New scoring table (same -/H/+ format as week 3) plus a discussion 5x shorter than last week's.
Last week's file preserved as Analysis_of_AI_results_week3.md.
Claimed by: (unclaimed)
Deadline: Wed Oct 7, 6pm

A6. Updated run manual with GPU instructions — depends on A2, A3
Update Claude_Code_Desktop_Manual.docx (or new .md), with screenshots, documenting the actual
GPU run process so other groups (incl. bio students) can reproduce it.
Claimed by: (unclaimed)
Deadline: Wed Oct 7, 6pm

B1. Biological plausibility spot-check of results — depends on A4, A5
Sanity-check which targets succeeded/failed for biological plausibility; feed into A5's discussion.
Claimed by: (unclaimed)
Deadline: Wed Oct 7, 8pm

Dependency summary

```
A1 --> A3 --> A4 --> A5
A2 -----^      |      ^
               +----> A6
A3,A4 -------------> B1
```
