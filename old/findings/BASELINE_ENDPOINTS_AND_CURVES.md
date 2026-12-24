# Which baselines can give a curve, and which give one point

*Jiahe Cao, 2026-10-30. From the nine production job logs and `spend.txt` files on Explorer,
now committed under `runs/2026-10-14-baselines/results/`.*

`EVALUATION_PROTOCOL.md` §2.4 asks every arm for a design list at `{1/16, 1/8, 1/4, 1/2, 1}` of
`B_max`. `docs/COMPUTE_ACCOUNTING.md` §4 allows this to be reconstructed by slicing where the
tool cannot checkpoint natively. Whether each baseline can be sliced was never settled. It is
now, and the three answers differ.

| Tool | Invocations | Exit | Internal record | Curve? |
|---|---|---|---|---|
| BoltzDesign1 | 17, 17, 9 | 0 per call, last cut by `B_max` | `STAGE_TS CALL_start` per invocation, in the job log | **Yes**, measured |
| BindCraft | 1 | `rc=124` (killed at `B_max`) | `TrajectoryTime` per trajectory, in `trajectory_stats.csv` | **Yes**, from the internal file |
| AlphaDesign | 1 | `rc=124` (killed at `B_max`) | none found | **No** |

`rc=124` is `timeout`'s exit code. For BindCraft and AlphaDesign the single invocation ran
until the budget killed it, which is what `hit_B_max` in their `spend.txt` records.

## AlphaDesign gives one endpoint and nothing else

All three AlphaDesign jobs — 11093347 (TrkA), 11093652 (IFNAR2), 11108504 (VEGFA) — show one
`CALL_start n=1` and then `CALL_end n=1 rc=124`. The job log carries no per-design progress
line that can be placed on a cost axis, and the result directories hold no incremental stats
file of the kind BindCraft writes.

So AlphaDesign's row is a point at 2.8333–2.8336 GPU-h, not a curve, on all three targets.
Its unique-success count at that point is 0 everywhere it was scored. Recovering a curve
would need a rerun with instrumentation, which is the only baseline question here that does.

It did produce structures: 48 PDBs on TrkA, 4 on IFNAR2, none on VEGFA. They were scored and
yielded no unique successes. VEGFA produced none at all, for the reason
`findings/VEGFA_ALPHADESIGN_HOMODIMER.md` records.

## What this changes for Q1 and Q4

`analysis/Analysis_of_AI_results.md` gives Q1 three reasons for staying *partial*. The second
one is now out of date:

> BoltzDesign1 comparison is clean (Boltz in-loop, independent of AF2 evaluator). [...]
> Direction favors Complexa on two of three targets; **matched-compute point not precisely
> readable (no BoltzDesign1 curve at ≤ 1.17 GPU-hours)**.

That curve is readable now, on all three targets, from measured per-invocation timestamps —
see `findings/BOLTZDESIGN1_MATCHED_COMPUTE.md`. Read at each search method's own spend, across
thirty comparisons, Complexa leads in 28, ties in 2 and never trails.

Q4's "-" rests partly on the same sentence: *"BoltzDesign1 comparison not readable at matched
compute point."* It is readable.

**The grades are left as they are.** Both questions have a second blocker that this does not
touch, and the owner of that file should re-score rather than me: BindCraft and AlphaDesign
are scored with AF2 while using AF2 in-loop, and no held-out evaluator exists. The
matched-compute result carries the same bias in the other direction, stated in its own
document — our arm optimises against the evaluator too.

## A discrepancy between two documents, not a finding about the science

`BEST_VARIANT.md` Gap 4 says the six open scoring questions — Q1, Q4, Q7, Q8, Q11, Q12 —
"remain open for this reason", where the reason given is that no Complexa arm ran against the
baselines in the same session and the budgets differed.

`analysis/Analysis_of_AI_results.md`'s own open-items list gives a different reason for the
same six: *"No held-out evaluator. Q1, Q4, Q7, Q8, Q11, Q12 cannot be cleanly answered until a
non-AF2, non-Boltz evaluator scores every arm."*

These are not the same blocker, and they do not clear at the same time. The matched-compute
work removes part of the first and none of the second. Worth reconciling before either
document is read as the status of the project, because one of them says the questions clear
when a session is re-run and the other says they clear only when `ENDPOINT_SCOPE_RULING.md`
option 2 is executed.

On the budgets themselves: all nine baseline production runs spent 10200–10201 s against the
same 10800 s `B_max` on the same H200, so the baselines did *not* use different budgets from
each other. What differs is baselines against search arms — 2.83 GPU-h against 0.39–1.17 — and
that is the gap the matched-compute slicing closes.

---

## Correction, 2026-10-31: AlphaDesign's §2.4 curve needs no rerun

The section above ends:

> Recovering a curve would need a rerun with instrumentation, which is the only baseline
> question here that does.

That is wrong for the curve §2.4 asks for, and I wrote it. §2.4 asks for a **design list at
five fractions of `B_max`**, which is read as unique screen-level successes against budget.
AlphaDesign's count at `B_max` is 0 on all three targets — `per_sequence.csv` has 0 passing
rows in both categories on TrkA and IFNAR2, and VEGFA produced nothing to score.

A shorter budget is the same single invocation killed earlier, so the designs it writes are
a prefix of the designs the full run wrote. A subset of an empty passing set is empty, and a
clustering of nothing has no clusters. So every checkpoint is 0:

| target | 1/16 | 1/8 | 1/4 | 1/2 | 1 |
|---|---|---|---|---|---|
| TrkA | 0 | 0 | 0 | 0 | 0 |
| IFNAR2 | 0 | 0 | 0 | 0 | 0 |
| VEGFA | 0 | 0 | 0 | 0 | 0 |

The same argument gives BindCraft's success curve, which
`findings/BINDCRAFT_CURVE_IS_SLICEABLE.md` already reports as flat at zero for the separate
reason that its own filters rejected every trajectory before sequence design.

What a rerun would recover is the **designs-produced** curve — 48 PDBs on TrkA and 4 on
IFNAR2, placed on a cost axis. That is a throughput measurement, not what §2.4 asks for, and
it is not worth 8.5 GPU-h against a 30 GPU-h ceiling to learn how fast an arm produced
nothing that passed. **No rerun is claimed.**

The sentence corrected above is narrower than it reads but still worth fixing: it would have
sent somebody to the queue for a number that is derivable, and a derived zero and a measured
zero are the same zero.
