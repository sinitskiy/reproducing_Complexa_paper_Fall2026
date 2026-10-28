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
