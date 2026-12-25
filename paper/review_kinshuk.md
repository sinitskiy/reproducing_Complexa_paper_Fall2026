# Review of paper/our_paper.md (first version)

Reviewer: Kinshuk Singh. Text read: the current our_paper.md on main (author
list, Abstract, Introduction, Results, Discussion, Methods, Appendix), as read
on 2026-12-24. Figures were not inspected. I could not verify any citation or
any number taken from a cited paper (see the table in section 5). Inline
comments in our_paper.md are marked `REVIEW (KS-n)` and match the numbers here.

## 1. Main issues

1. **The AWS claim has no reported run behind it (KS-2, KS-9, KS-30, KS-31).**
   Methods says every run reported here used the Slurm backend on the Explorer
   cluster. Yet the Abstract says the connector submits jobs "to a Slurm cluster
   or to AWS", Results says a group without an allocation "can run the same study
   on rented hardware", and Methods says the same job scripts "run unchanged" on
   both. The only AWS evidence I know of is a smoke session on a T4 (section 4).
   Say so, or wait for the A100 run. Methods also says "three backends" but names
   only two.
2. **The abstract overstates the agreement (KS-1, KS-27, KS-28).** The Discussion
   says agreement holds over the early portion of each curve and covers 4 of the
   8 reference curves. The Abstract does not. No metric defines "agree".
3. **The spread used to judge agreement may not transfer (KS-10).** Methods says
   the spread comes from revision ref3 (4 Opus 5 and 2 Sonnet 5.5 repeats on two
   targets, shown as a range, not a confidence interval). The Big Run used
   revision ref2 with 5 to 6 GPU-hours per cell. State the budget of the
   repeats, and how a band from 2 targets is drawn for the other 11.
4. **"No human performing any step" is contradicted by the Methods (KS-3, KS-32,
   KS-34).** Humans chose the fragment, wrote the instructions, cleared
   workspaces and verified. Also, "the operator instructed the AI agent to
   finalize the run" is a human instruction inside a run. The Introduction and the
   Conclusion say "any step"; the Abstract says "any computational step". Use one
   defined wording and list all in-run interventions.
5. **The reason for 13 of 19 targets is inconsistent (KS-7).** Results and
   Discussion say the available compute ran out. Methods says about 283 of 512
   GPU-hours were spent and the Slurm queue stalled for more than two days. So the
   limit was queue time, not the ceiling.
6. **Table 1 and its paragraph disagree (KS-12).** The H1 text says the entries
   differ "in extent rather than in numbering", but the table shows `B1-68, B80-170`
   against `B501-670`. For CD45 and HER2-AAV the paper's configuration appears
   among the repository's alternatives. Also, the Appendix brief lists the paper's
   H1 residues but tells the agent to use the repository's files.
7. **More success-criterion ambiguities (KS-13).** The paper does not say which
   atoms enter the scRMSD. The results table stores ipAE on a 0 to 1 scale, so
   the 7 Angstrom criterion needs a stated conversion. Say which pLDDT definition
   the Big Run used.
8. **Could the agent see the published results? (KS-6).** The brief forbids using
   numbers from the web, which is good. State whether web access was on and
   whether the paper or the digitised curves were reachable from the workspace.
9. **The hybrid section (KS-19 to KS-22).** Widths of the pure methods are not
   stated. 32 GPU-hours over six cells is 5.3 each, so state the reserve. CD45
   gives 2, 7 and 8 with one run per cell, which does not resolve an ordering.
   "No new software" should say who wrote the code. State which CD45 hotspot
   configuration was used.
10. **The introduction's numbers are unchecked (KS-23, KS-25).** Section 5 lists
    them. Also check that the works cited after "We suggested another solution"
    are ours.

## 2. Smaller points

- Results says "three methods of detection", Methods lists five procedures (KS-17).
- "Dozens of errors" needs a table with counts per class (KS-14). The four runs
  need mapping to the revisions ref0 to ref2 (KS-15).
- The 100 complexes need a stated criterion for "genuine folded binder" (KS-29).
- The paper promises cost and researcher time but reports GPU-hours only (KS-24).
  Define the GPU-hour: allocation or busy time, and whether failed jobs and queue
  time are charged (KS-33).
- Opus 5 against Sonnet 5.5: with n=4 and n=2, give the smallest difference
  that could be resolved. Say how the model that actually ran was verified for
  each repeat, since the Discussion reports an automatic redirect (KS-4, KS-18).
- Describe the mitigations for the credential errors, and run a secret scan over
  the whole repository history before it is cited as public (KS-16).
- Give the Foldseek counts per ordering in a supplementary table (KS-11).
- Quantify the digitisation error of the published curves (KS-8).
- Number the results subsections: "Result 2" and "Result 3" do not resolve (KS-5).
- Add to the limitations: possible training-data contamination, one run per
  hybrid cell, no AWS run, different brief revisions and budgets (KS-26).
