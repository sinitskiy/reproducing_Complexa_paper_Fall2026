# BindCraft did run, on all three targets, and its own filters rejected every trajectory

Measured 2026-10-17 from the files on `/scratch/cao.jiahe/complexa_week5`, not inferred.

## 1. The premise everyone has been working from is wrong

Week 5's README, week 6's subtask list and my own report two hours ago all say the same
thing: BindCraft has produced nothing on any target in any week of this project. That is
false, and it has been false since 2026-10-15.

```
results/TrkA/bindcraft/bindcraft_runs/TrkA/Trajectory/      44 pdb, earliest 10-15 14:54
results/IFNAR2/bindcraft/bindcraft_runs/IFNAR2/Trajectory/  33 pdb, earliest 10-15 14:51
results/VEGFA/bindcraft/bindcraft_runs/VEGFA/Trajectory/    18 pdb, earliest 10-15 14:52
```

Ninety-five trajectory structures, written three days ago, sitting on disk the whole time.

**Why nobody saw them.** Every check that reported zero used the same glob:

```bash
ls $R/results/$TARGET/bindcraft/*.pdb        # what explorer_board.sh line 18 does
```

BindCraft writes to `bindcraft_runs/<target>/Trajectory/`, two levels deeper, because
its `design_path` is relative to the working directory `20_run_baseline.sbatch` sets.
The glob matches nothing, `wc -l` returns 0, and the board prints `bindcraft|0` with no
error. `30_score_designs.sbatch` line 104 gets this right — it looks at
`$RESULTS/bindcraft_runs/$TARGET/*/*.pdb` — so the scoring script and the monitoring
script disagreed about whether the tool had ever run, and the monitoring script is the
one people read.

This is the second time on this project that a wrong path has been read as a zero result
rather than as a broken check. The first was week 5's empty-cluster board, caused by
quoting rather than by depth.

## 2. What the runs actually produced

| target | trajectories | pLDDT median | i_pTM median | unrelaxed clashes median |
|---|---|---|---|---|
| TrkA | 44 | 0.895 (0.710–0.960) | 0.810 (0.480–0.880) | 4 (0–23) |
| IFNAR2 | 33 | 0.890 (0.740–0.950) | 0.820 (0.110–0.880) | 5 (0–42) |
| VEGFA | 18 | 0.815 (0.710–0.910) | 0.485 (0.180–0.830) | 15 (1–42) |

These are not degenerate outputs. A median pLDDT near 0.89 with i_pTM near 0.81 on TrkA
and IFNAR2 is the range the tool is supposed to operate in. VEGFA is visibly worse on
both, and carries three times the clash count — consistent with what was already
recorded about that target's homodimer being handled as a single chain.

## 3. Where every trajectory died

`failure_csv.csv` counts rejections per filter stage:

| target | logits pLDDT | softmax pLDDT | one-hot pLDDT | final pLDDT | clashes |
|---|---|---|---|---|---|
| TrkA | 8 | 3 | 8 | 7 | 17 |
| IFNAR2 | 5 | 2 | 5 | 4 | 9 |
| VEGFA | 9 | 4 | 6 | 10 | 13 |

Every other column in that file — all forty-odd MPNN, interface and energy metrics — is
zero across all three targets. So is `mpnn_design_stats.csv`, and so is
`final_design_stats.csv`: both files exist with a header row and nothing under it.

**Not one trajectory survived to the sequence-design stage.** The run never reached
ProteinMPNN, which is why `Accepted/` is empty on all three targets and why there is
nothing for our AF2 evaluator to score.

The single largest cause is the clash filter: 17 of TrkA's 44 and 13 of VEGFA's 18.
The four pLDDT gates together account for most of the rest, and they are staged — a
trajectory is checked after the logits pass, after softmax, after one-hot, and at the
end — so one unstable trajectory can be counted at more than one gate.

## 4. What this changes

**For §1's panel.** BindCraft's column is not blank for lack of a run. It is a zero with
a mechanism: the tool generated structurally plausible trajectories and its own
acceptance criteria rejected all of them before sequence design. That is a different
statement from "could not be installed", and it is the one the panel should carry.

**For the question of whether to keep running it.** Job 11154875 is still going on TrkA
with about three hours of its cap left, adding trajectories to the same directory under
the same thresholds. Forty-four have already been rejected and the clash median is 4
against a filter that wants far fewer. More of the same run is unlikely to produce an
accepted design, so the useful next step is not more walltime — it is deciding whether
the filter configuration we are running is the one the comparison should use, which is
a scope question and not a script's to answer.

**For the monitoring script.** `explorer_board.sh` reports 0 for BindCraft regardless of
what is on disk. Until that glob is fixed, the board cannot be used to decide whether
BindCraft has run.

## 5. Files this was read from

```
results/<target>/bindcraft/bindcraft_runs/<target>/failure_csv.csv
results/<target>/bindcraft/bindcraft_runs/<target>/trajectory_stats.csv
results/<target>/bindcraft/bindcraft_runs/<target>/mpnn_design_stats.csv     (header only)
results/<target>/bindcraft/bindcraft_runs/<target>/final_design_stats.csv    (header only)
results/<target>/bindcraft/bindcraft_runs/<target>/Trajectory/*.pdb
```

Copies of the four CSVs per target are in `output/ALY6980-week6/bindcraft/<target>/`.
