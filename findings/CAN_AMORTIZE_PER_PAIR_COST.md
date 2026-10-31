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

---

## The measurement, and what it changed about the question

Jiahe Cao, 2026-10-31. Three GPU jobs, 1.69 GPU-h in total: 11510388 (d4055), 11511143 and
11511144 (both d4052). Raw stdout in `tools/fixed_cost/raw/`, analysis in
`tools/fixed_cost/analyse_three_runs.py`.

### The headline number was an artefact, and finding that out was an accident

The first job showed what looked like a large per-job cost: its opening invocation at
`REP=1` took **1243 s** while three later invocations at the same `REP=1` took 113, 178 and
163 s. A difference of about 1080 s, 0.30 GPU-h, paid once.

Two jobs then ran by mistake. An `sbatch` that reported

    Batch job submission failed: Unexpected message received

had in fact submitted, and the retry made a second job. They landed on the same node
sixteen minutes apart, which is a control nobody would have thought to build:

| job | node | started | files last read | first `REP=1` |
|---|---|---|---|---|
| 11510388 | d4055 | 21:20 | 2026-10-19, eleven days | **1243 s** |
| 11511143 | d4052 | 22:06 | eleven days on this node, 46 min on the filesystem | **462 s** |
| 11511144 | d4052 | 22:22 | sixteen minutes, by 11511143 | **83 s** |

The term decays with how recently the same files were read, and on the warmest start it is
gone — 11511144's first invocation was *faster* than its own later ones. An intrinsic
per-job checkpoint load and JAX compile would have cost the same in all three. **It is a cold
file cache, not a standing cost.**

### What the invocations actually cost once that is removed

Dropping each job's first invocation leaves 27, of which two are discarded on clock evidence
rather than for being large: 11511143's ninth and 11511144's fourth overlap for 380 s — 96%
of the shorter — while both jobs held their own GPU on one node. Two slow invocations in two
jobs in the same six minutes is contention, and it inflates both, so the 83 s first call
survives it rather than being produced by it.

On the remaining 25, least squares on `wall_s = F + m·REP` gives

    F = 131 s      m = 1.2 s per additional candidate

Candidate count is no longer confounded with invocation order here, which is what the
existing data could not offer. The fit is weak in the way that matters: at `REP=1` the
invocations run 91–195 s, and `REP=16` sits at 122–206 s. **Sixteen times the candidates
costs less than the scatter between two identical invocations.** Nearly all of an invocation
is fixed.

### The number does not transfer to the estimate it was meant to inform

`runs/2026-10-19-sonnet55/workspace/results/stage_stats.csv` holds 13 `tr_indep` generate
invocations at the same target, binder length, algorithm and 16 candidates. They took
**55–67 s** each. Mine took 122–206 s.

The hardware is not the explanation. Week 6 ran on d4053/d4054/d4055 with
`cpu=8, gres/gpu=1, mem=64G`; these ran on d4052 and d4055 with the same allocation. Same
node family, same request, same configuration, and a factor of two to three in wall time
between two software environments. `/scratch/$USER/hw6run/env/.venv` is a separate build from
the one that run used, and nothing read so far says why they differ. **Flagged, not
resolved.** Until it is, `F = 131 s` describes this environment and is an upper bound for
the other.

### What week 6's own data bounds, with no assumptions borrowed from either

A whole invocation is an upper bound on its own fixed part. The shortest complete `generate`
invocation in that run took 55 s and the shortest complete `evaluate` took 79 s, over 186 of
each:

    186 x 55 + 186 x 79 = 25015 s = 6.95 GPU-h = 30.0% of the 83328 s staged

So **fixed cost is at most 30% of that run**, and the true figure is below it, because those
minima also contain sampling. That is the fraction this document's Recommendation asked for,
read off committed data rather than estimated.

### What this does to options 1 and 2

**Option 1, batching pairs into one job, does not avoid F.** `complexa generate` is a fresh
CLI subprocess on every invocation — this document's own finding, and the reason the week-6
first-chunk check came back flat at a median excess of 2 s. F is paid per *invocation*, and
putting more pairs in one *job* does not reduce the invocation count. Avoiding it means
batching pairs into one invocation, which is a larger change than the option describes and
should be costed as one.

**A third option the list did not have.** The 1080 s transient is per node-visit, not per
job, so it is avoided by keeping consecutive work on a node that has already read the files
— nothing to build, and worth up to 0.30 GPU-h on the first job after an idle spell. It is
also why a single short job run after a long gap will report a per-invocation cost several
times the truth, which is a trap for anyone repeating this measurement.

