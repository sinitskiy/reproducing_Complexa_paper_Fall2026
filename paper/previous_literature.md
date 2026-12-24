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

===

10.64898/2026.09.22.753604: T-REX is a campaign controller in which LLM Planner and Supervisor agents decide, for each target, whether to rescue a promising design, explore a new method, or exploit a route that is working, while a deterministic controller runs the jobs. It got the highest throughput of distinct structural hits on all seven targets, about 2.43× a tree-search controller, and it directly orchestrates Complexa, BindCraft and BoltzGen tools, so it is the closest paper to the Complexa pipeline our paper reproduces.

10.48550/arXiv.2609.10969: This paper shows that adding a second verifier model is not the same as independent verification — a cross-model vote over shared evidence still approved 62.9% of unsafe proposals, while an independent evidence source cut that to 22.9%. It belongs here because it states the principle behind our paper's headline check: re-predicting with AlphaFold2 only counts as independent verification because it brings a different model and different information than the generator, not just a second opinion.

10.1038/s41592-025-02975-x: RFdiffusion2 is the updated version of the RFdiffusion model that Complexa itself builds on, here used for atom-level scaffolding of enzyme active sites, published in Nature Methods (January 2026 issue; online December 2025). This is a must-cite for our paper, because any claim about what Complexa adds depends on knowing what its underlying model can already do on its own.

https://arxiv.org/abs/2611.30916v1: [SMARTER-WINS] TrialAgentBench (Segal et al., arXiv, 23 Nov 2026, accepted at NeurIPS 2026 E&D Track) evaluated agents on about 3,500 clinical-trial analysis tasks, and the newer frontier models clearly improved — the best model went from 19% above a process-aware analysis with 15% serious misses a year ago to 3.5% with only 1% misses — although even the best agent still reached only 48% of the oracle value on long-horizon drug-development decisions, so the field is far from solved.

## Result 1: An agentic system ran the whole pipeline end to end on an HPC cluster

10.48550/arXiv.2609.32868: ASCEND runs the agent on the researcher's own machine and has it configure environments, request resources, submit jobs, and read scheduler and application logs when something fails. That is the loop our run performed on Explorer, so it gives us a named prior system to measure scope against instead of presenting the arrangement as new.

10.48550/arXiv.2609.03598: RASER argues that Slurm was never designed for the dynamic, long-horizon workloads an LLM agent produces, and uses job arrays and requeue to checkpoint agent state across failures. Our run met the same mismatch from the other side, since the agent had to recover its own interrupted jobs with none of that machinery available.

10.48550/arXiv.2610.33318: This paper's framing is that a single sbatch or mpirun issued by an agent can commit thousands of node-hours, and it reports that of 23 surveyed systems none supervises the job while it is running. That is the exposure our compute ceiling was meant to bound, and it is a reason to report GPU-hours in completion order rather than after the outcome is known.

10.1145/3785462.3815873: BioCodex puts a Slurm control plane behind an MCP server so an assistant can submit jobs, poll their status and retrieve results on a production cluster. It is the closest published description of the mechanism our agent used, which matters because our Results treat that mechanism as a finding rather than as background infrastructure.

10.48550/arXiv.2507.14267: DREAMS states the problem plainly, that agents lose context, game verification checks and produce large volumes of plausible yet invalid results, and answers it with a multi-tier verification hierarchy. Our fourth Result reports the same failure mode in a protein pipeline, so this is prior art for the claim and a source for the kind of checks we propose.

10.48550/arXiv.2505.04997: Foam-Agent generates OpenFOAM cases and Slurm scripts from one natural-language prompt and submits them, with the human still supplying partition, account, node count and wall time. That boundary is where our run differs, since the compute ceiling was the only resource constraint the agent was handed.

10.64898/2026.10.29.762730: LPT runs a fixed orchestration of LLM stages, each a bounded agentic loop, and reports campaigns begun from a single prompt in which the system chose its own targets, structures and hotspot residues. Our pipeline fixed targets and hotspots in advance, so LPT marks the autonomy level above ours and keeps our scope claim honest.

