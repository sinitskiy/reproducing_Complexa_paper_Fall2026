[Paper 1’s DOI or, if n/a, web-link]: 1-2-3 sentences with specific details on how Paper1 is related to the current Result from our paper (e.g., whether Paper1 says that this has never been done before, or Paper1 says that it’s been done but for a slightly different case, or provides some facts that support plausibility of the current Result from our paper, etc)

[Paper 2’s DOI or, if n/a, web-link]: 1-2-3 sentences …

## Result 3: A cheaper base model (Sonnet 5.5) matched a more expensive one (Opus 5) on this task

[10.48550/arXiv.2602.12670]: SkillsBench's large-scale evaluation found that smaller models given curated task "skills" can match larger models that don't have that support. It backs up something we noticed ourselves: the model wasn't the only thing that mattered for closing the capability gap — how well the task context was packaged mattered just as much.

[10.48550/arXiv.2608.26195]: This paper frames agent efficiency as whether the compute an agent spends is actually justified by what it accomplishes, rather than just looking at raw cost. That's a useful way to read our own result: Sonnet wasted far less compute than Opus, but that doesn't automatically mean it's the "better" model — it means its spend was better justified on this particular run.

[10.48550/arXiv.2602.02905]: FIRE-Bench looked at cost efficiency across AI research agents and found that a cheaper-looking model's advantage was usually about shorter action sequences and lower token use, not a genuinely weaker underlying model. This lines up almost exactly with what we found in our own error register — our cost gap traced back to one repository setting, not a real difference between Sonnet and Opus.

[10.48550/arXiv.2603.20253]: SimulCost benchmarked LLM agents on physics simulations and found the real cost driver is tool/compute time, not token usage — and that trial-and-error search can run 1.5-2.5x slower than a straightforward scan. Our own GPU-hour-dominated cost structure for protein binder design is basically the same pattern in a different scientific domain.

[10.48550/arXiv.2603.28986]: The Mimosa framework reached ScienceAgentBench success rates comparable to expensive frontier reasoning models by decomposing the task across multiple smaller agents instead of relying on one big model. It's independent evidence for the same idea our project landed on: top-tier performance on a scientific agentic task doesn't require the single most expensive model.

[10.48550/arXiv.2510.24397]: APTBench found that medium-sized models can score nearly as well as much larger ones on agentic benchmarks, suggesting there's a capability threshold rather than a straight line between size and performance. Useful background for why a mid-tier model was already enough for our task.

[10.48550/arXiv.2608.27886]: A broad survey of what limits agentic AI systems in practice, pulling together prior benchmarks and terminology (PlanBench, agent-harness surveys) that help frame our own compute-accounting work.

[https://www.artificialanalysis.ai/articles/claude-sonnet-5-agentic-cost]: Anthropic's own third-party benchmark data shows Sonnet 5 matching or beating Opus 4.8 on agentic knowledge-work tasks, even though it uses more output tokens per task. This is essentially the same finding we got ourselves with Sonnet 5.5 vs. Opus 5 — including the same caveat that raw token count, not sticker price, is what actually drives real-world cost.

[https://rits.shanghai.nyu.edu/ai/anthropic-launches-claude-sonnet-5-closing-the-gap-with-opus/]: Anthropic's own announcement describes Sonnet 5 as hitting "Opus-tier pass rates at a lower cost per task" — a company-reported result that's structurally the same shape as our own finding.

[10.64898/2026.02.05.703998]: A GPT-5-driven autonomous lab cut the cost of producing cell-free protein synthesis by 40% while also improving yield. Different cost axis than ours (lab reagents instead of GPU-hours), but the same underlying pattern: an LLM agent finding a cheaper route to an equal or better scientific result.

[10.64898/2026.03.11.711149]: ProteinMCP wires 38 separate protein-design tools together under one LLM agent, aimed specifically at cutting the cost and expertise barrier of computational protein design — directly in the same space as our own binder-design pipeline.

[https://pasqualepillitteri.it/en/news/16675/claude-speeds-up-biology-models-protein-design]: Anthropic reported that Claude-optimized code made over 30 open-source biology models up to 100x cheaper to run, bringing protein design down to about $150/target. A much bigger version of the same cost-reduction pattern we found at our own smaller scale.

[10.48550/arXiv.2603.29727]: Latent-Y, an autonomous antibody-design agent, cut expert design-campaign time from weeks to hours, running both fully autonomously and with a human steering it. Useful comparison point for our own project's distinction between autonomous and human-in-the-loop runs.

[10.48550/arXiv.2512.15930]: StructBioReasoner uses a tournament of specialized agents competing against each other to design biologics, instead of one large model. It's a different answer to the same underlying question we're asking — can you get frontier-level results without a single frontier-level model.

[10.48550/arXiv.2506.22716]: BEST-Route showed that running a cheap model several times and picking its best output can match a single expensive-model response while staying cheaper overall — relevant to why a method like independent sampling might actually prefer more cheap attempts over one expensive one.

[10.48550/arXiv.2510.08439]: xRouter found that the obvious strategy — "big model for hard tasks, small model for easy ones" — is actually pretty fragile, and that smarter cost-aware routing does better. Worth keeping in mind before anyone tries to turn our one-off Sonnet/Opus comparison into a general rule.

[10.48550/arXiv.2406.18665]: RouteLLM is the original paper that framed choosing between a strong/expensive and weak/cheap model as a cost-quality tradeoff. It's the baseline idea our own two-model comparison sits on top of, even without an actual router involved.

[10.48550/arXiv.2605.07395]: This study found that measured differences between cheap and expensive models can sometimes be an artifact of how the evaluation judge scores things, rather than a real capability gap. Good caution for us, since our own Sonnet/Opus comparison used different clustering tools on each side and wasn't fully controlled either.

[10.48550/arXiv.2602.02823]: R2-Router's finding that a model's cost-quality tradeoff is really a curve — it changes with how much output/effort you allow — rather than one fixed point. Matches what we saw too: effort level, not just which base model you pick, affects whether the cheaper option keeps up.

[10.48550/arXiv.2605.11290]: Looked at distilling specific capabilities from a large model into a smaller one, and found that giving the smaller model more training budget doesn't reliably help and can even hurt other capabilities. Good reminder that "cheaper" and "just as capable" don't automatically go together without real care.

[10.48550/arXiv.2603.13765]: A distillation case study found a smaller student model keeps 70-95% of a larger teacher model's capability, depending on the task. A concrete, measured example of the same general pattern we saw qualitatively between Sonnet and Opus.

[10.48550/arXiv.2604.08880]: Found that distilling from an overly strong teacher model can actually backfire for a smaller student if the gap between them is too big, meaning the strongest available model isn't automatically the best one to compare against or learn from. Helps explain why Sonnet matching Opus is a genuinely interesting result rather than something we'd expect by default.
