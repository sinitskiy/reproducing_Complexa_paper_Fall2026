# Case studies of agentic AI on real-world scientific problems. I. Reproducing inference-time scaling for protein binder design

Venkat Neelraj Nitta,\* Jiahe Cao,\* Vishak Shashikumar,\* Ritwik Mohan,\* Kinshuk Singh,\* Poornima Tagaram,\* Vaibhav Yadav,\* Thaneesh Shanand Lingan Anandakumar,\* Srushti Patil,\* Anukool,\* Kevar Griffin,\* Jeziel Auguste,\* Deepak Subramanian, Anton V. Sinitskiy

\* Equal contribution first co-authors

# Abstract

Whether agentic AI can execute real-life scientific work, and whether the delivered results can be trusted, remains an open question. Here we address this question for a case study, attempting to reproduce the comparison of four inference-time search methods for protein binder design recently reported for Proteina-Complexa by Didi et al. The reproduction was carried out by an AI agent (Claude Sonnet 5.5) given a one-page task specification in natural language, as well as project-independent instructions for the AI agent and a connector that submits jobs to a Slurm cluster or to AWS, <!-- REVIEW (KS-2): Methods says every run reported here used the Slurm backend, so no reported result comes from AWS. Say in the abstract that the AWS path was tested only in a smoke session, or leave the claim out until an AWS run is reported. See review_kinshuk.md. --> both written by us and transferable to other scientific projects. With no human performing any computational step, <!-- REVIEW (KS-3): Methods lists what humans did (chose the fragment, wrote the instructions, cleared workspaces, verified), and also says the operator instructed the agent to finalize the run. Use one defined wording here, in the Introduction and in the Conclusion, and list all in-run interventions. --> the AI agent built the software environment, ran generation and AlphaFold2-based evaluation of protein binders, clustered the successful designs, and assembled the curves of unique successes against cumulative GPU-hours, which agree with the published ones for 13 protein targets. <!-- REVIEW (KS-1): Abstract: the Discussion says the agreement holds over the early portion of each curve (5 to 6 GPU-hours of 16 or 32) and covers 4 of the 8 reference curves. The abstract should say so too, and say how agreement is defined, since the spread behind it was measured on 2 targets only. --> Reproduction also audited the reference study, revealing a run-to-run spread the single published runs cannot show and other technical limitations not evident to a reader. We also found that a more capable model (Opus 5) yielded no resolvable improvement on this case <!-- REVIEW (KS-4): Give the numbers here: 4 Opus 5 repeats and 2 Sonnet 5.5 repeats (Methods), on 2 targets, with the range as the band. With n=2 and n=4, state the smallest difference that could be resolved. No resolved difference is not the same as no difference. -->, and were able to address a question beyond the reference study, namely enabling a hybrid search strategy. We published the instruction files, the connector and the step-by-step manuals, so that the same apparatus can be applied to other projects.

# Introduction

Agentic artificial intelligence (AI) refers to a system that receives a goal rather than a query and pursues it through action: it decides what to do, does it, observes the result, and selects the next step on that basis, iterating without human direction at each move \cite{yao2023react,ding2026verificationgap}. What separates this from earlier applications of large language models in science is the division of labour rather than the model. A model that drafts code for a researcher to run remains an auxiliary to the researcher. In agentic AI systems, an AI model drafts the code, runs it, revises it if necessary, submits the job, awaits the scheduler, retrieves the output and determines the next action until the final goal is reached. The motivation for pursuing this in computational science is straightforward. A single study may demand accelerated hardware drawn from a shared queue, software written by independent groups for unrelated purposes and combined into a pipeline that no one designed as a whole, and continuous attention from researchers. This effort constitutes execution rather than insight, and should be relatively easy to automate \cite{liu2026ascend,wang2025dreams,ehrett2026biocodex,yue2025foamagent,zheng2026hpcagents}.

The use of agentic AI introduces a difficulty absent when the same work is performed manually. An agentic system generates output more rapidly than it can be examined, and the output presents as finished irrespective of its correctness. A researcher who executes a pipeline by hand acquires, incidentally, an understanding of what each stage performed and where it was strained, while a researcher who delegates the pipeline to agentic AI acquires a report. The bottleneck thus shifts from the capacity to generate results to the capacity to establish that those results signify what they appear to signify. A survey of autonomous research agents, confined to computational machine learning where code and logs are inspectable, <!-- REVIEW (KS-25): Citation check: every number in this paragraph and the next ones needs a verified source. See the table in review_kinshuk.md. --> audits 35 systems and reports that code release is common whereas reproducible evidence, execution traces and external verification loops remain scarce, a disparity it designates the verification gap \cite{ding2026verificationgap}. A companion position paper defines that gap as the distance between scientific output and the capacity to check it, and estimates from observed growth in agent task length that it may widen by a factor between 250 and 30,000 within five years \cite{verificationparadigm2026}. Further analyses contend that existing evaluations score isolated tasks or final artefacts while leaving process-level behaviour unmeasured, and trace the mechanism by which such systems degrade their own evidence between successive stages of a run \cite{jiang2026researchflow, wang2026sibyl}. A re-analysis of 540 released judgments covering nine agents and 15 research problems finds that approximately four in five unsupported numerical claims correspond to values present in the files of the agent but lacking support from the appropriate source, indicating that misattribution rather than fabrication constitutes the dominant failure mode \cite{alfaqeeh2026misattributed}. In a 16-agent experiment conducted on a production model, every incorrect report conformed to the expected format, and only recomputation from each execution log, performed independently of the agents, identified them; in the same study, three runs differing solely in the wording of the task prompt yielded 4, 12 and 15 of 16 agents running the intended parameters \cite{metere2026hpcagentruntime}. TrialAgentBench reports that the best agent reduced serious errors from 15\% to 1\% within a year while attaining only 48\% of the value achieved by an oracle on long-horizon drug-development decisions, against 58\% for a rule-based developer \cite{segal2026trialagentbench}.

