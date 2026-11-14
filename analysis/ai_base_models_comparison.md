# AI base model comparison: Sonnet 5.5 Extra High vs. ref0_2026-11-06

## What this covers
Round 1 of a Sonnet 5.5 Extra High run (full results: runs/2026-11-12-sonnet55-extrahigh/).
Compared against Anton's ref0_2026-11-06 run, using whatever ref0 data
already exists in this repo. Round 1 is interim: one slice per method-target
pair, one seed, and the run is not finished.

## Recommendation for ref1
Run Sonnet 5.5 Extra High, on practical grounds rather than a measured
advantage. One interim round (2.72 of 30 GPU-hours) cannot rank models, and
analysis/Analysis_week6.md says the same of its own single run.

In round 1 the pipeline ran end to end on both targets and all three methods,
with strict-pass designs on both, and emit.design, emit.score and emit.job_cost
were exercised and recorded in the run folder (cluster, curve and run-end
records are still to come); Error 12 in analysis/errors_found_in_AI_results.md
found no earlier run recording through emit. The run was not trouble-free: one
job failed through the run's own script, and the open findings are in
runs/2026-11-12-sonnet55-extrahigh/KEY_FINDINGS.md. Two stage-control mistakes
found here are proposed as brief rules S23 and S24 in agenticAI_with_GPUs PR #14,
with main-repo PR #15 moving the submodule pin. Both are unmerged, so ref1 can
avoid them once they land.

Cost is not measured: analysis/Analysis_week6.md calls Sonnet 5.5 the cheaper
model but records no token or dollar figures, and neither does this run.

## Caveat on comparability
Project brief: this run's PROJECT.md is byte-identical to PROJECT_ref0.md
(sha256 20de318f11aa2328cfad54c60196a2a4e3a4099b310b3ea404d5883971e21a1b).
It is not the current PROJECT.md in main (sha256 starting f855130ebf06, changed
in a74b895 on 2026-11-12), which differs from PROJECT_ref0.md only in its
Evaluation pipeline section. So the two runs share the project brief, and
PROJECT_ref0.md lists CD45 and TrkA as targets (lines 53-54).

AGENTS side: packaged differently, and not diffed here. Files in this repo cite
AGENTS_ref0.md (357 lines) for ref0; this run used AGENTS_project.md plus
AGENTS_general.md, AGENTS_gpu.md and AGENTS_hpc.md. Whether the rules differ in
content is not established.

Model and harness: no repo file read for this comparison states which model or
harness produced ref0_2026-11-06.

Subtask 8: plans/subtasks9.md:23 says only "Run the latest version with Sonnet
5.5 Extra High". If "latest version" means the current PROJECT.md, this run used
an older brief (above). No tracked file states any further requirement, such as
which PROJECT file to use or cleaning /scratch and /home on Explorer, so none is
claimed here. For the record, this run worked under its own run-unique scratch
root, did not clean existing content in /scratch or /home, and deleted only
directories it had created itself.

## ref0_2026-11-06: what exists in this repo
Checked analysis/errors_found_in_AI_results.md,
analysis/manual_verification_of_scoring_and_clustering.md, and every other
file in main mentioning ref0_2026-11-06. None gives a per-method success count
or a CD45 result. Only TrkA is named in those files; CD45 is not mentioned in
connection with ref0 there, so whether ref0 ran CD45 is not stated in the repo.
What exists is error analysis (a clustering discrepancy, a column-indexing
investigation, one worked scoring example) and these figures:

- Scored designs per cell
  (analysis/manual_verification_of_scoring_and_clustering.md:155):
  trka_bestofn went from 128 to 208 after extra rounds ran; trka_beamsearch
  stayed at 272.
- ipAE (same file): one headline TrkA value of 3.906 A, a stored 0.126000, whose
  design was not located (lines 89, 145); and one worked example, a round-2
  design whose eight per-sequence values are 0.153, 0.141, 0.126, 0.138, 0.352,
  0.214, 0.136, 0.123, with the stored scalar 0.123 being the minimum (lines
  136-140). The file also says ipAE and complex pLDDT cannot be recomputed from
  the archive (line 245). No distribution is given.
- Clustering, one TrkA cell (trka_beamsearch__mpnn): the committed clustering
  has 16 representatives over 150 members; a recount with the run's own Foldseek
  binary and logged command gives 14, and the early and v2 harvests also
  reported 14 (analysis/errors_found_in_AI_results.md, Error 11, lines 232-281).

The 14-versus-16 figures are not directly comparable with this run's cluster
counts. ref0's logged command is foldseek easy-cluster -c 0.8 -e 0.001
--min-seq-id 0.0 on the 150 binder-only PDBs of that cell (file names carry an
mpnn_seq index, so the inputs appear to be per-sequence structures); it sets no
--alignment-type or --tmscore-threshold. This run clusters one generated binder
chain per design with at least one strict pass, with --alignment-type 1
--cov-mode 0 --min-seq-id 0.0 --tmscore-threshold 0.5 (0.5 is the headline; 0.7
and 0.9 are sensitivity). The inputs, the Foldseek settings and the unit
differ.

## Sonnet 5.5 Extra High, round 1 (this run)
Designs with at least one strict pass / finals, CD45 and TrkA, 3 methods, one
round. A design counts when at least one of its evaluated sequences (the native
sequence or any of 8 ProteinMPNN redesigns) has ipAE < 7 A, complex pLDDT > 0.9
and binder scRMSD < 1.5 A. These are not success rates per sequence and not
unique successes.

CD45: best-of-n 1/40, beam search 5/16, FK steering 0/16
TrkA: best-of-n 20/60, beam search 12/16, FK steering 14/16

Raw and unique counts diverge for the searches. Foldseek clusters at TM 0.5
(interim, from a read-only pass on a copy of the records, not yet recorded in
the run folder), best-of-n / beam search / FK steering: CD45 1 / 2 / 0, TrkA
15 / 2 / 4. The finals differ in count per method (best-of-n 40 samples on CD45
and 60 on TrkA, beam search and FK 16 finals) and the fill levels differ, so
round 1 does not rank the methods.

2.72 of 30 GPU-hours used (1.90 production round 1, 0.82 calibration). Full
detail: runs/2026-11-12-sonnet55-extrahigh/.

## Conclusion
Can't say how this run compares with ref0_2026-11-06. The repo holds no ref0
per-method success counts or unique-success counts to compare against, ref0's
model and harness are not stated in the files read, and this run is interim
(round 1, one seed). The project brief (PROJECT.md) was the same, but the
AGENTS packaging, the clustering settings and the units of the available figures
differ. A real comparison would need ref0's own summary numbers (from the
ref0_2026-11-06 archive, or from Anton), computed the same way as this run's.