10.48550/arXiv.2602.00019: AutoBinder coordinates binder design tools over the Model Context Protocol, motivated by those tools being scattered across web applications, desktop environments and code libraries. The integration cost it describes is the one our agent absorbed on the cluster, which is worth citing when we account for where the run's time actually went.

10.48550/arXiv.2611.06321: EnzymeRSI separates an outer loop that evolves the harness from an inner loop that develops prediction and selection algorithms, on the argument that the bottleneck is often a mismatched method rather than the choice of candidates. Our run held the harness fixed by design, so this paper names the thing we deliberately did not let the agent change.

10.48550/arXiv.2608.26747: AgentFold asks whether an agent can improve a large, tightly coupled scientific machine-learning system through code changes validated by expensive compute, using a tree controller that weighs high-scoring nodes against diverse references. The question is ours with the roles reversed, since our agent reproduced an existing system instead of improving one.

10.48550/arXiv.2611.00558: This study examines agentic antibody design and finds that agents lean toward exploitation and did not benefit from tools, with black-box settings pushing them further that way. Where guided search in our comparison returns to ground it has already covered, an independent report of early exploitation in protein work is a reason to read that as a property of the search rather than an artifact of one target.

10.48550/arXiv.2610.33195: This work truncates targets to local interface windows to speed up both backbone diffusion and structure prediction, reporting across 15 targets and 3,666 designs that excised windows reproduced full-target binding behaviour. It is the clearest 2026 example of trading pipeline fidelity for GPU-hours, which is the axis our success-versus-compute curves measure.

10.48550/arXiv.2611.22661: The paper isolates the decision an autonomous system makes after each round, whether to refine the best solution or open a new direction, and has an LLM controller read the whole trajectory rather than a summary score. Our run made that decision inside the agent and left no record of it, which is a gap this paper gives us the vocabulary to state.

10.48550/arXiv.2610.25111: Wellocate gives agents a fixed measurement budget against known true values and finds they misallocate between exploring a new candidate and confirming a promising one once readings are noisy. Our pipeline re-folds and re-scores every candidate instead of trusting the generation reward, so this is evidence for why that extra cost was worth paying.

## Result 2: Inference-time search methods, partly confirmed and partly questioned

10.64898/2026.09.12.751118: This work applies reward-guided search at inference time to the same Proteina-Complexa model our study runs, anchored by a learned protein prior. It is the one paper in this list that shares our generator, so any claim we make about what search adds on top of this model has to be read against it.

10.48550/arXiv.2610.13844: The paper's starting point is that generative molecular design normally over-generates and filters afterwards, and that steering methods improve on this while still optimising inside one fixed configuration. Our study commits to a target and its hotspot residues before any compute is spent, so this names a cost our design accepts without measuring.

10.48550/arXiv.2608.12192: The authors compare FK-steering, DPO and best-K-of-N under an oracle budget for protein structure prediction, and say no systematic comparison existed to guide the choice. Our study makes the same complaint for binder design and answers it with success-versus-compute curves, so this is the nearest published study in design.

10.48550/arXiv.2511.09216: This is the Feynman-Kac steering method applied to protein design with a diffusion backbone, guiding generation with user-defined rewards and no retraining. It is the protein-domain reference for our FKS arm, and it steers a diffusion model rather than a flow model, which is the difference the next two entries turn on.

10.48550/arXiv.2610.25479: The authors point out that standard sequential Monte Carlo relies on stochastic proposals and so does not transfer directly to flow matching models, where inference follows a deterministic ODE. Proteina-Complexa is a flow model, so this is a methodological reason FKS may behave differently here than in the diffusion papers it comes from.

10.48550/arXiv.2609.35947: FluxLite reports that Feynman-Kac SMC weights degenerate when the proposal dynamics are misaligned with the tilt, which caps the gain from adding particles. That gives a mechanism for an FKS curve flattening as budget grows, which is the shape our comparison needs to explain rather than assume.