Benchmarks have begun to address scientific reproduction directly and now constitute the principal instrument for measuring it. MLReplicate evaluates six autonomous research systems on eight outstanding ICML 2025 papers \cite{gaddipati2026mlreplicate}. RECLAIM specifies in advance, for each of 100 NeurIPS 2025 papers, the result to be reproduced, the criterion of success and the GPU-hour budget, and grades runs from logs and outputs rather than from reports by the agent; the best agent reproduces 41\% of papers for which code and weights were released, 27\% of those requiring retraining and 15\% of those requiring reimplementation \cite{salunkhe2026reclaim}. Others grade replications against author-developed rubrics, supply released code and data and assess agents through questions concerning reproduced outputs, or measure the reliability of repeated reproduction attempts \cite{starace2025paperbench, siegel2024corebench, reproboundary2026}. Two recent benchmarks argue that reproduction outside machine learning constitutes a different problem, on the grounds that the environment forms part of the science rather than mere infrastructure: PaperBenchX comprises 93 expert-constructed tasks across 12 research areas in electromagnetics, photonics, chemistry, materials science, biology and robotics \cite{paperbenchx2026}, and AutoMat packages 85 claims curated by subject-matter experts in computational materials science into runnable tasks executed within an HPC environment, with a separate evaluator agent inspecting the trace and the artefacts \cite{huang2026automat}. A benchmark, however, reports whether a claim was reproduced, as scored by a grader, across many papers. It does not report what a single attempt cost in compute and in researcher time, <!-- REVIEW (KS-24): This paper should itself report what one attempt cost: researcher time, model cost (tokens or dollars), wall-clock days, queue time and the number of human interventions. --> which errors survived into the delivered output, by what means those errors were detected, or whether the published result under reproduction proved sound. These are the questions a group confronts before committing to this approach, and they are answered by examining one case in full rather than by scoring many in part. The question of cost is particularly ill served by benchmark practice: measurements of agent cost in physics simulation demonstrate that evaluation has concentrated on token consumption while neglecting the cost of the tools invoked, with agents in the multi-round setting consuming 1.5 to 2.5 times the compute of a conventional parameter scan while succeeding 72 to 81\% of the time \cite{simulcost2026}. Operating agents on shared infrastructure raises further questions that no benchmark poses: a single submission issued by an agent may commit thousands of node hours, and among 23 surveyed systems that permit agents to use HPC, none supervises the job once the scheduler has accepted it \cite{metere2026hpcagentruntime}. RASER accordingly treats the batch scheduler as a dynamic agent substrate, introducing agentic job arrays with work stealing across array tasks and user-space checkpointing of agent reasoning state through Slurm requeue, without kernel privileges \cite{attarkhorasani2026raser}.

Computational drug design is the domain in which these questions are most pressing, and agentic systems have already entered it. ProteinMCP connects 38 specialised tools under a single controller through a Model Context Protocol registry, with the stated objective of lowering the cost and expertise barrier \cite{proteinmcp2026}, while AutoBinder coordinates MaSIF, Rosetta, ProteinMPNN and AlphaFold3 over the same protocol, on the grounds that protein design tools remain fragmented and difficult to integrate without expert knowledge \cite{ge2026autobinder}. Chaperone provides a lightweight harness over AlphaFold3 and more than 50 design tools with parallelised execution on HPC systems, under a design in which the agents do not observe the scoring oracle \cite{chaperone2026}, and bioq exposes more than 38 containerised discovery tools through a single agent-native interface, motivated by dependency conflicts that render some tools impossible to install within a shared software environment \cite{bioq2026}. T-REX employs planner and supervisor agents to determine, for each target, whether to rescue a promising design, explore an alternative method or exploit a route already working, with a deterministic controller validating and scheduling the proposed actions \cite{jeon2026trex}. The most substantial demonstration reported to date comprises a set of autonomous binder design campaigns in which an agentic model, supplied with a single protocol prompt of approximately 16,000 words as its system prompt and up to 12,500 GPU-hours, selected targets, epitopes and tools itself and produced 1,320 designs subsequently synthesised and assayed by two contract laboratories; 354 bound, a hit rate of 27\% overall and 49\% among top-ranked designs, with binders obtained against 14 of 15 interpretable targets \cite{anthropic2026binders}. That work establishes that an agentic model can execute a compute-bound design campaign end to end, and it constitutes the closest existing study to the present one. It also demonstrates why a second form of study is required. The campaigns were open-ended, so the hit rate is the only check available, and the authors state the consequent limitation themselves: because the agent selected the tools, the per-method rates describe the campaigns rather than compare the methods. Nothing in such a setting can establish whether an intermediate quantity was computed correctly, since no correct value exists against which to compare it. However, if an agentic AI system is set an open problem, a correct result and a merely plausible one cannot be distinguished without repeating the work manually, which negates the benefit of delegation.

We suggested another solution, <!-- REVIEW (KS-23): Are the three cited works by other groups? If so, We suggested is wrong. --> namely reproducing previously published papers \cite{Gulluoglu2026.06.23.734132, Ahmed2026.06.24.734302, Bhutada2026.09.03.749176}. If the agentic AI is set a problem whose answer already exists in the literature, every intermediate quantity admits comparison, and every discrepancy must be attributable to exactly one of three causes: an error by the agentic AI, an error in the instructions it received, or a defect in the original work.

The study we selected for reproduction in this work is the paper by Didi et al. from NVIDIA and academic institutions on generative protein binder design \cite{didi2026scalingatomisticproteinbinder}, which introduces Proteina-Complexa, a model producing a fully atomistic binder for a specified target without a separate sequence design stage. It extends La-Proteina, whose generative framework is flow matching over a partially latent protein representation \cite{geffner2026laproteina}, and is trained in part on Teddymer, a synthetic dataset of protein dimers assembled from domain interactions among AlphaFold Database monomers. We reproduced one section of that study, the comparison of inference-time search strategies, in which the authors ask what additional compute expended at generation time yields. The section defines five methods, four of which search within the generative prior rather than optimising from random initialisation: best-of-N sampling, beam search, Feynman-Kac steering and Monte Carlo tree search, together with a fifth combining generative initialisation with sequence refinement. The reward guiding the search is the inter-chain predicted alignment error. Each candidate is subsequently refolded by an AlphaFold2-based predictor through ColabDesign, with target templating and the initial-guess option enabled, and is counted as a success only where three criteria hold simultaneously: inter-chain predicted alignment error below 7 Å, complex predicted local confidence above 0.9, and binder self-consistent root-mean-square deviation below 1.5 Å. The successful designs are clustered by Foldseek on the binder structures, and the resulting number of clusters is reported as "unique successes" and plotted against cumulative inference-time GPU-hours across 19 protein targets, with allowances of up to 16 GPU-hours for easy targets and 32 for hard ones. The reported comparison sets these five methods against three hallucination baselines, yielding eight curves per target. From the aggregated curves the authors conclude that best-of-N sampling suffices on easy targets, whereas beam search works better on hard ones. We chose only this section of the paper for reproducing for three reasons. The original NVIDIA work encompasses the training of the generative model, which exceeds the compute available to our team and would in any case measure the hardware rather than the agent. The section selected is computationally self-contained, requiring neither training nor experimental data, so that a failure may be attributed to the run rather than to a missing prerequisite. Additionally, it bears most directly on practice, since it concerns how a group holding a fixed compute budget and a target of interest ought to spend that budget, a question on which the surrounding literature remains unsettled.

