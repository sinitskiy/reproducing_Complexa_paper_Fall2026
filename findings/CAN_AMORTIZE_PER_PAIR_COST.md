# Can the per-pair fixed cost be amortised?

subtasks7 §3.1b. Checked against prod_TrkA_indep.sbatch and prod_TrkA_beam.sbatch
(runs/2026-10-25-opus5-complexa-v4), with a full-repo search for JAX_COMPILATION_CACHE.

## Finding: not with the current harness, and nothing is amortising it passively either

Each production job is a fully separate SLURM allocation. `complexa generate`, `filter`,
`evaluate` and `analyze` are invoked as fresh CLI subprocess calls inside one job's script;
`generate` passes `++ckpt_path` and `++autoencoder_ckpt_path` explicitly on every invocation,
reloading the checkpoint and rebuilding whatever JAX-compiled graph is needed, from scratch,
every job. No job hands off a loaded model or compiled graph to the next; the GPU allocation
is torn down at job end.

Checked whether JAX's own persistent compilation cache (`JAX_COMPILATION_CACHE_DIR`) might
already be amortising the compile cost passively, without any harness change. A full-repo
code search for `JAX_COMPILATION_CACHE` returns zero matches — it is not configured anywhere
in env.sh, any sbatch script, or any config yaml. So nothing is currently reusing the
compiled graph across jobs, by design or by accident.

95 pairs (or 15, at current scope) therefore pays this cost 95 (or 15) times, by construction.

## What would be needed to amortise it

1. **Batch multiple pairs per job.** Rewrite the harness to loop over several
   `(target, method, seed)` combinations inside one job, calling Complexa's Python API
   directly (bypassing the per-invocation CLI) so checkpoint load and JAX compilation
   happen once per job rather than once per pair.
2. **Enable JAX's persistent compilation cache** (`jax.config.update(
   "jax_compilation_cache_dir", ...)` or the equivalent env var), pointed at a shared
   `/scratch` location. This is the cheaper of the two options — no harness restructuring,
   just a config addition — and may capture most of the compile-time savings on its own,
   though not the checkpoint-load cost, which JAX's cache does not cover.
3. **A persistent model-serving process**, shared across job submissions — a larger
   infrastructure change, out of scope here.

## What we could not yet measure

Quantifying the savings requires isolating fixed cost (checkpoint load + JAX compile) from
variable cost (sampling time, which scales with `nsamples`). The `STAGE_TS GEN_start`/
`GEN_end` markers in the current scripts bracket the entire `generate` call and do not
separate the two.

## Recommendation

Try option 2 first — enabling JAX's compilation cache is a one-line config change with no
harness restructuring, and should be tested before committing to option 1's larger rewrite.
Instrument one job to log a timestamp immediately after model/checkpoint load completes,
separate from the existing STAGE_TS markers, to measure how much of the ~67–94 GPU-hour
estimate is fixed cost versus sampling time — this tells us whether amortising is worth the
engineering effort at all before investing further.

---

## Why no committed run answers this, and where the measurement now lives

Added by Jiahe Cao, 2026-10-30, against
`runs/2026-10-19-sonnet55/workspace/results/stage_stats.csv` (372 rows, 15 jobs, per
chunk and stage, with `wall_s` and `candidates` on every row).

The confound is in the job design, not only in the markers. Every job in that run held a
single distinct value of `candidates` — 16 for independent sampling, 8 or 12 for beam and
FK, 3 or 4 for MCTS, 6 for refinement. Within a job, `wall_s = F + m·candidates` is then
one equation in two unknowns and no regression on the committed data can separate them.
Across jobs the method changes together with the candidate count, so `m` is not shared
either. The recommendation below therefore cannot be short-cut by re-reading an existing
run; it needs a job that varies the candidate count with everything else fixed.

Two further checks confirm the cost is not sitting somewhere else in that data:

* Time inside a job but outside any staged work is a median of 22 s, 0.4% of wall,
  0.096 h summed over the fifteen jobs. The fixed cost is inside the stage timers, not
  beside them.
* The first chunk of a job carries no systematic penalty over the rest: median excess
  2 s, range −146 to +166 s, 7 of 15 negative. That is what a per-invocation cost looks
  like when every chunk pays it — which is this document's own finding, that `complexa
  generate` is a fresh CLI subprocess on every invocation.

`tools/fixed_cost/` holds the job the Recommendation asks for. Target, method, binder
length, seed and precision are held at the values `tr_indep.sbatch` used in that run, and
only `nrepeat_per_sample` varies, over {1, 2, 4, 8, 16}, under a 1.0 GPU-h budget guard.
It carries the control case option 2 needs: three REP=1 invocations with
`JAX_COMPILATION_CACHE_DIR` set against three without, so a small F can be read as
"nothing to cache" rather than "the cache is already working". Claimed as subtasks8 §6.1.
Not yet run; this section records the method, not a result.