10.48550/arXiv.2608.20123: This paper names the failure mode of each of two methods we run, overoptimism for best-of-n and weight degeneracy for bootstrap SMC, and proposes nested SMC to avoid both. Our comparison ranks those two methods against each other, so a published account of how each fails is useful when we read the ranking.

10.48550/arXiv.2605.25123: The authors observe that SMC steering proposals stay tied to the base sampler, with reward information entering only after propagation through particle reweighting. That bounds how far steering can move away from the pretrained prior, which is relevant to whether our guided arms find genuinely different binders.

10.48550/arXiv.2609.37227: This paper evaluates interacting particle guidance on protein backbone generation and reports a designability rate for the baseline Proteina generative ODE. Since our generator is built on that family, the number is a point of comparison for what the prior produces before any search is layered on.

10.48550/arXiv.2610.00395: The problem here is that repelling samples away from a negative reference also erodes the positive distribution where the two overlap. Our success criterion is a conjunction of three thresholds rather than a repulsion term, so this marks a steering objective our study does not use and a reason why.

10.48550/arXiv.2611.17462: Diffusion Tree Sampling adapts a generative model at inference with tree search, on the grounds that fine-tuning costs a new model per objective and differentiable guidance does not apply to many real tasks. Our reward, inter-chain predicted alignment error, is non-differentiable and comes from a separate predictor, so the same reasoning applies to our MCTS arm.

10.48550/arXiv.2509.15796: MCTD-ME combines masked diffusion with tree search for protein design and lists its own limitations as reliance on surrogate structure predictors and search overhead. Both limitations are ours, since we score with an AlphaFold2-based predictor and charge the search its GPU-hours.

10.48550/arXiv.2506.09498: This paper treats the cost of Monte Carlo Tree Diffusion as the thing to fix and reports a large speedup through parallel sparse planning. Where a comparison under a fixed budget finds MCTS behind simpler methods, the question is whether the gap is the search or its overhead, and this is the published attempt to separate them.

10.48550/arXiv.2510.17786: The authors state that inference-time scaling methods for flow matching remain under-explored even as flow matching spreads through scientific domains. That is the gap our study sits in, since the model we run is a flow model and the search methods were developed on diffusion.

10.48550/arXiv.2511.22688: Pushing a reward gradient into the dynamics is described here as ill posed, because user-specified rewards are usually well defined only on the data distribution at the end of generation. Our reward requires a completed structure before it can be computed, so this is the formal version of a constraint our pipeline works around by re-folding.

10.48550/arXiv.2609.22867: This paper schedules where inference-time compute goes across the denoising trajectory rather than spending it uniformly, drawing several candidates per step and scoring them with a verifier. Beam search is one of the four methods our study compares, and its branching schedule is inherited from the study we reproduce rather than tuned, so the scheduling question is one our setup answers by convention.

10.48550/arXiv.2605.19317: The authors avoid external verifiers and reward models entirely, arguing that their availability and reliability limit where inference-time scaling can be used. Every method in our comparison depends on an external scorer, so this marks the alternative branch of the literature and the assumption our study inherits.

10.48550/arXiv.2608.25855: This study maps the inference design space of multimodal protein language models and adapts beam search to that setting. It is the sequence-side counterpart to our structure-side comparison, and it shows the same methods being ported across protein model families.

10.48550/arXiv.2611.25530: Keystone observes that verifiers trained on finished outputs misread early previews, while best-of-N pays to fully denoise candidates that are already doomed. Our cost accounting charges every candidate its full pipeline before scoring, so this names the waste our best-of-N numbers include.

### How good the scorer has to be

10.48550/arXiv.2611.33398: The finding here is that raising N does not always help when the verifier is inaccurate, because selection starts favouring candidates whose scores exploit the verifier's own prediction errors. Our search reward and our success test both come from predicted quantities, so this is the named risk our re-folding step is meant to contain.