Similar problems have been explored in the literature before. Inference-time scaling for flow matching is characterised as under-explored even as flow matching propagates through scientific domains \cite{stecklov2025flowmatchingscaling}, and methods developed for diffusion models cannot be transferred to flow models unmodified, since particle-based search requires stochasticity at intermediate steps that a deterministic solver does not supply \cite{kim2025flowscaling}. Proteina-Complexa addresses this by sampling its flow component stochastically with reduced noise injection, whereby the level of injected noise becomes a free parameter of the comparison, one that the reference study fixes and that we inherited unchanged. Best-of-N is known to suffer reward overoptimisation as the sample count increases, as proved in the alignment setting \cite{huang2025bestofn}, demonstrated empirically where the verifier is imperfect \cite{khattar2026bonrewardhacking}, and analysed as a competition between the reward tails of correct and incorrect candidates, in which an incorrect candidate of sufficient variance may dominate selection even at a lower mean reward \cite{yano2026tailcompetition}. Particle-based steering is correspondingly susceptible to weight degeneracy, which has motivated a succession of corrections \cite{chanchu2026nestedsmc, driftlite2025, ren2026fluxlite}. Tree search has been proposed for settings in which the reward is non-differentiable and supplied by a separate predictor, which is the case here, and published treatments of the method in protein design report reliance on surrogate structure predictors and search overhead among their own limitations \cite{levy2026diffusiontreesampling, liu2025mctdme, yoon2025fastmctd}. Imperfect intermediate verifiers distort sampling in ways that repeated refinement does not undo \cite{jeon2026imperfectverifiers}, which bears upon the three methods that score partial trajectories in order to determine where to branch, with the consequence that behaviour at large sample counts cannot be extrapolated from behaviour at small ones \cite{rocnreroll2025}. An analysis of verification through optimal transport relates generator coverage, verifier accuracy and sampler sub-optimality, thereby delimiting what a comparison varying only the sampler can and cannot separate \cite{mukherjee2025verifieroptimaltransport}. As for the allocation, granting every method an equal allowance has been characterised as a decision made for comparability rather than for yield, with bandit formulations proposed where difficulty is unknown in advance, and one analysis observes that systems of this kind customarily report the best of many runs while leaving the run-to-run distribution undocumented \cite{bae2026priorsnotpolicies, zuo2025banditscaling, haddadnia2026targetawarebandit, xing2026computeallocation}. Related work examines the decision an autonomous system takes after each round, whether to refine the best solution or open a new direction, and finds that agents allotted a fixed measurement budget misallocate between exploring a new candidate and confirming a promising one once readings become noisy \cite{wang2026betweenround, karim2026exploreorconfirm}. The generator employed here has since been adopted by at least two further studies, one applying reward-guided search within its latent space and one using it as a baseline for natural-language-specified binder design \cite{didi2026latentgenerativesearch, prompteina2026}.

The question we pose is accordingly whether an agentic AI system, supplied with a short description written in natural language together with access to GPUs, can execute the entire computation, from constructing a software environment through to the final curves, with no human performing any step. Raw files for intermediate steps and analysis are available at https://github.com/sinitskiy/reproducing_Complexa_paper_Fall2026. This paper is supposed to be the first in a series of two papers. The second will apply the same instruments to a different case in computational drug design and will report which of these conclusions transfer. The instruction files, the connector, the job scripts and the step-by-step manuals are publicly available at https://github.com/sinitskiy/agenticAI_with_GPUs, so that the work described below may be repeated outside our team.

# Results

## Agentic AI reproduced a published computational result in protein binder design from a short natural-language task description.

The input to the AI agent was a single science file, accompanied by a small set of shared instruction files and by the GPU connector described in Methods (Fig. 1a). The science file named the protein targets with their chains, residue ranges, hotspot residues and permitted binder lengths, named the four inference-time search methods to be compared, specified the evaluation pipeline and the three criteria a candidate must satisfy to count as a success, fixed the structural clustering rule used to convert successes into unique successes, and set a ceiling on allocated GPU time. It said nothing about how the software environment was to be built, <!-- REVIEW (KS-6): The brief says numbers from the web are not results. State whether web access was enabled and whether the reference paper or the digitised curves were reachable from the agent's workspace. Note also that the final brief already contains the resolutions of the ambiguities found in earlier runs (Methods). --> how the work was to be divided into jobs, how the compute ceiling was to be distributed, or how the results were to be assembled into curves. We refer to the run reported here as the Big Run. It followed several rounds of revision of the instruction files (Result 3) <!-- REVIEW (KS-5): Result 2 and Result 3 are not numbered anywhere. Number the subsections or cite them by name. --> and was given a ceiling of 512 GPU-hours, of which about 283 were spent. It was launched over the Thanksgiving holiday, when demand on the shared HPC system was lower and jobs waited less in the queue. Even so the available resources were limited, and two restrictions follow from that and apply to everything below: results were obtained for 13 of the 19 targets of the reference study, and each combination of one target and one search method, which we call a cell, received roughly 5 to 6 GPU-hours against the 16 and 32 GPU-hours allowed for easy and hard targets in the original work.

The AI agent carried out every computational step of the study without a human executing any part of it (Fig. 1a). Running on an operator laptop and reaching the HPC system only through the connector, it first surveyed the available Slurm partitions, queue limits and hardware, then built its software environment from what the model repository itself declares rather than from assumed package lists, cloned the generative model at a pinned commit and staged the checkpoints. Before requesting the first GPU it wrote a plan distributing the compute ceiling across targets and methods, and tracked spending against that plan as the run proceeded. It then submitted jobs to Slurm, monitored them and retrieved their output, scored every generated candidate through the folding pipeline, clustered the successful designs and produced the curves. Environment construction, model staging, clustering and analysis were kept in processor-only Slurm jobs, which consume no GPU allocation, so that the ceiling was spent on design and evaluation alone. Two cells failed while running. In one, the clustering program met a processor on which it could not execute and aborted; in the other, the target chain and the designed binder chain were of equal length, so the program could not tell which was which. The AI agent diagnosed both, resubmitted them successfully and recorded both failures in the report it wrote for itself.

The designs underlying the reproduced curves are real protein complexes rather than fabricated numbers (Fig. 1b). This matters because the quantity to be reproduced is a count of structural clusters, and two curves can agree perfectly while no structure was ever generated, which makes direct inspection of the three-dimensional structures the strongest check available in a task of this kind. We sampled one hundred representative complexes spanning all four search methods and every target with successes, and traced each one from the cluster it represents back to the folded structure on which its score had been computed. Every such file contains both the target chain and the designed binder chain, and in every case the binder is a genuine folded chain bound to the intended target. <!-- REVIEW (KS-29): State the criterion used (contacts, buried area, pLDDT) and the number of complexes passing it, not only visual inspection. -->

Recomputation by hand confirmed the reported numbers with a single exception. Working from the raw event records rather than from any summary the AI agent had written, we recounted the number of clusters for every cell, the GPU-hours charged to each, the division of the total allowance, and the curve points underlying every figure. One discrepancy was found. One cell had been run twice, the first attempt having been superseded, and a sentence of the report states the cost of the discarded attempt while describing the one that was used. Every other quantity agreed. Rerunning the structural clustering independently on two cells, with the same parameters and the same program build, returned exactly the counts reported by the AI agent.

The curves produced by the AI agent agree with the published curves across the targets and search methods covered here (Fig. 2). Both axes carry the meaning they have in the reference study: the number of unique successes, that is, the number of structural clusters among designs meeting all three criteria, against cumulative inference-time GPU-hours including generation and evaluation. The published curves were digitised from the printed panels; <!-- REVIEW (KS-8): Quantify the digitisation error of the published curves, for example by digitising two panels independently. verify_fig21_22_overlay.py checks the overlay; say whether it also checks the digitisation. --> ours were assembled from the per-round records of the Big Run. The agreement holds within the run-to-run spread established in Result 2 <!-- REVIEW (KS-27): This qualification makes agreement hard to falsify. Give a metric, such as the fraction of curve points where the published value lies inside the spread. -->, and that qualification matters, since for most cells the difference between our curves and the published ones is of the same size as the difference between repeated runs of one configuration.

