**Subtask 1 (URGENT):** 
prepare a step-by-step manual on how to run agentic AI with access to GPUs from HPC. This manual should be easy enough for people without AI background to run it (industry partners, bio students). No detailed explanations or philosophy, just clear instructions on what to do, with illustractions (screenshots). I suggest that 1 AI and 1-2 bio students work on it. The role of the bio student(s) will be to play the role of a user, trying to run instructions on their laptop, and sporadically taking screen shots to illustrate the key steps in the manual, while the AI student will provide the initial version of the instructions, and will help bio students to debug all the issues they can’t solve themselves, adding the corresponding solutions to the manual. 

This manual should assume that the input is two files AGENTS.md and PROJECT.md (and https://github.com/sinitskiy/agenticAI_with_GPUs cloned on the same computer), and the output is 19 images as described above, one per target.

Pay particular attention to ensuring no info leakage / contamination – turn off memory sharing in Claude between projects/chats, don’t add unnecessary files to the input, back up and delete from your laptop all files with correct answers (the reference paper, evaluation protocols, previous runs with analysis of results, etc)

*Deliverables*: the manual in step-by-step-manual.md; images inserted in it are in images_for_manual/; updated files AGENTS.md and PROJECT.md

**Claimed by: Venkat Neelraj Nitta - DONE.** `step-by-step-manual.md` is in, with screenshots in
`docs/images_for_manual/`.


**All other subtasks:**

After we get this step-by-step manual, run agentic AI with minumal modifications in [this manual and/or PROJECT.md and/or AGENTS.md] to figure out what improves in the output (19 images) and what doesn’t improve. Ensure no leakage/contamination; run agentic AI at least 3 times from scratch to check reproducibility. Distribute subtasks in plans/subtasks6.md (note that >1 students can work together on one item, or 1 student can do more than 1 item, depending on the amount of time required by the subtask)

•	corrections of PROJECT.md to make it work for models and search methods (from this list: “Best-of-N”, “Beam Search”, … “AlphaDesign”, see Figure 8) that didn’t work with the previous version of the manual from Subtask 1

•	use a bit cheaper base model (Sonnet 5.5? Opus 5 with Medium effort? any other Claude models? think and collect info from the internet before you choose!)
**Claimed by: Jiahe Cao.** Sonnet 5.5, at Claude Code's default effort, so that the model is the
only thing that differs.

One caveat on "the only thing", up front. I searched the repository for a recorded effort level
on the reference run and there is none — `runs/2026-10-07-opus5/` does not say what it ran at.
So effort is matched by convention rather than by record: both models now default to medium, and
I will state the level I actually saw in the deliverable. Worth adding to whatever the
evaluation-framework work ends up capturing per run, because it is cheap to record and
impossible to recover afterwards.

Why that one, and not the other two. Haiku 5.5 is the only model of the three priced by prompt
length, and an agentic run of this shape carries long prompts, so its headline cheapness does not
survive the workload. Sonnet 5.5 lists at roughly half of Opus 5.5 per token and the published
agentic benchmarks put the two within a few points of each other, which is the trade this item is
asking about. Effort is matched rather than raised because at maximum effort Sonnet has been
measured costing *more* per agentic task than Opus — raising it would invert the point.

Prior art, for whoever reads the result: `runs/2026-09-29-sonnet5-xhigh/` and
`runs/2026-09-29-sonnet46-medium/` are week-3 runs on cheaper models. Neither is comparable to
this one. Both predate the step-by-step manual and the AGENTS.md/PROJECT.md split, so they were
run under a different brief and a different protocol. This run is the first cheap-model data
point under the current one.

Deliverable goes in `analysis/Analysis_week6.md` as the section asks. Nothing in
`step-by-step-manual.md`, `PROJECT.md` or `AGENTS.md` will be touched.


•	run for all 19 targets

•	allow AI to burn GPU-hours on Explorer (10 times more?)

•	load skills from https://github.com/K-Dense-AI/scientific-agent-skills and/or https://github.com/K-Dense-AI/drug-discovery-agent-skills  to Claude before running the task
**Claimed by: Poornima**. Researching what these two skill packages contain,
whether they're relevant to protein binder design, and how to load them
into Claude Code. Writeup goes in analysis/Analysis_week6.md per the
section's deliverable. Will post in Teams if this looks promising enough
to actually try running.

•	come up with your idea on what to improve in the manual; publish your idea on MS Teams first tagging me, to get feedback on whether it makes sense to run it

*Deliverables*: in analysis/Analysis_week6.md, add a paragraph with a brief description of what you tried and whether it improved results (what’s in those 19 images) or not. Don’t change step-by-step-manual.md or PROJECT.md or AGENTS.md.