10.48550/arXiv.2610.19362: This paper reads best-of-N as a competition between the extreme reward tails of correct and incorrect candidates, which separates the cases where more samples keep helping from the cases where they stop. That is the shape question our success-versus-compute curves put to each method, and it gives a reason to read the far end of a curve carefully.

10.48550/arXiv.2510.18982: The analysis ties three quantities together, the generator's coverage, the verifier's ROC and the sampling algorithm's sub-optimality, rather than treating verification as a single knob. Our comparison varies the sampler while holding the generator and the scorer fixed, so this frames what our curves can and cannot separate.

10.48550/arXiv.2611.06606: The authors treat the generator and the verifier as two imperfect signals that have to be balanced, instead of trusting verifier-weighted voting or self-consistency alone. Our criterion requires three thresholds to hold at once, which is a different way of hedging an imperfect score and worth placing beside this one.

10.48550/arXiv.2610.15281: This paper shows that imperfect intermediate verifiers distort sampling and that repeated refinement alone does not recover the intended reward-tilted distribution. Methods in our comparison score partial trajectories to decide where to branch, so the distortion it describes applies to our guided arms and not to independent sampling.

10.48550/arXiv.2610.00972: VeriHarness strengthens verification for long-horizon agent tasks with a fixed base model and no reference answers available at test time. Our run had no ground truth for its own designs either, which is why the evaluation re-predicts structures rather than trusting what the run reported.

### Spending a fixed budget

10.48550/arXiv.2605.29268: The authors note that systems of this kind usually report only the best of many runs and leave the run-to-run distribution undocumented, then sweep a depth-breadth grid and move to bandit allocation. Our study runs one seed per pair, so this is the published form of the caveat our conclusions carry.

10.48550/arXiv.2611.06372: Difficulty-proportional allocation is shown here to capture much of the available gain on workloads the model mostly solves and very little on hard ones, even when true pass rates are known. Our protocol gives every method the same allowance on a given target, which this says is a choice made for comparability rather than for yield.

10.48550/arXiv.2506.12721: The paper formulates test-time compute allocation as a bandit problem on the grounds that uniform allocation ignores how much queries differ in difficulty. Targets in our study differ in difficulty in exactly that way, and we still spend equally across them, so the cost of that decision is quantified here.

10.48550/arXiv.2606.26657: This work allocates a surrogate-optimisation budget across partitions of chemical space with a bandit, in a setting where full-library inference is out of reach. It is the molecular-design version of the allocation question, and it keeps our equal-allowance protocol from reading as the obvious choice.

## Result 4: Errors that the run itself reported as success

10.48550/arXiv.2608.05179: This survey argues that for AI scientist systems the claims are harder to verify than the code is to run, and gives that gap a name. Our fourth Result is an instance of it in a compute-bound protein pipeline, so the survey supplies the framing and we supply a case.

10.48550/arXiv.2605.16616: MLReplicate builds reproducibility tasks from published papers and reports hallucination and methodological inconsistency across autonomous research systems. We found error classes that the run recorded as successes, which is the same phenomenon measured by a benchmark instead of by inspection of one pipeline.

10.48550/arXiv.2609.28850: RECLAIM fixes in advance, for each of 100 papers, which result must be reproduced, what counts as success and how many GPU-hours the agent gets. Our study fixed its success criterion and its compute ceiling before the run for the same reason, so this is the closest methodological precedent for how our reproduction was set up.

10.48550/arXiv.2610.18088: The authors point out that existing evaluations score isolated tasks or final artifacts and leave process-level behaviour unmeasured. The errors we report were caught by looking at intermediate artifacts rather than at the final numbers, which is the kind of evidence this paper says evaluations miss.

10.48550/arXiv.2605.22343: This paper describes where autonomous systems lose trial experience, with weak evidence turning into prose and pilot signals turning into broad claims. That is the mechanism behind the errors we catalogue, and it explains why the checks we give are scripts over artifacts rather than readings of the run's own report.