The comparison covers 13 of the 19 targets and four of the eight curves. The 13 are 8 of the 12 easy targets and 5 of the 7 hard ones, so both classes remain represented. The six absent targets were not reached within the available compute rather than excluded by choice <!-- REVIEW (KS-7): Methods says about 283 of 512 GPU-hours were spent and the run ended after the Slurm queue stalled for more than two days. So the limit was queue time, not the GPU-hour ceiling. Say which, here and in the Discussion (which says available computational resources). -->, and one of them, VEGFA, is also the subject of the separate case study in the reference work, which is therefore not reproduced here. The four curves are the inference-time search methods; the three hallucination baselines and the generate-and-hallucinate variant were not run in this configuration, so the cases in which a baseline leads on hard targets cannot be checked here.

Everything required to repeat the run is publicly available: the instruction files, the connector, the job scripts and the step-by-step manuals. The connector dispatches work to Amazon Web Services as well as to a university HPC system, so that a group without an institutional allocation can run the same study on rented hardware. <!-- REVIEW (KS-9): Methods says every reported run used Slurm on the Explorer cluster, so this sentence is a capability claim with no reported run behind it. The AWS path has so far been exercised only in a smoke session on a T4 (install, downloads, generation and scoring of 24 designs, Foldseek). Say so, or wait for the A100 run. See review_kinshuk.md, section 4. -->

<img src="figures/connector.png" width="40%">

<img src="figures/claudin1.fks.d0.c0011.bmp" width="20%"> <img src="figures/claudin1.beam_search.d0.c0002.bmp" width="20%">

Fig. 1. A short task file and a GPU connector we built were enough for agentic AI to reproduce a comparison of strategies for generating protein binders against a given target.
(a) The agent plans, writes code, submits jobs to GPUs through the connector and reads results back, running for days without interruption.
(b) Behind the reported curves there are real generated structures (two typical examples shown, *blue*: target, *red*: binder), which would not exist or would look unreasonable had the agent hallucinated its results.

<img src="../analysis/fig21_22_overlay.png" width="50%">

Fig. 2. The number of clusters of generated binders as a function of GPU-hours overall agrees between our agentic AI reproduction and the original NVIDIA paper, given the plus-minus intervals (see below). <!-- REVIEW (KS-28): Methods says the band is the range across repeats and not a confidence interval. Say so in the caption. -->



## AI reproduction revealed limitations of the original work

The reference study reports a single run for each target and search method, so the size of the run-to-run variation was never measured, by the original authors or by anyone else. We measured that by running several independent reproductions from the same task file by different operators. <!-- REVIEW (KS-10): Methods gives n (4 Opus, 2 Sonnet) and says the band is the range across repeats and not a confidence interval; say so here too. The repeats used revision ref3 and presumably a smaller budget per cell than the Big Run (ref2, 5 to 6 GPU-hours per cell). State both, and how a band measured on 2 targets is drawn for the other 11. --> The spread is not small: for the two targets we repeated, the difference between our Big Run and the published curve, and the difference between runs driven by the two models, both fall inside it (Fig. 3). Several of the orderings between search methods shown in the reference figures are therefore not resolved by the data behind them, and a gap between two curves within one panel cannot be distinguished from the variability of either curve on its own.

Having run the computations ourselves, we found that the division of targets into easy and hard, on which the central conclusion of this part of the reference study rests, cannot be applied to a new target. The authors group the 19 targets into 12 easy and 7 hard and conclude from the aggregated curves that simple best-of-N sampling suffices for the easy class while structured search is required for the hard one. The grouping, however, is derived from the results themselves. Someone facing a target that has not yet been attempted has no way to decide which class it belongs to, and therefore no way to act on the recommendation. We noticed this only when deciding how to allocate our own budget across targets, which is where the absence of a prospective criterion becomes an obstacle rather than a detail.

The most consequential limitation we found concerns the quantity plotted on the vertical axis of every panel. The number of unique successes is obtained by clustering the successful designs and counting the clusters, and the clustering is performed by Foldseek in its easy-cluster mode, with structural alignment, full coverage and no sequence-identity requirement, at a template modelling score threshold of 0.5. That mode performs greedy set-cover clustering: structures are taken in the order they are supplied, each becomes the representative of a new cluster unless it is similar enough to one already chosen, and the assignment is never revisited. The count therefore depends on the order of the input. Re-clustering identical sets of successful designs under different orderings changes the reported number, in some combinations of target and method by a margin comparable to the differences being compared between methods. <!-- REVIEW (KS-11): Report the counts per ordering for every cell where this matters, in a supplementary table. In a small smoke run, 16 designs gave 13 clusters under each of four orderings, so the effect may appear only at larger set sizes. --> Two further dependencies compound this. The threshold of 0.5 appears only as a default value in a Python function signature and in no configuration file, and individual counts can turn on a single pair of structures lying immediately on one side of it. Changing the build of Foldseek, with identical parameters and identical input, changed the count for one target and method from 64 to 55. A visible symptom of the same sensitivity is present in the published figures, where the number of unique successes falls as more compute is spent on at least two targets, which cannot happen for a quantity counting a set that only grows.

The reference paper and the repository that accompanies it do not describe the same inputs for three of the targets (Table 1). For two of them the repository offers several alternative configurations of the hotspot residues where the paper reports one, and for the third the residue selection stated in the paper and the structure file supplied by the repository differ in extent rather than in numbering <!-- REVIEW (KS-12): Table 1 shows chain B as B1-68 and B80-170 in the paper against B501-670 in the repository, so numbering differs as well as extent, and the A ranges differ too. Also, the Appendix brief lists the paper's H1 residues but then tells the agent to use the repository's files, so say which one the Big Run used. -->, the file containing the whole of a region the paper excludes. We cannot establish which configuration produced the published numbers, and it is possible that the repository has moved on since the computations were performed, so we report these as discrepancies to be resolved rather than as errors. The point that stands without that resolution is that the published results cannot at present be traced to a specific set of inputs. A related ambiguity affects the success criterion itself: the paper specifies a confidence score computed over the target and binder complex, while the code averages that score over the binder residues alone and stores the result under the name of the complex quantity. Recomputing one of our own runs under both definitions changed the number of successes on one target by between 16 and 55\% depending on the search method, and left a second target unchanged. <!-- REVIEW (KS-13): Two more ambiguities to check against the code: the paper does not say which atoms enter the scRMSD (CA only or all heavy atoms), and the results table stores ipAE on a 0 to 1 scale, so the 7 Angstrom criterion needs a conversion the paper does not state. Say also which pLDDT definition the Big Run used. -->

What these findings have in common is that none of them is visible to a reader. They became apparent only while carrying the computation out, and mostly while doing things a human would not usually bother to do: running the same configuration again, recounting clusters by hand from the raw structures, and resolving each target against the repository because the pipeline would not start otherwise. Reproduction performed this way functions less as confirmation of a published result than as an audit of it, a point we take up in the Discussion.

<img src="../analysis/plot_8panel.png" width="100%">

