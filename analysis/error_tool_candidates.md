Tool candidates for detecting errors in agentic AI runs
Poornima Tagaram. Week 11, HW11 subtask 2 (find and prioritize).

Looked for 2026 tools similar to MASeval, checked against our own error
types (silent zeros, inherited defaults, unit errors, scope drift).

1. TrajAudit (2026) — try this first
Pinpoints the exact step where a run failed, not just that it failed.
Comes with 102 human-labeled failure examples. Closest match to how we
already trace errors by hand (e.g. Error 11's clustering bug).

2. Aegis (ICLR 2026)
Built for multi-agent setups — figures out which agent/step caused a
failure. Worth trying if ref1 turns out to use multiple agents; less
useful if it's single-agent.

3. Arize Phoenix
Solid, widely-used tracing tool, not built for our error types
specifically. Good as a second opinion against what we already found
by hand.

4. AgentOps
Similar to Phoenix. Lower priority since our own emit module already
tracks most of what it offers (cost, designs, scores).

Skipped: security scanners (Agentic Radar, agent-audit, ADR) — they
catch prompt injection and tool misuse, not the kind of errors we
actually have.

Recommendation: start with TrajAudit, then Aegis if needed. If you run
one of these, claim it below and add what you find to
errors_found_in_AI_results.md, citing the tool.


Update after actually running these (Poornima Tagaram, HW11):

TrajAudit could not be run on ref1 at all — confirmed its core investigator requires
gold_patch and failed_test_* fields with no equivalent for GPU/science runs. Downgrading
from "try this first" to "not usable for this project without modifying its source code."

Arize Phoenix worked well in practice — flexible dataset upload, custom evaluator prompts,
no rigid schema requiring test/patch fields. Ran its hallucination evaluator over all 110
steps of ref1 successfully. Recommend moving Phoenix to top priority instead of TrajAudit
for any further tool-based analysis on this project. Results in
analysis/ref1_analysis_w_general_tools.md.
