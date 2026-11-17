# Subtasks, Week 10 (preparing the input for a ref2 run)

Find what went wrong in ref1, correct the `*.md` instructions for ref2, and test improvements that
need a run of their own. The ref1 artifacts are on Explorer at
`/courses/ALY6980.202710/shared/agenticAI_run_ref1_2026-11-14/`; copy them to your own `/scratch`
before unpacking.

Don't start working on a subtask before the professor approves this list.

# Urgent

1. Find a way to run the ref1 pipeline over all 19 targets without blocking the Slurm queue for
days. 2 targets took 10 hours, so 19 at that rate is 4-5 days. Needed before results go to Takeda.
Deliverable: `analysis/scaling_ref1_to_19_targets.md`, with the measured per-target cost it rests
on. Claimed by: Thaneesh Shanand

# Top priority: what went wrong in ref1

2. Audit the input instructions ref1 ran on (`PROJECT_ref1.md`, `AGENTS_project_ref1.md`) against
the live files, and propose the corrections. Deliverable:
`analysis/ref1_input_instructions_audit.md`, then the corrections to `PROJECT.md` and
`AGENTS_project.md` once approved. Claimed by: Jiahe Cao

3. Recompute ipAE, complex pLDDT and binder scRMSD by hand on a sample of ref1's successes, from
the archived structures, and compare against what ref1 reported. Deliverable:
`analysis/ref1_scores_verification.md`, naming the sample and the files each number came from.
Claimed by:

4. Check ref1's clustering: that the Foldseek inputs held the binder chain alone, that TM-score 0.5
was the threshold actually used, and that each unique-success count follows from its cluster file.
Deliverable: `analysis/ref1_clustering_verification.md`. Claimed by: Vishak Shashikumar

5. Read ref1's logs and workspace for errors and silent failures other than the scores, including
the hidden `.git` under `workspace/` in `laptop_ref1_2026-11-14.zip`. Deliverable: new entries in
`analysis/errors_found_in_AI_results.md`, each citing the file it was read from. Claimed by: Kinshuk Singh

7. Explain why ref1's numbers differ from Figures 21 and 22 of the Proteina-Complexa paper.
Deliverable: `analysis/ref1_vs_paper_fig21_22.md`. Claimed by:

# Next priority: improvements for ref2

Not ref1 bug fixes: a change to the brief or the setup, plus a run that shows whether it works.
Pre-loading K-Dense skills and swapping Opus 5 for Sonnet 5.5 are already done, so pick something
else. Candidates: put the method hyperparameters back in the brief instead of leaving them to the
agent; ship the evaluation pipeline as a script the agent calls rather than one it writes; repeat
one method-target pair with several seeds to get an error bar. A run takes days to schedule, so
claim early.

7. One improvement per claimant. Deliverable: the proposal in `plans/`, the run under `runs/`, and
a verdict on whether it worked. Claimed by:

8. Claimed by:

9. Claimed by:

# Lower priority

10. The paper: literature review and the sections that depend on it. Deliverable: as agreed in the
writing thread. Claimed by: 10. The paper: literature review and the sections that depend on it.

Claimed by: Poornima Tagaram — extending the Week 8 literature review
(Result 3: cheaper model matched a more expensive one; 22 sources in
analysis/bibliography.bib and analysis/previous_literature.md). Will
cover the paper sections that depend on it.

*more subtasks to be published later*