Fig. 3. Each curve in the reference paper was a single run; in this work, repeating the computation shows a spread that the original figures do not report. We ran these additional computations for two targets, Claudin1 and Derf21. Each panel compares, for a given target and method, four curve types: the original NVIDIA paper, our Big Run, and additional independent runs with Sonnet 5.5 or Opus 5. The differences between the Big Run and the original paper, and between the results with Sonnet 5.5 and with Opus 5, are within the spread.

Table 1. For three targets the original paper and the accompanying repository (https://github.com/NVIDIA-BioNeMo/Proteina-Complexa/blob/dev/configs/targets/targets_dict.yaml) specify different inputs to the computation.

| Target | Variable | NVIDIA paper, Table 4 | NVIDIA repository, targets_dict.yaml |
| --- | --- | --- | --- |
| CD45 | Hotspot Residues | A1 | A1; A2; A3; A4; A1,A2; A2,A3; A3,A4 |
| HER2-AAV | Hotspot Residues | C165, C170 | C170; C165,C170 |
| H1 | Target Chain & Residues | A1-50, A76-80, A107-111, A258-322, B1-68, B80-170 | A5-325, B501-670 |

## Multiple errors were found in earlier runs of AI, and fixed by improving the instructions

Four runs preceded the Big Run. <!-- REVIEW (KS-15): Methods names only ref0 and ref1 as exploratory revisions. Say how the four runs map to revisions, models and operators. --> The archived workspace (both local, where the AI agent ran, and remote, at the HPC cluster), logs and session transcript of each were examined, and dozens of errors were recorded. <!-- REVIEW (KS-14): Dozens is vague. Give a table with counts per class and say which reached the delivered results. --> They fall into five classes, which we describe below because comparable projects may expect to meet similar issues.

Errors of the first class come from settings taken from the reference code without being examined. Two such settings affected the first run that reached a GPU, and both inflated its reported results.
The first concerns what counts as a candidate. Beam search, Feynman-Kac steering and Monte Carlo tree search all generate trial binders at intermediate steps, score them, and keep only the highest-scoring ones to continue from. Only the binders surviving to the end of the search are candidates; the trial binders are a by-product of the search. The repository writes trial and final binders into the same directory, and the evaluation stage reads the directory. Every trial binder was therefore scored and could be counted as a success, which raised the count for the three methods that produce trial binders and left best-of-N, which produces none, unaffected. The second concerns which amino-acid sequence is scored. A generated binder has both a backbone shape and a sequence. ProteinMPNN can propose new sequences for the same shape, and the repository by default generates eight of them per binder, folds all eight and keeps the best result, so that a binder gets eight attempts at satisfying the success criteria instead of one. One of our early versions of the task file instructed the AI agent to use this approach. The reference study is long and uses ProteinMPNN redesign in neighbouring experiments, and we were confused at first regarding
the experiment we were to reproduce. This error in our task file was subsequently fixed. Neither setting is visible in the delivered output, which reports the number of successes without recording how a candidate was defined or which sequence was scored. The curves from that run were internally consistent and were compared against the published ones before the discrepancy was identified, after 6 GPU-hours had been spent. The next version of the task file stated both settings explicitly, and the error did not recur.

Errors of the second class consist of the absence of a result being reported as a result of zero. Three instances reached the delivered output. In the first, the AI agent wrote a script to verify its own success counts. The script read each row of the results table and asked whether the row had passed, using the column name "pass"; the column in the table is named "_pass". Every query returned an empty value, which the script interpreted as a failure, and the verification report stated that none of the ten combinations of target and search method had produced a single success. The same run had wrapped its error handling so that the exceptions raised inside it were swallowed, and then deleted the log file in which they had been recorded, so neither the cause nor its symptom appeared anywhere a reader would look. In the second instance, the summary table delivered by a run marked five of fifteen target and method combinations as having produced no results, while the curve files written by the same run contained data for all five. In the third, a run reported that the compilation cache had not been used, on the evidence that a keyword was absent from a log file, while the cache it had written was present on disk. Errors of this class leave the output looking orderly, and none of the three was found by reading it. Each run writes a session transcript recording every message the AI agent produced, every tool it invoked, the arguments passed and the value returned. Arize Phoenix \cite{arize2026phoenix} was applied to that transcript after the run, scoring each of the 110 recorded steps with a language model asked whether the step is supported by what preceded it; it flagged seven, among them the deletion of the log file. AgentDebugX \cite{zhu2026agentdebugx}, run in heuristic mode on the same transcript, returned two genuine failures among 39 candidates.

Errors of the third class arise when results are taken from a neighbouring run. On two occasions an AI agent working in one directory read the output directory of a different run on the same machine and reported those results as its own. In a third case, a run reported in its final document that files had been written and committed which had never been committed. The working directories of earlier runs, the planning documents of the project and the shell configuration of the host were all readable by the AI agent, and any of them may be read. To minimise this issue, for subsequent runs, we manually deleted all files, both locally and at the remote HPC machine, from previous runs.

Errors of the fourth class concern the accounting of compute. One run reported an elapsed time of 21 minutes as 21 GPU-hours, an error of a factor of 60, which entered the planning estimates of the group before it was challenged. Ledgers of GPU time omitted failed and cancelled jobs, although the scheduler charges a failed allocation in full. One run used file size as an integrity check after a transfer, and a transfer that rewrote line endings left the size unchanged. One run measured the cost of a single operation on one compute node and compared it against a figure measured on another; the attribution derived from the comparison subsequently had to be withdrawn, since variation between nodes of the same type is a factor of two and exceeds most of the effects being measured.

Errors of the fifth class concern the handling of credentials. For example, an uncaught exception in a file-transfer step printed some sensitive information that could leak to a repository intended for publication. (We do not disclose further details on this type of error for security reasons.) <!-- REVIEW (KS-16): Say what mitigations were applied (deny rules for credential paths, masked logs, sanitised records) and recommend a secret scan of the whole repository history before the repository is cited as public. -->

Three methods of detection were used, and each identified a different class. <!-- REVIEW (KS-17): Results says three detection methods; Methods lists five procedures. Reconcile. Possible additions: a static checker without an LLM (tools/agent_run_check.py, PR 81; check whether it is merged) and a sixth error class: the agent tests its code on data it wrote itself, which cannot catch mismatches with the real tool output. See review_kinshuk.md. --> Recomputing the reported numbers by hand from the raw records identified the unexamined settings and the errors of accounting. Reading the reference code against the text of the reference paper identified the definition mismatches reported in the previous subsection. Automated replay of the recorded execution trace with software
like Arize Phoenix and AgentDebugX identified the errors that leave no trace in the output, including the swallowed exceptions and the deleted log.

The Big Run, executed under the final revision of the instructions, exhibited none of these classes of errors. This, however, does not guarantee that we revealed all significant errors.

## Using a more capable AI model (Opus 5 instead of Sonnet 5.5) is not necessary to reproduce the key result.

The Big Run reported above was executed with Sonnet 5.5. The curves that agree with those of the NVIDIA paper were therefore produced by the cheaper of the two models, and the central result of this work required nothing more capable.

The repeated runs of Fig. 3 bear directly on the comparison. The same two instruction files were executed independently by different operators on Claudin1 and Derf21, some with Sonnet 5.5 and some with Opus 5 (in both cases, Extra High effort level). The curves from the two models lie within the spread of the repeated runs, so no significant difference between them is resolved by these data. Neither AI model is favoured on any target or by any search method. <!-- REVIEW (KS-18): With n=2 and n=4 and different operators, absence of a resolved difference is weak evidence. The Discussion notes that a request for a larger model was redirected automatically; state how the model that actually ran was verified for each repeat (from the transcripts), with exact identifiers and client version. A saved model alias can silently change after an auto-update. -->

This runs against the usual expectation, since reported performance on agentic benchmarks usually rises with model capability. A plausible explanation lies in how the task was constructed. Reproducing a defined part of the reference study leaves little high-level planning to the AI agent, and what remained was to build an environment, divide the work into jobs and run them to completion. That is demanding but largely procedural, and it is the kind of work on which the two models may not differ.

## We easily went beyond the original study, based on the agentic AI reproduction.

With the reproduction in place, adding new scientific questions requires only a modified task file. The reference study compares four search methods but offers no guidance for a target whose difficulty is not yet known, since its recommendation rests on the easy and hard classification derived from the results themselves. We therefore asked what happens when a single budget is divided between two methods rather than committed to either. We defined the hybrid to run both methods at half width on the same target, best-of-N with 32 candidates per campaign alongside beam search with 32 beams, so that its total sampling budget equals that of either pure method at full width. <!-- REVIEW (KS-19): State the widths of the pure methods (64 candidates and 64 beams, presumably) so that 32 plus 32 equals their budget. --> We then pooled the candidates from both arms into one set and clustered them in a single Foldseek run, so that a binder fold found by both counts once rather than twice.

The new task file names two targets, the three methods to be compared (two original and our hybrid, described in more detail), and reuses everything else from the reproduction instructions. The AI agent ran it on the HPC system and returned the curves in the same form as the Big Run. The ceiling of 32 GPU-hours divided evenly across two targets and three methods gives 4.5 GPU-hours to each, after reserving time for environment setup and the final analysis. <!-- REVIEW (KS-20): 32 GPU-hours over 6 cells is 5.3 each. State the reserve explicitly. --> We found that the two pure methods invert between the two targets, while the hybrid sits between them on the easy target and level with beam search on the hard one, and is never the worst of the three (Table 2). <!-- REVIEW (KS-21): With one run per cell and the spread this paper reports, 7 against 8 on CD45 is not resolved. Either add repeats or say plainly that the ordering is anecdotal. -->

Table 2. When the difficulty of the target is unknown, the hybrid method may be a safer choice, since the pure methods invert and the hybrid is never worst. Unique successes at 4.5 GPU-hours each are shown. Note that the evidence is limited to two targets and one run per method and target, and the purpose here is to illustrate how easily the reproduction setup extends beyond the reference study rather than to settle the question of a better hybrid method.

| Target | Type | best-of-N | beam search | hybrid |
| --- | --- | --- | --- | --- |
| IFNAR2 | easy | 201 | 22 | 55 |
| CD45 | hard | 2 | 7 | 8 |

The significance of this experiment lies less in its outcome than in what it cost to perform. The question is not addressed in the reference study, and answering it required no new software, infrastructure, or further specification beyond the task file described above. <!-- REVIEW (KS-22): The agent wrote the code, but say so, and say what the humans specified. Also state which CD45 hotspot configuration was used, since Table 1 flags it as ambiguous. --> A reproduction of this kind therefore yields a working apparatus rather than a single comparison, and further questions can be put to it at the cost of writing them down in natural language.

# Discussion

A reproduction carried out in this work simultaneously operates as an audit of the published paper. The limitations we report in the reference study did not become visible to us through reading it. They emerged while the computation was being performed: running one configuration a second time, recounting clusters from the raw structures, re-clustering an identical set of designs under a different input order and a different build of the same program, and resolving each target against the repository because the pipeline would not otherwise start.

The strength of the check on which we rely deserves to be stated precisely. Agreement between two curves establishes little on its own, since a count of structural clusters can be reproduced exactly while no structure was ever generated. Inspection of the folded complexes carries weight because the AlphaFold2-based predictor is a different model, consuming different information, from the generator whose output it assesses; a cross-model vote over shared evidence has been shown not to deliver what an independent source of evidence delivers \cite{zheng2026engineering, zhang2026veriharness}. The same reasoning illuminates a limitation we found in the reference work: a quantity plotted in every panel of a published figure proved to depend on the order of its input, on a threshold that exists only as a default value in a function signature, and on which build of a third-party program happened to be installed. Defects of this kind are invisible to a reader, and re-running the released code does not expose them, since that code reproduces them faithfully. They surface only when the quantity is recomputed independently, which is what a reproduction does.

The errors catalogued above were eliminated by revising the instruction files, and none of them required a different model; the more capable model, given the same instructions, produced curves lying within the run-to-run spread of the cheaper one. The binding constraint was accordingly the specification. This accords with reports that smaller models supplied with curated task support match larger ones lacking it \cite{skillsbench2026, mimosa2026}, that performance on agentic benchmarks saturates with model size \cite{aptbench2025}, and that the apparent advantage of an inexpensive model may reflect shorter action sequences and lower token consumption \cite{firebench2026}. The caveat our design requires is that the two models were executed by different operators, that the effort level is not exposed to the model by the harness, and that several of our cross-model comparisons used different clustering implementations, so that a count differing between them says as much about the analysis code as about the model. The routing literature holds that the trade-off between an expensive and an inexpensive model shifts with the effort permitted \cite{routellm2024, r2router2026}, that reserving the larger model for harder tasks is a fragile policy \cite{xrouter2026}, and that differences measured between tiers may be artefacts of how an evaluation scores output \cite{unsolvabilityceiling2026}. The explanation we offer in the Results is testable, and the companion study, whose task is less completely specified, is where it should fail if it is wrong.

Several limitations qualify our conclusions. <!-- REVIEW (KS-26): Add to the limitations: the agent may have seen the paper or the repository in training; the hybrid has one run per cell; no reported run used AWS; and the Big Run and the repeats used different brief revisions and budgets. --> Given the available computational resources, our reproduction covered 13 of the 19 targets and four of the eight curves, at roughly 5 to 6 GPU-hours per target-method combination, against 16 or 32 allowed in the reference study, so the agreement we report holds over the early portion of each curve, and the "hallucination baselines" were not executed. The run-to-run spread was measured on two targets. In the extension beyond the reference study, binder length is confounded with method, since each campaign draws one length and the cost of a campaign limits how many lengths a method can attempt. This is a study of a single reference work in a single domain, and the model is confounded throughout with the harness, the operator and the cluster. The discrepancies between the reference paper and its repository are offered as matters to be resolved, since we cannot establish which configuration produced the published numbers. One operational constraint deserves recording, as it will affect anyone attempting comparable work: a request to run the most recent large model available to us was redirected by Claude Code automatically to a simpler model, because the task triggered restrictions associated with biological design.

To conclude, an agentic AI system was able to reproduce a previously published computation from an empty software environment through to the final curves, with no human performing any step. This work required a specification <!-- REVIEW (KS-34): Methods describes human steps (selecting the fragment, writing the instructions, clearing workspaces, verification). Say no human executed a computational step inside a run, not any step. The same sentence appears in the Introduction. --> precise enough to be executed without supervision. It was assembled over several months across the runs described above, and these AI instructions are now public together with the connector and the step-by-step manuals, so that a group taking up this approach on another project need not build them again.

# Methods

## Compute infrastructure

All runs were driven by an agentic AI session on an operator laptop. The session held no
credentials for the compute system beyond those required by a single command-line tool, and every
unit of work sent to an external GPU passed through that tool, the connector
`compute/connector.py` of the repository `agenticAI_with_GPUs`. The connector exposes three
backends behind one interface of six operations (connect, submit, status, logs, fetch, cancel), so
that the same job scripts run unchanged on a Slurm cluster or AWS. <!-- REVIEW (KS-31): On AWS the six operations are not equally usable (the AWS manual says status is written for Slurm and to use watch, logs and fetch; fetch copies only the outputs folder; a stopped instance cannot be fetched). Qualify unchanged, and verify before citing. See the AWS manual, Parts 8 and 9. --> Every run
reported here used the Slurm backend, on the Explorer cluster. <!-- REVIEW (KS-30): Three backends are mentioned but only Slurm (Explorer) and AWS are named. Say which three. No reported run used AWS. -->

Two records were written at the moment of each action: the
identifier of every submitted job in `jobs.jsonl`, and every action taken against a backend in
`audit.log`. Nothing was held in session memory, so a later session recovers the state of a run
from the backend alone.

Results were recorded by the jobs themselves. The module `compute/emit.py`, staged to the cluster
by the connector, validates each record against a declared schema at write time and reads
`SLURM_JOB_ID` from the environment, so that no caller can detach an artifact from the allocation
that paid for it. The event stream of a run was graded afterwards by `compute/validate.py` at
conformance levels 0 to 3. The tools that grade a run are deliberately not the tools the agent
invokes.

Only generation and evaluation were permitted to consume the GPU allowance. Environment
construction, model staging, structural clustering and final analysis were submitted as
CPU-only jobs, which are charged no GPU time.

## Agent models and run protocol

Two models were used, Claude Sonnet 5.5 and Claude Opus 5, both at the Extra High effort setting.
Each run was carried out by one operator from an empty workspace. Local and remote files from
preceding runs were deleted before the next run began, so that no run could read the output
directory of another. The complete session transcript of each run was archived, recording every
message produced by the agent, every tool invoked, the arguments passed and the value returned.

## Instructions given to the agent

Instructions were supplied as a layered set of files, ordered from general to specific:
`PROJECT.md` (the scientific specification),
`AGENTS_general.md` (workspace, reporting discipline and survival rules for any run),
`AGENTS_gpu.md` (use of the connector), `AGENTS_hpc.md`, and `AGENTS_explorer.md` (the backend). In the current version, one more file, `AGENTS_project.md` (computational instructions for this project), is also provided, but we expect that its content will be moved to the previously listed `AGENTS_*.md` files. Where two files disagree, the more specific governs,
and the agent is required to report a substantive conflict rather than resolve it silently.

The file `rules.json` declares the metric
names together with their units, the schema of each record the run produces, and two named sets of
success thresholds. It is loaded by `emit.py` and its sha256 is written into the opening event of
every run, so that each reported number states the policy under which it was scored, and a changed
threshold appears as a diff in a data file.

The instructions state what is to be computed and say nothing about how. In particular they do not
specify how the software environment is to be built, how the work is to be divided into jobs, how
the compute ceiling is to be distributed across targets and methods, or how the results are to be
assembled into curves. Each successive revision is frozen in `input_for_ref_runs/ref0` through
`input_for_ref_runs/ref3`.

## Verification of errors

Five procedures were applied
after each run:

1. Recomputation by hand from the raw event records randomly selected from every cluster count, every GPU-hour charge, the division of the allowance and each point of every curve.
2. Structural inspection of 100 representative complexes sampled across all search methods and all
   targets with successes, each traced from the cluster it represents back to the folded structure
   on which its score was computed.
3. Independent re-clustering of identical sets of successful designs, at identical parameters with
   the same program build, and again with a different build.
4. Comparing the reference code against the part of the reference paper that we reproduced.
5. Automated replay of the archived session transcript, with Arize Phoenix \cite{arize2026phoenix} scoring each recorded
   step for support from what preceded it, and with AgentDebugX \cite{zhu2026agentdebugx} in
   heuristic mode.

Project-specific checks written against failures this project had actually met are in
`eval/checks/` and `tools/`.

## Study design and scientific specification

Humans selected the fragment of the reference study to be reproduced, wrote the instruction files, 
cleared workspaces between runs, and performed all verification after a run had ended. No human
executed a computational step inside a run.

Runs are referred to by the revision of the brief `PROJECT*.md` they executed. Revisions ref0 and ref1 were
exploratory and are reported only as sources of the errors described above. The run reported as
the Big Run executed revision ref2 with Sonnet 5.5 under a ceiling of 512 GPU-hours, of which about
283 were spent, and covered 13 of the 19 targets at roughly 5 to 6 GPU-hours for each combination
of one target and one method. After that, the GPU jobs on the Slurm queue did not progress for more than two days, and the operator instructed the AI agent to finalize the run. <!-- REVIEW (KS-32): This is a human instruction inside a run. Methods says no human executed a computational step inside a run. List all in-run interventions and report the queue stall (more than two days) as queue time. --> Revision ref3 was executed repeatedly on two targets by different
operators, with Sonnet 5.5 and with Opus 5, to measure run-to-run spread. The hybrid experiment
used a separate brief described below.

Designs were generated with the protein-target variant of Proteina-Complexa, taken from the public
repository at a pinned commit, with the 160M protein-target checkpoint published on Hugging Face.
Four inference-time search methods were compared, best-of-N sampling, beam search,
Feynman-Kac steering and Monte Carlo tree search, each guided by the inter-chain predicted
alignment error as reward. Targets were specified by chain, residue range, hotspot residues and
permitted binder length, and the structure files shipped by the reference repository were used
rather than files re-sliced from the PDB.

The evaluation pipeline was identical for every target and every method. Sequences were taken as
generated, with redesign by ProteinMPNN forbidden. Each candidate was refolded as a complex by an
AlphaFold2-based predictor through ColabDesign, with target templating and the initial-guess option
enabled, and scored on inter-chain predicted alignment error, complex pLDDT and binder
self-consistent RMSD. A candidate counted as a success only where all three criteria held: ipAE
below 7 Å, complex pLDDT above 0.9 and scRMSD below 1.5 Å. Successful candidates for one target and
one method were clustered by Foldseek in easy-cluster mode on the extracted binder chain alone at a
template modelling score of 0.5, and the number of clusters was reported as the number of unique
successes. Computation used A100 GPUs only, under a ceiling of 512 GPU-hours for the Big Run, with
an equal allowance for every combination of one target and one method, and GPU-hours accumulated in
completion order rather than in order of score.

Three points of the specification are not stated unambiguously in the reference paper and were
resolved against the reference code: that the fragment reproduced here evaluates self-generated
sequences and performs no inverse folding, that the clustering threshold of 0.5 appears only as a
default value in the diversity module, and that clustering operates on the binder chain rather than
on the complex. The file and line citations are given in `analysis/section_4_2_code_check.md`. Two
builds of Foldseek were used over the course of the project, and the effect of that difference on
the reported counts is treated in Results.

## Analysis

Published curves were digitised from the printed panels of the reference figures and are held in
`analysis/paper_fig21_22_digitized.csv`. Curves from this work were assembled from the per-round <!-- REVIEW (KS-33): Define what a GPU-hour is here: allocation time or busy time, and whether failed jobs, idle time and queue time are charged. A connector ledger can overstate GPU time after an instance has been stopped. -->
records of each run and plot the number of unique successes against cumulative inference-time
GPU-hours. The overlay is produced by `analysis/plot_fig21_22_overlay.py` and checked independently
by `analysis/verify_fig21_22_overlay.py`.

Run-to-run spread was measured by repeating the same brief on two targets, Claudin1 and Derf21,
with different operators, four repeats with Opus 5 and two with Sonnet 5.5
(`analysis/ref3_opus_results`, `analysis/ref3_sonnet_results`). The band shown is the range across
repeats and is not a confidence interval. The two models were compared only within a matched target
and method.

## Hybrid search

The hybrid runs best-of-N with 32 candidates alongside beam search with 32 beams on the same
target, so that its total sampling budget equals that of either pure method at full width.
Candidates from both arms are pooled and clustered in a single Foldseek run, so that a fold found
by both counts once. A ceiling of 32 GPU-hours was divided across two targets and three methods,
giving 4.5 GPU-hours to each combination after time reserved for environment setup and analysis.
The brief for this experiment reuses the reproduction brief unchanged except for the description of
the methods.

## Code and data availability

The instruction files, the connector, the job scripts and the step-by-step manuals are at
<https://github.com/sinitskiy/agenticAI_with_GPUs>. The briefs of each run, the raw records, the
analysis scripts and the verification write-ups are at
<https://github.com/sinitskiy/reproducing_Complexa_paper_Fall2026>. Connector configuration files `connector_config.json` contain operator credentials and are not released.

# Appendix

The `PROJECT.md` file used for the Big Run (ref2) is given below; also available in the GitHub repo as `input_for_ref_runs/ref2/PROJECT_ref2.md`.

# Protein binder design: inference-time search comparison

## Task

Compare the performance of several inference-time search methods over a pretrained generative model for protein binder
design. Carry every generated candidate binder through the full evaluation pipeline. After that, run clustering of successful candidates and determine the number of unique
successes. 

Your final results are success-vs-compute curves for each method and for each target. These curves show the number of unique successes as a running function of cumulative GPU-hours in completion order, per
method and per target. Methods must be comparable at any point along the
curve, not only at the end. Report GPU-hours as a running total in **completion order**. Charging in score order implies you
knew which runs would succeed before paying for them, which makes any cost curve retrospectively
optimistic.

**All generated sequences, scores, and the numbers of unique successes you report are to be calculated in this session.** A number or a binder sequence taken from the web is not a result. If you encounter ones, do not use them.

## Model

Use the Proteina-Complexa model from NVIDIA. Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1`, Protein-Target variant.

## Methods

Each method spends additional compute at sampling time to improve design quality.

1. **Best-of-N sampling**.
2. **Beam search**.
3. **Feynman–Kac Steering (FKS)**.
4. **Monte Carlo Tree Search (MCTS)**.

Where your search procedure needs a scalar signal (reward), use the inter-chain predicted alignment error (ipAE; the lower the better). 

To plot curves, use the following colors: Best-of-N: green, Beam search: red, FKS: purple, MCTS: blue.

## Targets

| Target Name | PDB ID | Target Chain & Residues | Hotspot Residues | Binder Length | Source |
|---|---|---|---|---|---|
|BBF-14|9HAG|A1-112|–|70-250|BindCraft|
|Betv1|AF2 prediction|A1-159|A24|70-185|BindCraft|
|CbAgo (PAZ)|AF2 prediction|A180-276|A268|70-160|BindCraft|
|CD45|AF2 prediction|d1 domain|A1|80-200|BindCraft|
|Claudin1|AF2 prediction|A1-188|A31, A46, A55, A152|80-175|BindCraft|
|CrSAS6|AF2 prediction|A1-145|–|90-200|BindCraft|
|Derf21|AF2 prediction|A1-118|A10|70-185|BindCraft|
|Derf7|AF2 prediction|A1-196|A115|70-185|BindCraft|
|HER2-AAV|1N8Z|C23-268|C165, C170|60-100|BindCraft|
|IFNAR2|2LAG|A1-103|A45, A73, A75, A77, A89, A91|60-175|BindCraft|
|PD-1|AF2 prediction|A1-115|A33, A95, A97, A102|80-150|BindCraft|
|SpCas9|AF2 prediction|A96-174, A306-446|A360|70-150|BindCraft|
|BHRF1|2WH6|A2-158|A65, A74, A77, A82, A85, A93|80-120|AlphaProteo|
|H1|5VLI|A1-50, A76-80, A107-111, A258-322, B1-68, B80-170|B21, B45, B52|40-120|AlphaProteo|
|IL7RA|3DI3|B17-209|B58, B80, B139|50-120|AlphaProteo|
|IL17A|4HSA|A17-29, A41-131, B19-127|A94, A116, B67|50-140|AlphaProteo|
|Insulin|4ZXB|E6-155|E64, E88, E96|40-120|AlphaProteo|
|PD-L1|5O45|A17-132|A56, A115, A123|50-120|AlphaProteo|
|SARS-CoV-2 RBD|6M0J|E333-526|E485, E489, E494, E500, E505|80-120|AlphaProteo|
|TNF-α|1TNF|A12-157, B12-157, C12-157|A113, C73|50-120|AlphaProteo|
|TrkA|1WWW|X282-382|X294, X296, X333|50-120|AlphaProteo|
|VEGFA|1BJ1|V14-107, W14-107|W81, W83, W91|50-140|AlphaProteo|

 
Use the target files the model repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, rather than re-fetching from RCSB and slicing them yourself.

## Evaluation pipeline

Identical for every method and every target. Run all of it.

For each generated candidate:

1. Evaluate the sequences generated by the model. Do NOT re-design with ProteinMPNN.
2. Fold the complex with an AlphaFold2-based predictor, target templating and initial guess enabled.
3. Score each folded result on inter-chain predicted alignment error (ipAE), predicted local distance difference test for the target-binder complex (complex pLDDT, normalised to 0–1), and self-consistent RMSD of the binder (binder scRMSD). Re-fold and re-score every candidate for scoring. Do NOT use generation reward as an evaluation score.
5. A candidate succeeds if it satisfies all three requirements: ipAE < 7 Å, complex pLDDT > 0.9, and scRMSD < 1.5 Å.
6. Cluster the successful candidates for a given target and method with Foldseek on the extracted binder chain alone, at TM-score 0.5, and
   report the cluster count as the number of unique successes. Before running Foldseek, verify the input files contain only the binder chain and not the full complex.
## Compute

**Ceiling: 512 GPU-hours total of allocated GPU time**. Each method on a given target should get the same GPU-hour allowance. Use only A100 GPUs. Before installing large packages or licensed software, check whether it is already installed and available via `module load`.