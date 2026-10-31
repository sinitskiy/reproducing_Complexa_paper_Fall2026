# Per-invocation fixed cost

Answers the open question at the end of
[`findings/CAN_AMORTIZE_PER_PAIR_COST.md`](../../findings/CAN_AMORTIZE_PER_PAIR_COST.md):
how much of a job's GPU time is checkpoint load plus JAX compile (fixed cost `F`), and
how much is sampling (`m` per candidate). subtasks8 §6.1.

That number decides whether either amortisation option in that document is worth
building, and it feeds the budget question `COST_OF_19_TARGETS.md` leaves open — 67–94
GPU-hours for the nineteen targets against a standing ceiling of 30.

## Why it needs a new job

No committed run can answer it. In `runs/2026-10-19-sonnet55`, every job held a single
distinct candidate count, so `F` and `m` are exactly confounded within every job. The
addendum in `CAN_AMORTIZE_PER_PAIR_COST.md` gives the counts and the two checks that rule
out the cost sitting anywhere else in that data.

## Design

`wall_s = F + m·candidates`, fitted by holding everything else fixed and varying only the
candidate count. Target `33_TrkA`, binder length 67, `single-pass` with
`reward_model=null`, fp32-tf32allowed — the values `tr_indep.sbatch` used in that run, so
`F` is measured on a configuration this project has already characterised at 3.79 s per
candidate. Seeds start at 20000, outside that run's 10000 range, so these are new samples.

| phase | what it runs | what it gives |
|---|---|---|
| 1 | `nrepeat_per_sample` ∈ {1, 2, 4, 8, 16}, one fresh `complexa generate` each | the fit: `F` and `m` |
| 2 | three more at REP=1 | the noise floor on `F` |
| 3 | three at REP=1 with `JAX_COMPILATION_CACHE_DIR` set | the control case |

Phase 3 is why phase 2 exists. Without a cached arm to compare against, a small `F` does
not distinguish "the persistent compilation cache is already doing the work" from "there
is little compile time to cache", and those point at opposite next steps. Option 2 of
`CAN_AMORTIZE_PER_PAIR_COST.md` is a one-line config change, so it is worth knowing which
before anyone builds option 1.

## Running it

Submit through the connector, with the flags used for that run's pair jobs; `gpu-short`
is enough, the budget guard stops the job before 1.0 GPU-h.

```
python connector.py submit 40_fixed_cost.sbatch
python connector.py watch <jobid>
python connector.py fetch <jobid>
```

Results land in `/scratch/$USER/hw6run/chunks/fixedcost/fixed_cost.tsv`, one row per
invocation with phase, candidate count, seed, wall seconds, exit code and whether the JAX
cache was set. Then:

```
python fit_fixed_cost.py fixed_cost.tsv
```

It prints `F`, `m`, the break-even chunk size at which fixed cost is half the wall time,
the per-point residuals, and the cached-against-uncached comparison. Given fewer than two
distinct candidate counts — the shape the existing archive has — it says so and declines
to fit rather than returning a number.

## Preconditions

The environment at `/scratch/$USER/hw6run` must still be there; Explorer's scratch is
purged periodically and the script exits 10 or 11 with the reason if it is gone.
