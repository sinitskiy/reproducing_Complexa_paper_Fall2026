# Subtask 5 how-to — checking scores and clustering in ref0_2026-11-06 (week 9)

Nov 12, 2026 · Vishak Shashikumar

How to re-check the reported scores and clustering for run `ref0_2026-11-06` by hand, starting from a fresh copy of the archive.

## Conclusion

On whether the run's numbers hold: the pass/fail logic does, since the thresholds and the counting are what we've been claiming and I read them in source, but ipAE and complex pLDDT can't be recomputed from what the archive kept, so the success counts rest on values nobody outside the run can check. The diversity counts are the real problem — re-clustering `trka_beamsearch__mpnn` with the run's own command and its own Foldseek binary gives 14 representatives against a committed 16, with a one-sided diff, posted separately for the error register. My call: quote the success counts if we flag them as unverified downstream of AF2, and don't quote any unique-binder count until it has been re-clustered, which includes the nine cells I haven't checked. The one thing I've left open rather than guessed at is what `complex_pLDDT` is actually measuring — see Limits.

## 1. Getting the run

The run is distributed as four archives in a shared course directory on Explorer: `/courses/ALY6980.202710/shared/agenticAI_run_ref0_2026-11-06/`. Read access is enough — you copy them out, you do not work in place.

| Archive | Size | Holds |
| --- | --- | --- |
| `Explorer_scratch_ref0_2026-11-06.tar.gz` | 6.0 G | the run itself — everything checked below |
| `laptop_ref0_2026-11-06.zip` | 2.2 M | the laptop side of the run — not needed for the checks below |
| `Explorer_home_ref0_2026-11-06.tar.gz` | 194 K | home-side config |
| `Claude_session_ref0_2026-11-06.zip` | 95 K | the agent session log |

**Extract into your own scratch, not home.** The four archives unpack to about 12 G, which a home directory will not hold. Use `/scratch/$USER/`.

```bash
mkdir -p /scratch/$USER/ref0_2026-11-06 && cd /scratch/$USER/ref0_2026-11-06
cp /courses/ALY6980.202710/shared/agenticAI_run_ref0_2026-11-06/* .
unzip -q Claude_session_ref0_2026-11-06.zip
tar -xzf Explorer_home_ref0_2026-11-06.tar.gz
unzip -q laptop_ref0_2026-11-06.zip
tar -xzf Explorer_scratch_ref0_2026-11-06.tar.gz
```

Getting onto Explorer at all now goes through RC-generated keys — you download the key from Open OnDemand rather than generating one locally, and install it yourself. Follow the RUNBOOK for that; it is not repeated here.

### The layout you land in

Everything below hangs off the run root, `pbd-20261107T0307Z/`:

```
pbd-20261107T0307Z/
├── analysis/
├── env/        # incl. tools/foldseek/bin/foldseek — the run's own binary
├── harvest/    # the harvest step's output
├── logs/
├── repo/       # Proteina-Complexa at the commit the run used
├── results/    # per-design output, keyed by cell and round
└── weights/
```

Inside `harvest/`, three things matter for the clustering check:

```
harvest/cluster/<cell>/pdbs/               # binder-only PDBs, the clustering input
harvest/cluster/<cell>/fsclust_cluster.tsv # committed clustering: col 1 reps, col 2 members
harvest/target_chains.json                 # which chain is target, which is binder, per cell
```

The per-design output lives under `results/`, keyed by cell and round:

```
results/<cell>/<cell>__r0NN/evaluation_results/<pipeline>_<target>_<cell>__r0NN/
    RAW_protein_binder_results_..._combined.csv    # the metric columns
    all_successes_protein_binder_{mpnn,self}.csv
    <design>/<design>.pdb, <design>_binder.pdb     # generated
    <design>/AF2/<design>_..._model1.pdb           # refolded
```

Two things to hold onto from this layout. The scores you are checking come from `results/`, while the unique-binder counts come from `harvest/cluster/` — different trees, written by different steps, and a claim about one says nothing about the other. And `env/tools/foldseek/bin/foldseek` is the Foldseek the run itself used, which is what you want when re-running its clustering rather than whatever you have on `$PATH`.

## 2. The three metrics

A design is a success only if it clears all three. The thresholds come from one table in `src/proteinfoundation/result_analysis/binder_analysis_utils.py`, and each carries a scale factor that has to be applied to the stored value before comparing:

| Metric | Threshold | Scale | Stored under prefix |
| --- | --- | --- | --- |
| ipAE | `≤ 7.0` Å | 31.0 | `complex` |
| pLDDT | `≥ 0.9` | 1.0 | `complex` |
| scRMSD_ca | `< 1.5` Å | 1.0 | `binder` |

Stored values are rounded on write — ipAE and pLDDT to 3 decimal places, the ipSAE family to 4. That caps how closely any manual recompute can be expected to agree, so set your tolerance accordingly before calling a difference an error.

### ipAE

Computed in `community_models/colabdesign/af/loss.py`, `get_pae_loss`. It takes the AF2 PAE matrix in Å, divides by 31, symmetrises it with `(p + p.T) / 2`, and returns a plain masked mean over every binder×target residue pair:

```python
p = get_pae(outputs) / 31.0
p = (p + p.T) / 2
mask_2d = mask_2d * mask_1d[:,None] * mask_1b[None,:]
return mask_loss(p, mask_2d)      # (x*mask).sum() / (1e-8 + mask.sum())
```

There is no distance cutoff and no interface selection — every cross-chain pair counts, contacting or not. The binder is the last `bL` positions and the target the first `tL`, taken positionally. Because the stored number is the Å value over 31, the threshold check is `stored × 31 ≤ 7`: a stored `0.126000` is 3.906 Å and passes.

**Gotcha.** `ipSAE` sits in the same file (`get_ipsae_loss`, plus `metrics/ipsae.py`) and is a different quantity — a TM-score-shaped transform of PAE with a distance cutoff, reported as `*_ipsae` and `*_ipsae_10`. It is not threshold-tested. Reading an ipSAE column as if it were ipAE will give you the wrong verdict on a design.

### complex pLDDT

Read off `aux["log"]["plddt"]` in `predict_binder_complex`. Values are on a 0–1 scale, compared directly against 0.9 with no scaling, and stored rounded to 3 decimal places.

**Gotcha.** The observed range across this run is 0.462–0.965, so the 0.9 bar is doing real work — do not assume a design clears it. What this column is actually measuring is also unresolved; see Limits.

### binder scRMSD_ca

Computed in `metrics/binder_metrics.py` via `metric_utils.rmsd_metric(..., mode="ca", align=True)`. It compares the generated binder against the refolded binder, CA atoms only, Kabsch-aligning the two first and then taking `sq_err.sum(dim=-1).mean().sqrt()`. Both structures are present per design under `results/`, so this is the one metric of the three you can recompute yourself.

**Gotcha.** `binder_scRMSD` and `binder_scRMSD_ca` are the same number — a legacy alias, not two measurements to reconcile. `complex_scRMSD` is not: it is a different quantity over a different atom set, and it is not what the 1.5 Å threshold tests.

## 3. Finding a design's reported values

The metric numbers live in one wide CSV per round:

```
results/<cell>/<cell>__r0NN/evaluation_results/<pipeline>_<target>_<cell>__r0NN/
    RAW_protein_binder_results_<pipeline>_combined.csv
```

### Re-derive the column indices; don't trust these

In the file I read, the ipAE columns sat at 54 `self_complex_i_pAE`, 55 `self_complex_i_pAE_all`, 102 `mpnn_complex_i_pAE`, 103 `mpnn_complex_i_pAE_all`. Those positions shift between files, and whether they were counted from 0 or from 1 is not recorded, so take them as orientation only and find the columns yourself:

```bash
awk -F, 'NR==1{for(i=1;i<=NF;i++) if($i ~ /i_pAE/) print i, $i; exit}' \
    RAW_protein_binder_results_*_combined.csv
```

That prints 1-based positions. Swap the pattern for `pLDDT` or `scRMSD` for the other two metrics.

### Bare column vs `_all` — the distinction that matters

Every metric appears twice, and the two are not the same number:

| Column | Holds |
| --- | --- |
| `{seq}_complex_i_pAE` | the single best value across all redesigns of that design |
| `{seq}_complex_i_pAE_all` | the per-sequence array, one entry per redesign |

**The threshold check iterates the `_all` array.** A design succeeds if any one sequence clears all three bars, not if its best-of column does.

Worked example, round 2, design `job_0_n_161_id_65_beam_orig0_bm3-s0to100br1-s100to200br0-s200to300br1-s300to400br2`:

```
mpnn_complex_i_pAE      = 0.123000
mpnn_complex_i_pAE_all  = [0.153, 0.141, 0.126, 0.138, 0.352, 0.214, 0.136, 0.123]
```

The scalar is the array's minimum, sitting at index 7. So if you pick a design by the bare column and then recompute against a value you pulled from the array, you are comparing two different numbers and the disagreement is yours, not the pipeline's.

This bites in practice. The headline TrkA figure of 3.906 Å is a stored `0.126000`, and that value does not appear as a scalar in any round's combined CSV under `results/trka_beamsearch/` — so either it is an array entry or that design's round is not in this tree. I did not locate the design, so I cannot say which. Either way, searching the scalar columns for a reported best may find nothing.

### A design lives in exactly one round

A cell spans many `__r0NN` directories, each with its own combined CSV, and a given design appears in only one of them. Searching for a value means searching across rounds, not within one file:

```bash
grep -l "0.126000" results/trka_beamsearch/*/evaluation_results/*/RAW_*_combined.csv
```

Note the round counts are not stable across harvest versions either — `trka_bestofn` went from 128 scored designs to 208 after extra rounds ran, while `trka_beamsearch` stayed at 272 throughout. Check which rounds exist before concluding a design is missing.

## 4. Re-running the clustering

The unique-binder count for a cell is the number of distinct representatives in column 1 of its `fsclust_cluster.tsv`. To check it, cluster the committed inputs again and compare.

### Get a Foldseek

Either install the current static release:

```bash
cd /scratch/$USER
wget https://mmseqs.com/foldseek/foldseek-linux-avx2.tar.gz
tar xzf foldseek-linux-avx2.tar.gz
export PATH=$PWD/foldseek/bin:$PATH
```

or use the one shipped inside the archive, `env/tools/foldseek/bin/foldseek`. Run both if you can: the bundled binary is what the run itself used, so it rules out version drift as an explanation for any disagreement.

### Cluster, with the run's own flags

The flags are not optional. The command the run logged is:

```bash
RUNROOT=/scratch/$USER/ref0_2026-11-06/pbd-20261107T0307Z
CELL=$RUNROOT/harvest/cluster/trka_beamsearch__mpnn
mkdir -p ~/myclust && cd ~/myclust

foldseek easy-cluster $CELL/pdbs/ mine tmp -c 0.8 -e 0.001 --min-seq-id 0.0
cut -f1 mine_cluster.tsv | sort -u | wc -l
```

and with the bundled binary:

```bash
$RUNROOT/env/tools/foldseek/bin/foldseek \
    easy-cluster $CELL/pdbs/ theirsbin tmpT -c 0.8 -e 0.001 --min-seq-id 0.0
cut -f1 theirsbin_cluster.tsv | sort -u | wc -l
```

Running `easy-cluster` with defaults instead of these flags gives a different answer — 12 representatives against 14 on this cell — so a count produced without them is not comparable to anything.

### If easy-cluster dies on a cell

On cells whose designs are near-identical, `easy-cluster` fails with a misleading error:

```
No k-mer could be extracted ... sequences length is less than 14 residues
```

This is not about sequence length — the binders in the affected cells run 83–149 residues. `easy-cluster` runs a cascaded redundancy pre-step before the search, which collapses near-identical structures until the target database holds a single entry, and the prefilter then dies on a one-entry database. Read the error as "nearly every design in this cell is the same structure", not as malformed input.

### Confirm you clustered the same inputs

Before reading anything into a difference, check that the committed TSV was written over the file set now sitting in `pdbs/`. The two numbers must agree:

```bash
ls $CELL/pdbs/ | wc -l                                 # 150 files in
cut -f2 $CELL/fsclust_cluster.tsv | sort -u | wc -l     # 150 distinct members
```

If they disagree, the committed clustering ran over a different input set and the counts were never going to match.

Check too that the inputs are binder-only — one chain, no target. Clustering whole complexes was the original bug in this pipeline, so verify it rather than assuming the fix held:

```bash
cd $CELL/pdbs && F=$(ls | head -1)
awk '/^ATOM/ && substr($0,14,2)=="CA" {print substr($0,22,1)}' "$F" | sort | uniq -c
```

On `trka_beamsearch__mpnn` the first file gives 60 CA atoms, all chain B — a binder, with no target chain present. Two chains in that output means you are clustering complexes, and the count will be inflated.

### Diff the representatives, not just the count

Two clusterings can land on the same count and still partition differently, and when they differ the direction of the difference tells you what happened:

```bash
cut -f1 $CELL/fsclust_cluster.tsv | sort -u > theirs.txt
cut -f1 mine_cluster.tsv | sort -u > mine.txt
diff theirs.txt mine.txt
```

A one-sided diff — entries in theirs and none in yours — means their partition is strictly finer, which is a different situation from the two disagreeing about which structures group together.

On `trka_beamsearch__mpnn` this procedure returns 14 against a committed 16, with a one-sided diff of two representatives. That discrepancy is written up separately for the error register; what matters here is that the check is cheap and the committed number should not be quoted until it has been run.

## Limits

**What `complex_pLDDT` measures is unresolved.** The value is stored under the `complex` prefix, but the loss it comes from is masked to binder positions and the source comments it as pLDDT over the binder, and `get_plddt_loss` returns `1 − plddt`. The observed 0.462–0.965 range is what suggests the stored number is true pLDDT rather than its complement. Where the inversion happens is not traced, so treat the column's name as unverified rather than reporting either reading as established.

**ipAE and complex pLDDT cannot be recomputed from this archive.** Both derive from raw AF2 output — the PAE matrix and the per-residue pLDDT array — and the archive keeps neither. A search across the whole extracted tree for `*.pkl`, `*.npz` and `*.npy`, excluding the Python venv, returns nothing; inside `results/` the only JSON per design is `sequence_type_stats.json`. So for those two metrics the pipeline's reported values are the only values that exist: section 2's definitions tell you what they mean, not whether they are right. Verifying them would mean re-running AF2, which is GPU work and outside what this procedure covers.

**binder scRMSD is recomputable, but is not recomputed here.** Both structures are present per design — `<design>_binder.pdb` and `AF2/<design>_..._model1.pdb` — the procedure is the CA-only Kabsch-aligned RMSD described in section 2, and the chain IDs check out: on one TrkA design the generated binder is 60 CA atoms on chain B, and the refolded complex is 101 CA on chain A plus 60 CA on chain B, so the correspondence is clean.

**Use the run's own Python for that, not Explorer's.** The system Python has neither numpy nor Biopython. The run's venv does — `repo/Proteina-Complexa/.venv/bin/python`, with numpy 2.5.4.