**Option 2 is still untested, and the control reported here as evidence was void.** Phases 3
of 11511143 and 11511144 set `JAX_COMPILATION_CACHE_DIR` and both reported `0 files` in it
afterwards. That reads like "nothing to cache". It is not that: every invocation in those
jobs carried `++generation.reward_model=null`, copied from `tr_indep.sbatch` to hold the
configuration fixed, and with the reward model off the path is PyTorch end to end —
`grep -ic jax` over the generate logs returns 0. The only JAX in the project is
`rewards/alphafold2_reward.py`, reached through the default reward model that beam-search,
fk-steering and mcts use and that independent and refinement switch off. The experiment held
a variable fixed at the one value that removes the effect. `tools/fixed_cost/41_jax_cache.sbatch`
repeats it with the reward model on; its result goes below this line when it lands.

---

## Correction and completion, 2026-10-31

Two more jobs, 0.49 GPU-h together: 11512852 (d4053, 512 s) and 11513040 (d4055, 1263 s).
Grouped by `tools/fixed_cost/by_node.py`, raw stdout beside the first three.

### The section above blames the wrong thing, and this replaces it

"The number does not transfer" says the two-to-threefold gap is "between two software
environments", and names `/scratch/$USER/hw6run/env/.venv` as a separate build from week 6's.
**That is wrong.** The same venv, run on a different node, lands inside week 6's range.

Every REP=1 invocation measured this week, each job's first dropped against the cold-cache
transient:

| reward model | d4052 | d4053 | d4055 |
|---|---|---|---|
| on | — | **65 s** (n=4) | **133 s** (n=3) |
| off | 120 s (n=12) | — | 138 s (n=6) |

With the configuration held fixed, **d4055 costs twice d4053**. And the direction settles it:
the reward-model-on arm is the one that does *more* work, so if the venv were slow, d4053's
reward-on invocations could not be the fastest thing measured all week.

Week 6's own `tr_indep`, the 55–67 s run this document compared against, was job 11249241 on
**d4053**. So that comparison was d4053 against d4052 and d4055 from the start. Twelve days
apart, out of two different builds, d4053 gives 55–67 s and 59–77 s. The node tracks; the
environment does not.

Whether it is the hardware or who else is on it is **not separated here, and probably cannot
be from outside**. `sinfo` reports d4052, d4053 and d4055 all `mixed`. 11513040 printed its
own node's queue on startup and found six other users' jobs sharing it — 16, 8, 8, 8, 8 and
6 CPUs, seven GPUs between them. None of these measurements was ever taken on a quiet node,
including the three the section above is built on.

**What this costs the section above.** `F = 131 s` is a d4052/d4055 figure and should be read
as one. On d4053 an entire reward-on invocation runs 59–77 s, so F there is below that, which
agrees with the ≤55 s that week 6's own data already bounded it by. The 30.0% upper bound is
unaffected: it is computed end to end from `stage_stats.csv` and borrows nothing from here.
The cold-cache finding is unaffected too — it was three first-calls against their own jobs'
later calls, never a cross-node comparison.

**The rule this leaves behind.** A per-invocation cost on this cluster is not reproducible
across nodes to better than a factor of two. Any such figure has to name its node, and a
fixed-cost measurement taken on one node cannot be used to plan a budget that will run on
another. That is a larger caveat than the one the section above was trying to make.

### Option 2 works, and is worth about 2%

Job 11512852 repeated the JAX-cache control with the reward model on, which is what the
earlier attempt failed to do. The cache populated — 1 file, 928 KB — so JAX did compile and
the earlier "0 files" was the configuration, as suspected.

| | invocations | median |
|---|---|---|
| `JAX_COMPILATION_CACHE_DIR` set, cache warm | 59, 59 | **59 s** |
| unset | 71, 77 | **74 s** |

The populating call cost 83 s, more than either arm, which is what writing 928 KB of compiled
graph looks like. The arms were interleaved — an uncached call sits between the two 59 s
cached ones — so a warm-up drift over the job cannot produce this.

**15 s per invocation, 20%.** The compile is once per process, so an arm that calls the reward
model many times inside one invocation saves the same 15 s as one that calls it once. Only
beam-search, fk-steering and mcts use the reward model; in week 6 those were 105 of the 186
generate invocations. So:

    105 x 15 s = 1575 s = 0.44 GPU-h = 1.9% of that run's 83328 staged seconds

Real, one line of configuration, and small. Worth enabling and not worth planning around.

### One measurement that was not the point and is worth keeping

11513040 ran reward-on against reward-off inside one job on one node, minutes apart, which
nothing before it had done. The AF2 reward model costs **+21 s per invocation**, 133 s against
112 s. That is the first clean figure for what the reward model itself costs, and it is small
enough that the choice between search methods should not be made on it.

### A note on detecting whether JAX ran

41_jax_cache.sbatch greps each `generate.log` for `jax` and reported "no generate.log mentions
jax" in the same run that produced a 928 KB compilation cache. The text detector is useless
and the file count is the evidence. Anyone repeating this should count cache files, not grep
logs.