- Fixed by the script: "(!)", "Notice that", "finilize", "availabe".

## 3. Already fixed by Anton in the current version

NVIDIA spelling, "requires", punctuation around citations and links, a Methods
section, a limitations paragraph in the Discussion, the number of repeats and the
meaning of the band in Methods. Those comments from my first pass were dropped.

## 4. Possible additions from my own runs (not the Big Run)

These come from a separate smoke session on AWS. They are not results of the
comparison. Please ask Anton before any of it is used. Every number must be
checked against the run records before it goes into the paper.

- **AWS path, honestly scoped.** Three launches on one NVIDIA T4: 3.6 T4
  GPU-hours to the scheduled halt (3.9 by the connector's ledger), about 2 USD at
  0.526 USD per hour (console price read on 2026-12-24). It ran install, 12.6 GB
  of downloads, generation and scoring of 24 designs in three best-of-n slices
  (peak GPU memory 8229 to 10507 MiB of 15360), and Foldseek on binder chains
  only. A full study on AWS has not been completed. The 8-GPU A100 instance costs
  21.95764 USD per hour in the same console (about 88 USD for 4 hours); that run is
  pending. A run of ref3 on a T4 is not comparable to an A100 run: report the GPU
  type with every number.
- **Error class: the agent tests against data it wrote itself.** Both launch
  failures passed every local test: a git check run outside the repository, and
  result paths that are relative to the repository folder. A cheap run on a small
  GPU found both.
- **Accounting of compute.** The connector's ledger counts launch to terminate,
  including time after the safety stop, so it overstated GPU time by up to 18.6
  minutes (0.31 T4 GPU-hours) for one instance.
- **Reproducibility hazard.** After a client auto-update, the saved model alias
  pointed at a newer model than the one named in the brief. Pin the exact model
  and client version, and turn off auto-update for a run.
- **Safety stop.** A scheduled shutdown fired on time and left the instance
  Stopped, which made later fetches impossible. Relevant to the point that no
  surveyed system supervises a job after submission.
- **Detection.** A static checker without an LLM (`tools/agent_run_check.py`,
  PR 81; check whether it is merged) caught two of the recorded errors on one
  earlier run.
- **Definition ambiguities seen in a real results table (87 columns).** The
  column is named `self_complex_pLDDT`, which fits the paper's naming point. The
  ipAE values were stored on a 0 to 1 scale (0.32 to 0.87 in my sample). Verify
  against the code.
- **Foldseek ordering, small sets.** In my smoke run, 16 designs gave 13 clusters
  under each of four input orders, so the effect may appear only in larger sets.

## 5. Citation check (to be completed by the coauthors)

I could not verify these. Each row needs a source, a location and a name.

| Claim in the draft | Cited as | Verified by |
|---|---|---|
| Survey audits 35 systems | ding2026verificationgap | |
| Gap may widen 250 to 30,000 times in five years | verificationparadigm2026 | |
| 540 judgments, nine agents, 15 problems, about four in five | alfaqeeh2026misattributed | |
| 16 agents; 4, 12 and 15 of 16 ran intended parameters | metere2026hpcagentruntime | |
| 23 systems permit HPC use, none supervises after acceptance | metere2026hpcagentruntime | |
| TrialAgentBench: 15% to 1%, 48% of oracle, 58% rule-based | segal2026trialagentbench | |
| MLReplicate: six systems, eight ICML 2025 papers | gaddipati2026mlreplicate | |
| RECLAIM: 100 papers; 41%, 27%, 15% | salunkhe2026reclaim | |
| PaperBenchX: 93 tasks, 12 areas | paperbenchx2026 | |
| AutoMat: 85 claims | huang2026automat | |
| Agents use 1.5 to 2.5 times the compute, succeed 72 to 81% | simulcost2026 | |
| ProteinMCP 38 tools; Chaperone more than 50; bioq more than 38 | proteinmcp2026, chaperone2026, bioq2026 | |
| Campaigns: about 16,000 words, 12,500 GPU-hours, 1,320 designs, 354 bound, 27%, 49%, 14 of 15 | anthropic2026binders | |
| Reference study: 19 targets, 12 easy and 7 hard, 16 and 32 GPU-hours | didi2026scalingatomisticproteinbinder | |
| Reference study: thresholds 7 Angstrom, 0.9, 1.5 Angstrom, TM 0.5 | didi2026scalingatomisticproteinbinder | |
| Unique successes fall with more compute on at least two targets | the published figures | |
| Foldseek build change: 64 to 55 clusters for one target and method | our records | |

## 6. Questions for Anton

- May the AWS smoke-session findings be used in the paper, and where?
- What did the Big Run's agent have access to (web, published curves, the paper)?
- What was the budget per cell in the ref3 repeats compared with the Big Run?
- Which of the six missing targets is the VEGFA case study in the reference work?
