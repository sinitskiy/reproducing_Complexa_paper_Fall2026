*please be very concise, report only the most important errors found in ref1 by each tool, only a few sentences!*

# TrajAudit (2026)
Attempted first. TrajAudit's core investigator requires gold_patch, failed_test_code, and failed_test_error_description fields — these only exist for software-test-failure tasks
(SWE-bench style coding agents), with no equivalent in a GPU/science run like ref1. Could not apply it without fabricating placeholder values that would make any diagnosis meaningless.
No errors found, because it could not be run.

### Aegis (ICLR 2026) (Kinshuk Singh)

kfq20/AEGIS @ 18fecc5. Its evaluator wants a Gemini key and data in Who&When format, so I went through the ref1 session against its FM codes myself.
Aegis pins an error on an agent and one of 14 codes. ref1 is basically one agent start to finish, so most of the list doesn't apply. The one spot where a second agent shows up is also where it went wrong. A read-only subagent read the repo code and handed back claims the run then used. Two were wrong. The manifest only calls them inaccurate after a spot-check later. FM-3.3, incorrect verification. One more, FM-1.3: gen_job.py ran eight times with the same broken --tag -w1 before anyone fixed it.

Heads up if you try this: pip install aegis-core gives you a Minecraft package, not this. You want aegis-mas from the repo, and even that wheel is missing malicious_factory.strategies and won't import. Clone it instead.

# Arize Phoenix Solid
found no mention of such name. Arize only makes two products: Phoenix (open-source, self-hosted) and Arize AX (the paid, managed enterprise version).

# AgentOps

# AgentDebugX

*Jiahe Cao. AgentDebugX 0.5.2, heuristic rules only, run offline; its judge and deep modes need an LLM endpoint.*

Two real errors out of 39 findings, written up as Error 28 and Error 29 in `analysis/errors_found_in_AI_results.md`. Error 28: a staging call hit its 400 s timeout uncaught, so Python printed the whole ssh command line, and the archived transcript under `/courses/ALY6980.202710/shared/` now shows the `-i` key path and the login account to the course group. Error 29: a redirect one slash short of `/tmp/` dropped four CD45 submissions, caught and retried in session. The other 37 are keyword hits, 32 of them because the rule list contains `json`, which matches any mention of a `.json` file. Converter at `tools/ref1_session_to_trajectory.py` if another tool wants the same trajectory.

# Arize Phoenix
Ran Phoenix's hallucination evaluator (Claude-as-judge) over all 110 steps of the ref1 session transcript. 
Mean score 0.17; 7 steps flagged. 
Biggest find: a verification script (step 105) silences its own errors (stderr discarded, no exit-code check) and deletes its
log afterward — an empty result there looks identical to "everything matched."

### AgentOps (Kinshuk Singh)

AgentOps requires live instrumentation and cannot be applied to a finished run. Manually read the full session transcript (Claude_session_ref1_2026-11-14.txt, 4,460 lines) as the equivalent approach.

Two findings. A read-only subagent investigating the repo code produced two inaccurate claims — that finals are generally duplicates of lookaheads, and that AF2 reward failures occurred in some rounds — both wrong by measurement and only caught post-hoc. Second, gen_job.py was called 8 times with a broken argument before the agent noticed and retried, adding latency with no output written.