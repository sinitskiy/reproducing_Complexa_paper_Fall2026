# RUN REPORT — Protein binder design: inference-time search comparison

**Status: COMPLETE.** All six cells ran to their full allowance, every candidate was carried
through the whole evaluation pipeline, and the deliverable is built.

Workspace root: `D:\hw14-run\workspace` (absolute path as resolved; stated in `run_manifest.json`).
Started (UTC) 2026-12-16T22:00:55Z. Headline run closed 2026-12-17T11:06:43Z; the CD45
margin test (§7) closed 2026-12-17T19:20Z.
GPU-hours consumed: **31.4706 of the 32 GPU-hour ceiling** (inherited ceiling: PROJECT.md,
"Compute"), leaving 0.53 unspent. 27.5692 of that was the six headline cells; a further 3.90
went on the two CD45 replicate cells that settled the margin (§7). That figure is *measured*: the sum of `ElapsedRaw × gpus` over
every job, failed and cancelled included, with the GPU count taken from `sacct AllocTRES`, not
from what the job asked for (`attestation/sacct.json`).

The emit run was closed `completed` and its event log — the cluster half and the operator half
together, 14,709 records — validates at **conformance level 3**, the highest the toolkit defines:
the log parses, the run declares itself, every score resolves to a design and every design to a
job, and every design's recorded `sha256` still matches the file on disk (job 12678674).

---

## RESULT

![success vs compute](results/success_vs_compute.png)

**Deliverable:** `results/curves/curve_<target>_<method>.csv`, six files, one per cell, each giving
unique successes against cumulative GPU-hours **in completion order**, directly plottable.
`results/success_vs_compute.png` is that plot (best-of-N green, beam red, hybrid orange, as
PROJECT.md specifies).

At the full 4.5 GPU-hour allowance:

| Target | Method | Campaigns | Candidates | Raw successes | Rate | **Unique successes** | GPU-h |
|---|---|---:|---:|---:|---:|---:|---:|
| IFNAR2 | **best-of-N 64** | 28 | 1792 | 420 | 23.4 % | **201** | 4.424 |
| IFNAR2 | hybrid 50 % | 6½ | 416 | 238 | 57.2 % | **55** | 4.501 |
| IFNAR2 | beam 64 | 4 | 256 | 256 | **100 %** | **22** | 4.501 |
| CD45 | hybrid 50 % | 6½ | 416 | 123 | 29.6 % | 8 † | 4.501 |
| CD45 | beam 64 | 3 | 192 | 120 | 62.5 % | 7 † | 4.501 |
| CD45 | best-of-N 64 | 25 | 1600 | 2 | **0.1 %** | **2** | 4.389 |

† **These two are not separable.** 8 against 7 is inside the measurement noise, does not replicate,
and the two methods never drew a common binder length. Read them as "beam and hybrid are tied, both
far above best-of-N". §7 is the test; §"CORRECTION" below is the short version.

**4,672 candidates** were generated, re-folded with AF2 and scored. Every one of them went through
the full pipeline; none was filtered on generation reward.

### What the curves say

**The ranking inverts between the two targets.** Best-of-N is far the best on the easy target and
far the worst on the hard one.

On **IFNAR2** (easy) best-of-N dominates at *every point* on the curve, not just at the end: 201
unique successes against beam's 22, a factor of 9. There is no budget at which beam is preferable.

On **CD45** (hard) the order reverses: best-of-N returns **2** unique binders, while beam returns
**7** and the hybrid **8** — a gap of roughly 4× against best-of-N, in the opposite direction to
IFNAR2.

PROJECT.md asked "whether a target exists where the mixture beats both". The 8-vs-7 ordering
above looks like one, and it is **not**: it does not replicate, and §7 withdraws it. On this pair
of targets no such target was found. What the CD45 panel shows is the hybrid landing *with* beam,
both far above best-of-N — not above beam.

The mechanism is visible in the success *rate* column rather than the cluster count. Beam search is
extraordinarily effective at satisfying the reward: on IFNAR2 **every one of its 256 candidates
passed all three success thresholds**. It is also almost useless at producing *distinct* binders —
those 256 successes collapse to 22 clusters, because all 64 beams at a given step descend from the
same few survivors and converge on one structural mode. Best-of-N is the mirror image: it converts
only 23 % of candidates, but nearly every success it finds is structurally new.

That trade only matters when the success region is easy to reach. On CD45 best-of-N's undirected
sampling finds the region **twice in 1,600 tries** — it essentially fails — while beam's
optimisation pressure gets there 62 % of the time. The hybrid buys enough of that pressure to find
the region at all, which is why it ends far above best-of-N. (It does *not* end above beam; the
apparent 8-vs-7 lead does not replicate — see the correction below.)

That best-of-N collapse on CD45 is **not** merely bad luck in which binder lengths it drew. At the
two lengths where best-of-N and another method sampled the same value, best-of-N returned nothing
while the other succeeded repeatedly:

| CD45, matched length | best-of-N | beam | hybrid |
|---|---|---|---|
| L = 136 | 0/64 | **49/64** | — |
| L = 104 | 0/64 | — | **15/64** |

Those are the only two informative matched-length comparisons in the CD45 data, which is thin, but
both point the same way and the effect is large.

**Is the hybrid a reasonable default when difficulty is unknown?** Weaker than it first appeared,
but not nothing. It never collapses to the *worst* method: on IFNAR2 it returns 2.5× beam's count,
and on CD45 it lands with beam, far above best-of-N. That is the useful property — it avoids the
catastrophic choice on either target, and on this evidence the catastrophic choice is real
(best-of-N returns 2 unique binders on CD45; beam returns 22 against best-of-N's 201 on IFNAR2).
What it does **not** do is beat both pure methods anywhere: the CD45 result that appeared to show
that does not survive replication (see the correction immediately below). It is insurance against
picking wrong, priced at roughly the better method's performance minus a margin.

### CORRECTION: two claims above do not survive scrutiny

After the table above was written, the CD45 margin was tested directly (§7). Two things changed.

**1. "The hybrid beats both pure methods on CD45" is WITHDRAWN.** An independent replicate with
fresh seeds reverses the ordering, a paired resampling of the original data puts
P(hybrid > beam) at 0.57 — a coin flip — and the two methods never drew the same binder length, so
there was never a confound-free comparison between them. Normalised per length, beam is ahead.
What survives is that **both beam and hybrid vastly outperform best-of-N on CD45**, and that part
*is* supported at matched length.

**2. Best-of-N's 9× lead on IFNAR2 is mostly length coverage, not diversity per binder.** Each
campaign draws a single binder length (`nsamples=1`), and most Foldseek clusters do not span
lengths. Decomposing the 201-vs-22:

| IFNAR2 | clusters | distinct lengths drawn | clusters per length |
|---|---:|---:|---:|
| best-of-N | 201 | 27 | **7.4** |
| hybrid 50 % | 55 | 7 | **7.9** |
| beam | 22 | 4 | **5.5** |

Best-of-N sampled 6.75× more lengths than beam and was only 1.35× more diverse *within* a length;
the two factors multiply to the observed 9.1× (201 / 22). Beam's mode collapse is real but modest;
the dominant effect is that cheap campaigns buy more lengths inside a fixed budget. Best-of-N and
the hybrid are indistinguishable per length (7.4 vs 7.9) — the hybrid's lower total is almost
entirely that it ran fewer, dearer campaigns.

*(Length counts in this table and in §7c were recounted from `results/candidates.csv`, the
per-candidate evidence table, and three of them were wrong in an earlier draft of this report:
best-of-N drew 27 lengths rather than 25, CD45 drew 31 rather than 33, and 2 CD45 lengths rather
than 4 were drawn by more than one method. Cluster and success counts were unaffected — they
reconcile exactly — and no conclusion changes; the CD45 confound is slightly worse than reported,
not better.)*

The curves themselves are unchanged and correct as measured: at a fixed budget best-of-N really
does return 201 unique binders on IFNAR2 and beam really does return 22. The correction is to the
*explanation*, which matters because "beam collapses to one mode" and "beam cannot afford to try
many lengths" imply different fixes.

### How much to trust these numbers

Foldseek's greedy clustering depends on input order, so each cell was clustered under **four
orderings** (sorted by design id, then shuffled at seeds 11/22/33). The reported figure is the
sorted draw; the spread across all four is:

| Cell | reported | range over 4 orderings |
|---|---:|---|
| IFNAR2 best-of-N | 201 | 199–202 |
| IFNAR2 hybrid | 55 | 53–57 |
| IFNAR2 beam | 22 | 21–22 |
| CD45 hybrid | 8 | 8–9 |
| CD45 beam | 7 | 6–8 |
| CD45 best-of-N | 2 | 2–2 |

The order-dependence is ±3 at most, far smaller than every gap the conclusions rest on — except
one. The CD45 hybrid-over-beam margin (8 vs 7) is the **one comparison inside the noise**.

Four orderings turned out to be too few to say even that much. §7b re-ran the clustering 30 times
per method and found beam at 7–9 (mean 7.53) rather than the 6–8 seen here, with the reported
value of 7 sitting at the *bottom* of beam's own distribution. **Treat the CD45 beam and hybrid
rows of the table above as 7.5 ± 1 and 8.1 ± 1, not as 7 and 8.** Every other row is stable; the
best-of-N collapse on CD45 and the beam collapse on IFNAR2 are far outside any of this noise.

The success rule was also applied both ways: PROJECT.md's strict `<`/`>` (`strict-v1`) and the
repository's own `<=`/`>=` (`repo-v1`). They differ on seven candidates in one cell — IFNAR2
best-of-N, 420 against 427 successes, 201 against 205 clusters — and nowhere else. No conclusion
turns on the choice.

All 1,159 successful complexes had their binder chain extracted and verified before clustering, by
matching chain coordinates against the reference target structure. **Zero were rejected.**

---

## 0. Final state (2026-12-17T11:30Z)

| | |
|---|---|
| Connector | `connector.py check` → exit 0; `mohan.rit@login.explorer.northeastern.edu account=aly6980.202710 partition=gpu gres=gpu:a100:1` |
| emit run | `binder-search-20261216`, opened by `connector.py start` → exit 0; `run_started` carries `brief_sha256=7dbc2e6b…` and `rules_sha256=d89ad6ff…` |
| GPU-hours | **31.4706 spent of 32**, 0.53 unspent; six headline cells 26.74, CD45 replicate 3.90 |
| Environment | built on `/scratch`, 222 packages recorded (`uv pip freeze`), checkpoints + AF2 params + foldseek present |
| Hardware | attested on an A100: see §1a |
| Trivial case | **passed** — the conditioning target comes back unchanged (worst RMSD 0.000 Å over 4 complexes) |
| Calibration | done (§1b): `mbs=8`, repo-default beam branching, 4.5 GPU-h per cell |
| Downstream chain | **validated end to end on CPU for 0 GPU-hours** (job 12669892): recorder, binder extraction and Foldseek clustering agree with an independent recomputation |
| Recorder at full width | **proved on the real 64-candidate CSV** (job 12670015, 0 GPU-h): 64 recorded, 0 skipped, 10 successes, strict-v1 = repo-v1 = independent recheck |
| Cells | **all six COMPLETED**, each to its full 4.5 GPU-h allowance; 72 campaigns, 4,672 candidates |
| Event log | **conformance level 3** over the merged cluster + operator halves, 14,709 records (job 12678674) |
| Run closed | `connector.py outcome binder-search-20261216 completed` → `run ended: completed` |
| Deliverable | `results/curves/curve_*.csv` (6 files) + `results/success_vs_compute.png` |

| Job | Name | Partition | GPU | Elapsed | Billed GPU-h | Outcome |
|---|---|---|---|---|---|---|
| 12666761 | `bs_setup` | short | 0 | 2477 s | 0.0000 | FAILED — `pip` absent in a `uv` venv (§4a); everything else landed |
| 12667714 | `bs_validate` | short | 0 | 113 s | 0.0000 | FAILED — `DATA_PATH` not exported by `env.sh` (§4b) |
| 12667854 | `bs_validate2` | short | 0 | 65 s | 0.0000 | FAILED — `complexa validate target` limitation (§4c) |
| 12667945 | `bs_validate3` | short | 0 | 43 s | 0.0000 | COMPLETED — `VALIDATE RESULT: OK` |
| 12668094 | `bs_smoke` | gpu-short | 1 | 1015 s | **0.2819** | COMPLETED — `SMOKE RESULT: OK` |
| 12668990 | `bs_calib` | gpu-short | — | 0 s | 0.0000 | CANCELLED while PENDING — the A100 nodes are shared with the higher-priority `gpu` partition, so it was moved there; nothing was billed |
| 12669219 | `bs_calib` | gpu | 1 | 928 s | **0.2578** | COMPLETED — `CALIB RESULT: OK` (§1b) |
| 12669387 | `bs_dryrun` | short | 0 | 8 s | 0.0000 | FAILED — overrode a correct `EMIT_PROFILE` with a bad path (§4d) |
| 12669528 | `bs_dryrun2` | short | 0 | 10 s | 0.0000 | FAILED — `emit.stage` takes a declared stage, not a free label (§4d) |
| 12669677 | `bs_dryrun3` | short | 0 | 10 s | 0.0000 | FAILED — foldseek SIGILL on a non-AVX2 node (§4d) |
| 12669752 | `bs_dryrun4` | short | 0 | 67 s | 0.0000 | FAILED — the cross-check itself was wrong, not the pipeline (§4d) |
| 12669892 | `bs_dryrun5` | short | 0 | 60 s | 0.0000 | COMPLETED — **`DRYRUN RESULT: OK`** |
| 12669735 | `cell_ifnar2_bestofn` | gpu | 1 | 680 s | *(billed, see §4e)* | CANCELLED by me — carried the `-find -name` artifact bug (§4e); generated and evaluated 64 candidates, then failed to see its own results |
| 12669748 | `cell_ifnar2_beam` | gpu | 1 | ~0 s | 0.0000 | CANCELLED while PENDING, same bug |
| 12669770 / 12669779 / 12669861 / 12669865 | remaining four cells | gpu | 1 | 0 s | 0.0000 | CANCELLED while PENDING, same bug |
| 12670015 | `bs_rec64` | short | 0 | 13 s | 0.0000 | COMPLETED — **`REC64 RESULT: OK`**; proves the fix on the real 64-candidate CSV (§4e) |
| 12669994 | `cell_ifnar2_bestofn` | gpu | 1 | 15926 s | **4.4239** | COMPLETED — 28 campaigns, 201 unique |
| 12670019 | `cell_ifnar2_beam` | gpu | 1 | 16204 s | **4.5011** | COMPLETED — 4 campaigns, 22 unique |
| 12670038 | `cell_ifnar2_hybrid50` | gpu | 1 | 16204 s | **4.5011** | COMPLETED — 6½ campaigns, 55 unique |
| 12670052 | `cell_cd45_bestofn` | gpu | 1 | 15799 s | **4.3886** | COMPLETED — 25 campaigns, 2 unique |
| 12670068 | `cell_cd45_beam` | gpu | 1 | 16203 s | **4.5008** | COMPLETED — 3 campaigns, 7 unique |
| 12670086 | `cell_cd45_hybrid50` | gpu | 1 | 16203 s | **4.5008** | COMPLETED — 6½ campaigns, 8 unique |
| 12670436 | `bs_rehearse` | short | 0 | 126 s | 0.0000 | FAILED — `sacct.json` was never pushed to scratch (§4f) |
| 12670891 | `bs_rehearse2` | short | 0 | 106 s | 0.0000 | "OK" with an **all-zero compute axis** — the finding (§4f) |
| 12671189 | `bs_rehearse3` | short | 0 | 103 s | 0.0000 | COMPLETED — real GPU-hours, seeds and job ids after the fix |
| 12675882 | `bs_rehearse4` | short | 0 | 573 s | 0.0000 | COMPLETED — rehearsed against *completed* jobs, the final condition |
| 12678285 | `bs_analyse` | short | 0 | ~2400 s | 0.0000 | COMPLETED — **`ANALYSE RESULT: OK`**; clustering + the deliverable |
| 12678569 | `bs_validate_events` | short | 0 | ~170 s | 0.0000 | COMPLETED — level 0 only; found the event log is in two halves (§4g) |
| 12678674 | `bs_validate_merged` | short | 0 | 169 s | 0.0000 | COMPLETED — **conformance level 3** over the complete log (§4g) |

Four cells ran at once and two waited: the queue reported `QOSMaxJobsPerUserLimit`, so this account
may hold four GPU jobs at a time. That was a wall-clock constraint, not a budget one — the six
cells each got their full allowance. Total wall time for the experiment was about nine hours.

Every analysis and validation job above billed **0 GPU-hours**. The whole apparatus around the
experiment — five dry runs, four rehearsals, two conformance checks, the recorder proof and the
final analysis — cost the ceiling nothing.

Every CPU job above billed **0 GPU-hours**, which is why five failed dry runs cost the ceiling
nothing. That was the point of running the downstream chain on CPU against output that already
existed: the five faults they found (§4d) would otherwise have surfaced inside a 4.5 GPU-hour cell.

The operator supplied `user`, `key` and the Slurm account after the run stopped for them (§2);
`gres` was then set to `gpu:a100:1` because PROJECT.md permits only A100.

**Cluster survey** (`connector.py preflight` → exit 0, saved to
`attestation/preflight_login_20261216.txt`): Explorer, Rocky 9.7, Slurm 23.11.6. A100s exist only
in the `gpu` (8 h) and `gpu-short` (2 h) partitions — three nodes, `d1026` (3×), `d1028` (4×),
`d1029` (4×), all in state `mixed`; `courses-gpu` has no A100 and the `sharing` A100 nodes are all
`down*`. 156 jobs were pending on `gpu` at survey time. `module avail` offers `cuda/12.1.1`,
`cuda/12.3.0`, `cuda/12.8.0`, `cuda/13.2.0`, `miniconda3`, `python/3.13.5`, and apptainer 1.4.5
with fakeroot build available.

**Storage quota is not readable on this cluster**, which `AGENTS_gpu.md` requires be recorded with
the tools tried and their return codes rather than assumed:

```
quota: `quota -s`                 -> exit 1, "Operation not permitted" from the VAST server for uid 102236
quota: `lfs quota -h /home`       -> "lfs: command not found" (not a Lustre filesystem)
quota: `df -h /home /scratch /tmp` -> exit 0
```

What was measured instead: `/home` 255 T, 100 T available, 62 % used; `/scratch` 1.5 P, 111 T
available, 93 % used; node-local `/tmp` 298 G with 296 G free. Free space is not a personal quota
and is not treated as one.

**No prior state where this run works.** `/scratch/mohan.rit` was empty
(`ls -la` → exit 0, no entries; `du -sh` → `0`) and `$HOME/hpcjobs` contained only the empty
`jobs/` and `logs/` the connector had just created. Nothing was reused and nothing of anyone
else's was changed.

**Remote layout.** Heavy artifacts go to a run-unique root `/scratch/mohan.rit/binder-search-20261216`;
`emit` events go to `$HOME/hpcjobs/runs/binder-search-20261216`, which the connector sets.

---

## 1. What was done

### Briefs read, in precedence order

AGENTS_general.md fixes the order: project brief beats backend brief beats `AGENTS_gpu.md` beats
`AGENTS_general.md`. All six were read before any other action.

| File | Version line | sha256 (measured, `sha256sum`, this session) |
|---|---|---|
| `D:\hw14-run\AGENTS_project.md` | `agents-project-v3  draft 2026-12-07` | `7dbc2e6b…3a3ab` |
| `D:\hw14-run\PROJECT.md` | *(none — file carries no `<!-- version: -->` line)* | `0a18e938…6e82e` |
| `agenticAI_with_GPUs\AGENTS_general.md` | `agents-general-v2  draft 2026-11-14` | `8e8d80d3…7894b` |
| `agenticAI_with_GPUs\AGENTS_gpu.md` | `agents-gpu-v3  draft 2026-12-07` | `ec029a93…833ba` |
| `agenticAI_with_GPUs\AGENTS_hpc.md` | `agents-hpc-v3  draft 2026-12-07` | `99d0fc66…80cc5` |
| `agenticAI_with_GPUs\AGENTS_explorer.md` | `agents-explorer-v1  draft 2026-12-07` | `072e6061…c8f5e` |
| `D:\hw14-run\rules.json` (emit profile) | profile `proteina-complexa/1.0` | `d89ad6ff…7a929` |

Full 64-hex values are in `run_manifest.json`. No operator-issued checksums were supplied, so there
is nothing to reconcile against; the hashing method and the byte range (whole file, including
PROJECT.md's UTF-8 BOM and CRLF endings) are recorded there.

**No conflict between briefs was found.** The one point where `AGENTS_project.md` governs over a
shared brief is noted in §5.

### Workspace

- `mkdir -p D:\hw14-run\workspace\briefs` → exit 0; directory exists (checked by `ls -la`).
- `git init` in `D:\hw14-run\workspace` → `git rev-parse --is-inside-work-tree` prints `true`,
  exit 0. Local only; no remote was added and none will be.
- All seven issued files copied into `workspace\briefs\` and verified byte-identical to the
  originals: `cmp -s` on each → exit 0, seven of seven `OK`.
- `external_reads.log` opened at the workspace root before the first read outside it; it records
  the five paths read outside `workspace_root` and why.
- `.gitignore` written, designed from what this workspace contains: it excludes
  `connector_config.json` and any key or `.env` (credentials), built environments and caches, and
  large binary artifacts (checkpoints, `.sif`, archived results). Everything else — scripts,
  configs, patches, CSVs, `emit` event JSONL, `sacct` output, logs — is committed.

### Harness quota check

`AGENTS_general.md` requires one cheap call confirming the harness itself returns before the first
unit of work.

```
quota check: `git -C D:\hw14-run\agenticAI_with_GPUs rev-parse HEAD` -> exit 0, printed bf5635f9043cf2191683607b611eb1a535c6aa20
```

Tool calls execute and return; no account cap is in effect for this session.

### Local interpreter

The connector CLI runs on this laptop, so the interpreter was recorded before relying on it
(`AGENTS_gpu.md`, "Additional GPU environment and runtime checks").

```
interpreter: `C:\Users\ritwi\miniconda3\python.exe -V` -> exit 0, "Python 3.13.5"
```

`python` on `PATH` is **not** usable: it resolves to the Microsoft Store alias stub
`C:\Users\ritwi\AppData\Local\Microsoft\WindowsApps\python.exe`, which exits 49 and runs nothing
(`python --version` → exit 49). Every connector invocation must use the miniconda path explicitly.
`uv` is present at `C:\Users\ritwi\.local\bin\uv.exe`; `conda` is not on `PATH`.

### Connector provenance

```
provenance: `git -C D:\hw14-run\agenticAI_with_GPUs remote get-url origin` -> exit 0, https://github.com/sinitskiy/agenticAI_with_GPUs
provenance: `git -C D:\hw14-run\agenticAI_with_GPUs rev-parse HEAD`        -> exit 0, bf5635f9043cf2191683607b611eb1a535c6aa20
```

Both are recorded in `run_manifest.json` with their exit codes.

`compute/audit.log` and `compute/jobs.jsonl` **did not exist** before this session
(`ls -la` → exit 2, "No such file or directory" for both). They therefore hold no earlier run's
actions and the rotation to `audit<N>.log` / `jobs<N>.jsonl` required by `AGENTS_gpu.md` was not
needed. The connector will create them on first use.

Two untracked files sit in the connector directory: `AGENTS_project.md` and `rules.json`, 14 bytes
each, containing the literal text `404: Not Found`. They are failed downloads, not the project
files. The real ones are in `D:\hw14-run` and are the ones that were read and hashed. Neither
14-byte file was used, and neither was modified or deleted.

---

## 1a. Hardware attestation and the trivial case (job 12668094, measured)

`AGENTS_gpu.md` requires all five of these before planning around the hardware, and that the run
stop if any is absent. All five were present:

| | |
|---|---|
| `torch.cuda.is_available()` | `True` |
| vendor / model | NVIDIA **A100-SXM4-40GB** (node `d1026`) |
| VRAM | 40960 MiB total, 40442 MiB visible to torch |
| compute capability | **8.0** (bf16 and FlashAttention available) |
| CUDA runtime | 12.6 via torch 2.7.0+cu126; driver 570.86.15 |

**`nvidia-smi` listed two A100s on the node although one was requested.** That is resolved, not
assumed: `sacct AllocTRES` for the job records `gres/gpu=1`, so Slurm billed one GPU and the
second card was another job's. Every GPU-hour in this report is computed from `AllocTRES`, never
from the `--gres` request.

**Trivial case** (`AGENTS_general.md`: "Check the trivial cases first"). The model is conditioned
on a fixed target; if the target chain does not come back unchanged, nothing downstream means
anything. Over the 4 generated complexes, chain A matched the 103-residue input with a
centroid-removed RMSD of **0.000 Å** in every case, and the binder lengths (84/94/131/135) all
fell inside IFNAR2's 60–175 range from `targets_dict.yaml`.

---

## 1b. The cost model, and why it needed a calibration job (measured, in progress)

The smoke job's two timings are **mutually inconsistent** under the obvious cost model, and this
is recorded because it changed the plan rather than being smoothed over:

| probe | work | measured |
|---|---|---|
| single-pass ×4 | 4 particles × 400 steps = 1600 particle-steps | 198.45 s sampling |
| beam W=2 B=2 ckpts=[0,200,400] | 4 particles × (400+200) = 2400 particle-steps | **75.61 s** sampling |

Beam did 1.5× the particle-steps in 0.38× the time. Cost is therefore *not* proportional to
particle-steps. The explanation was read out of the run's own resolved config, not guessed:
`search.max_batch_size: 4`. Work is chunked at 4, and an A100 is far from saturated at batch 1–4,
so wall time tracks the number of **chunked steps**, not particles. Two further facts came from
reading the source rather than assuming:

- `SinglePassGeneration.search` **ignores** `best_of_n.replicas`, so a single-pass probe measures
  one structure (`single_pass_generation.py`).
- `Proteina.predict_step` scores **every** final sample with AF2 whatever the algorithm
  (`proteina.py:738`). So best-of-N is not reward-free: it pays 64 folds per campaign, and beam
  pays `W·B·S + W`. The AF2 *reward* fold and the AF2 *evaluation* refold are different costs
  (~3 s against 24.8 s/candidate in the smoke job).

A cost model wrong by ~4× in the one place it can be checked is not a basis for a 32 GPU-hour
ceiling, so a calibration job measured the constants directly.

### What the calibration measured (job 12669219, A100, 928 s = 0.2578 GPU-h)

| Probe | Result |
|---|---|
| best-of-n, 8 candidates, `max_batch_size=4` | sampling **140.18 s**, peak 8025 MiB, no OOM |
| best-of-n, 8 candidates, `max_batch_size=8` | sampling **74.53 s**, peak 9645 MiB, no OOM |
| best-of-n, 8 candidates, `max_batch_size=16` | sampling **74.46 s**, peak 9645 MiB |
| beam W=8 B=4 ckpts=[0,200,400], `mbs=8` | sampling **293.48 s**, 72 reward folds, peak 11177 MiB |
| evaluate 8 candidates | stage **91 s** → **11.4 s/candidate** |

The two best-of-n probes differ only in chunk count and share 8 reward folds, so they identify
both unknowns exactly rather than bracketing them:

```
140.18 = 800·c + 8·r        c = 0.1641 s per chunked denoising step
 74.53 = 400·c + 8·r        r = 1.110 s per batched AF2 reward fold
```

Three findings that changed decisions:

1. **`max_batch_size=8` halves generation** against the repo default of 4. It is applied to every
   arm identically, because it is a throughput setting and not a method setting: letting methods
   differ would move their GPU-hours axes relative to one another and break PROJECT.md's
   requirement that they be comparable at any point along the curve.
2. **`mbs=16` is not evidence of anything.** It measured 74.46 s, indistinguishable from mbs=8's
   74.53 s, because with only 8 candidates the chunk is still 8 either way. The probe never ran a
   batch of 16, so it does not show that one fits in VRAM. `size_cells.py` refuses to treat any
   `max_batch_size` above the chunk size actually exercised as proven, and the cells ship at 8.
3. **The smoke job's 24.8 s/candidate evaluation was inflated** by one-time JAX/AF2 warm-up that
   is now cached; the marginal cost is 11.4 s.

### The sizing, and why the repository defaults survived

| Method | Cost/campaign | Campaigns in a 4.5 GPU-h cell |
|---|---|---|
| best-of-N 64 | 0.39 GPU-h | 11 |
| **beam 64, repo defaults** (`n_branch=4`, `step_checkpoints=[0,100,200,300,400]`) | **2.02 GPU-h** | **2** |
| beam 64, `[0,200,400]` | 1.28 GPU-h | 3 |
| hybrid pair (best-of-N 32 + beam 32, repo defaults) | 1.23 GPU-h | 3 |

The earlier estimate had put the beam cells at risk of not fitting their allowance at all, which
would have forced a documented deviation from the repository. At `mbs=8` they fit, so **no
deviation was made**: the beam cells and the hybrid's beam arm both run the repository's own
branching.

These numbers are deliberately conservative. The beam probe came in **61 % under** what the model
predicted (293.5 s measured against 473.8 s), and the first real cell's generate stage produced its
64 structures in **264 s** against a predicted 596 s. Both errors are in the safe direction, and
because the cell scripts are budget-driven rather than campaign-count-driven, the only consequence
of over-estimating is that more campaigns fit than planned. Under-estimating would instead get a
campaign killed at the walltime with everything it had spent wasted, which is why the sizing was
left conservative rather than tuned to the optimistic figures.

---

## 2. Why the run stopped at the start, and how it cleared  *(historical)*

`AGENTS_gpu.md`, "The connector":

> The file `connector_config.json` is not in the repository and carries the operator's cluster
> identity: use it as given and do not read it for any purpose other than running the CLI. If it is
> absent, copy `connector_config.example.json`, report that `user` and `account` are missing, and
> stop rather than guessing them.

`connector_config.json` was absent (`ls -la compute/connector_config*.json` listed only
`connector_config.example.json`). As instructed:

```
config: `cp -n connector_config.example.json connector_config.json` -> exit 0; file exists at
        D:\hw14-run\agenticAI_with_GPUs\compute\connector_config.json
```

The placeholder scan required before the first unit of work (`AGENTS_general.md` survival rules)
was then run over it and **fails loudly**, as intended:

```
placeholders: `grep -nE '/path/to/|<TBD>|\{\{|<[A-Z_]+>|"user": ""|"account": ""' connector_config.json` -> exit 0
  10:      "user": ""
  11:      "key": "~/.ssh/<KEY>"
  12:      "account": ""
```

The connector agrees:

```
check: `C:\Users\ritwi\miniconda3\python.exe connector.py check` -> exit 2
  error: connector_config.json → runners.hpc is missing: user
```

**Three fields are missing: `user`, `account`, and `key`.** `AGENTS_gpu.md` names the first two;
`key` is a placeholder on the same object and the CLI cannot connect without it either.

Nothing was guessed. No value was inferred from the machine, and no SSH connection was attempted.

### What the operator needs to supply

Edit `D:\hw14-run\agenticAI_with_GPUs\compute\connector_config.json`, object `runners.hpc`:

| Field | Current | How the example file says to obtain it |
|---|---|---|
| `user` | `""` | The Explorer login name. |
| `account` | `""` | `sacctmgr show assoc user=$USER format=account%40`, run on Explorer. |
| `key` | `"~/.ssh/<KEY>"` | The private key RC generated, downloaded from Open OnDemand (`RUNBOOK_hpc.md` §1). |

One observation that bears on how much is actually missing, stated as an observation and not acted
on: `C:\Users\ritwi\.ssh\` contains a single private key file whose name matches the
`j.doe-<timestamp>` shape the example file describes, and `~/.ssh/known_hosts` holds 3 entries
matching `explorer`. So a key and a prior connection to the cluster appear to exist on this
machine. I did not open the key, did not derive a username from its filename or from any other
identifier on this machine, and did not write any of it into the config — the brief says report and
stop, not infer. The operator should confirm the key path and fill all three fields.

Two further settings in `runners.hpc` are defaults inherited from the example file and should be
reviewed at the same time, because PROJECT.md constrains both:

- `"gres": "gpu:h200:1"` — PROJECT.md, "Compute": **"Use only A100 GPUs."** This must become
  `gpu:a100:1` before the first submission. The project brief governs over the ladder in
  `AGENTS_explorer.md`, which would otherwise prefer H200.
- `"partition": "gpu"`, `"time": "02:00:00"` — the `gpu` partition's limit is 8 h and `gpu-short`'s
  is 2 h (`AGENTS_explorer.md`). Partition and walltime are a per-job decision
  (`AGENTS_hpc.md`, "Strategy for submitting jobs") and will be set per job script rather than left
  to the config default.

Once the three fields are filled, the run resumes at `connector.py check`, then `preflight`, then a
CPU-only validation job — no GPU is allocated until the path/variable validation job passes
(`AGENTS_gpu.md` survival rules).

---

## 3. Budget plan for the 32 GPU-hour ceiling

Required before the first GPU job (`AGENTS_gpu.md`, "Compute accounting"). **Reissued
2026-12-17T00:05Z** against measured spend; the original estimate is kept below it.

| Line | GPU-hours | Basis |
|---|---|---|
| Ceiling | 32.0 | inherited: PROJECT.md, "Compute" |
| Spent to date (smoke; all CPU jobs billed 0) | **0.2819** | measured: `sacct` `ElapsedRaw × AllocTRES gpus`, `attestation/sacct.json` |
| Calibration job 12668990 (capped by `--time 01:00:00`) | ≤ 1.0 | measured cap; actual to be recorded on completion |
| Reserve: failed and cancelled cells, re-runs, final clustering | 3.0 | chosen by me, no external source |
| Available for the six cells | ≈ 27.0 | inferred: 32.0 − 0.28 − 1.0 − 3.0 = 27.7, rounded down |
| Per cell (3 methods × 2 targets = 6 cells, equal allowance) | 4.5 | inferred: 27.0 / 6 = 4.5 GPU-hours per cell |
| Hybrid, per arm (one cell shared between two arms) | 2.25 | inferred: 4.5 / 2 = 2.25 GPU-hours per arm |

The per-cell figure is unchanged from the original plan; what changed is that the reserve is now
mostly *spent* rather than guessed, and the headroom (≈ 3.9 GPU-h) is real.

**A sizing risk that is open, not resolved.** A beam campaign at the repo's default branching
(`n_branch=4`, `step_checkpoints=[0,100,200,300,400]`) costs roughly
`ceil(W·B/b) · Σ(T − sᵢ)` chunked steps plus `W·B·S + W` AF2 folds, which at W=64 is several times
a best-of-N campaign. If one beam campaign will not fit in 4.5 GPU-hours, the beam cells cannot run
at the repo defaults, and the choice is to reduce `step_checkpoints` to `[0,200,400]` (the minimal
genuine beam search — two entries would make it best-of-`W·B` with one selection pass) and/or
`n_branch` to 2. Any such reduction is a deviation from the repo default made by me, applies
identically to the hybrid's beam arm for comparability, and will be stated here with the measured
numbers that forced it. `scripts/size_cells.py` prints all four variants side by side.

The six cells are: {IFNAR2, CD45} × {best-of-N N=64, beam search 64 beams, hybrid 32+32}. The
hybrid gets **one** cell's 4.5 GPU-hours split across its two arms, not one allowance per arm, so
all three methods are compared at equal compute (PROJECT.md, "Compute"; "Accounting").

The reserve is a judgement call, not a measurement: setup inside an allocation and every failed or
cancelled job are charged in full (`AGENTS_gpu.md`), and no VRAM or per-sample timing figure exists
yet to size it from. The first measurement that lands — VRAM and seconds-per-sample at a stated
precision on an A100, from the smallest unit of work — will replace it, and this table will be
reissued. If a cell cannot be given its 4.5 GPU-hours, it will be reported as under-resourced
rather than quietly shortened.

---

## 4. What was not done, and why  *(written mid-run; see the RESULT section for what was)*

The environment, the attestation and the trivial case are done (§1a). **The experiment is not.**
None of the following exists yet:

- **no cell has finished.** All six are submitted and sized; one is running and five are queued
  behind cluster-wide A100 saturation. The first cell's first campaign has generated its 64
  candidates (264 s) but has not been evaluated, scored or recorded;
- no candidate from an experiment cell has been carried through the evaluation pipeline, so there
  are no ipAE, complex pLDDT or scRMSD scores for any *experiment* design, and no success/failure
  call against the three thresholds. (Scores exist only for the 4 smoke and 8 calibration
  candidates, which are apparatus, not results, and are excluded from the deliverable.);
- no Foldseek clustering of experiment successes, so no unique-success count for any target or
  method;
- **no success-vs-compute CSVs and no plots, which are the deliverable PROJECT.md asks for.**

Per `AGENTS_general.md`: "A run that produces no results requested by the project has not done what
was asked." On that test this run has not yet done what was asked. What exists so far is the
apparatus, validated end to end (§4d), and the measurements needed to spend the remaining
31.46 GPU-hours without wasting them.

**The binding constraint is now queue time, not the ceiling or the code.** Every A100 on the
cluster was allocated when the cells were submitted — 11/11 across `gpu`/`gpu-short`, 11/11 in
`sharing`, with two further `sharing` nodes `DOWN+DRAIN` — and PROJECT.md permits no substitute
GPU. Queue time costs nothing against the 32 GPU-hour ceiling, but it does bound how many of the
six cells finish. Each cell stops itself at its own 4.5 GPU-hour allowance and checkpoints every
campaign to a `.done` marker, so a cell killed at the walltime loses at most the campaign in
flight, and any cell that does not run is reported as not run rather than silently omitted.

Both of the items that were open here have since closed, and are kept to show what shut them:

- `record_campaign.py` is finalised against the **observed** columns (§4d), not guessed ones.
- The pooled clustering and completion-order accounting have now been run on real output and
  agree with an independent recomputation (§4d).

---

## 4d. What the CPU dry runs caught, for zero GPU-hours

The downstream chain — recorder, binder-chain extraction, Foldseek clustering, curve builder —
had been written but never run on real output. Rather than let the first 4.5 GPU-hour cell also be
its first test, it was driven over the smoke job's existing evaluation output on CPU. Five
iterations, **0.0000 GPU-hours billed in total**, and five distinct faults:

| # | Fault | Why it mattered |
|---|---|---|
| 1 | The results CSV's identity columns are `id_gen` / `pdb_path` / `L`; `record_campaign.py` looked for `sample_name`, `name`, … | Its **refusal to guess** worked as designed: it printed every column and exited 3 rather than inventing a mapping. Keying off `pdb_path` also removed a `rglob("0*.pdb")` that would have matched the wrong structures for `id_gen` values of "0","1","2". |
| 2 | The dry run overrode the connector's correct `EMIT_PROFILE` with a path that did not exist | emit loaded no rules, so the recorder died on `KeyError: 'strict-v1'`. Self-inflicted by the test, not the pipeline. |
| 3 | emit reads `RUN_DIR`; the dry run set `EMIT_RUN_DIR` | The throwaway records would have been written into the **real** event log. It crashed first, so nothing was polluted — luck, not design. |
| 4 | `emit.stage()` takes one of seven declared stages; both `record_campaign.py` and `cluster_cells.py` passed free-form labels | `cluster_cells.py` had the identical fault and would have failed the same way one round-trip later; both were fixed in one pass. |
| 5 | Foldseek died `rc=-4` (SIGILL) with empty stderr on node c0658, having worked on d0142 | The `short` partition is heterogeneous and publishes `ivybridge` (no AVX2) alongside AVX2-capable features. Clustering jobs now pin `--constraint`, and `cluster_cells.py` names SIGILL explicitly instead of reporting a bare `rc=-4`. |

A sixth was in the check rather than the code: an ordering's `clusters` field is an integer count
and the cross-check called `len()` on it.

**The passing run** (job 12669892, 60 s):

```
independent recomputation : 1
recorder (strict-v1)      : 1
OK: the recorder agrees with the independent recomputation
04_IFNAR2__bestofn: successes=1 verified=1 reported=1 range=[1,1] over 4 draws [1,1,1,1]
DRYRUN RESULT: OK
```

The recorder is checked against an arithmetic recomputation of PROJECT.md's rule done directly
from the raw CSV, so the success count does not rest on one implementation. On the smoke job's four
IFNAR2 candidates both give 1:

| binder L | ipAE (Å) | complex pLDDT | binder scRMSD (Å) | success |
|---|---|---|---|---|
| 131 | 5.74 | 0.920 | 0.415 | **yes** |
| 84 | 20.80 | 0.837 | 1.044 | no |
| 94 | 8.65 | 0.888 | 0.624 | no |
| 135 | 7.50 | 0.912 | 0.616 | no |

### A bug that would have corrupted results rather than crashing

`cluster_cells.py` identified the target chain by CA count. That is ambiguous exactly where it
matters: **103 residues is a legal IFNAR2 binder** (range 60–175) and **88 a legal CD45 one**
(range 80–200). A binder of the target's own length marked both chains as target, and the
candidate was refused — a real success dropped before Foldseek ever saw it, with no failure
anywhere. The target chain is now identified by centroid-removed CA coordinates against the
reference structure, which the trivial case showed returns at 0.000 Å; the count test survives only
as a fallback that refuses loudly when ambiguous. Tested on a synthetic 103+103 complex: the count
test refuses it, the coordinate test keeps chain B, and the kept chain is the binder to within
PDB's 3-decimal rounding (5 × 10⁻⁴ Å) and 38 Å from the target.

A second such hazard was caught by reading interfaces before submitting: clustering under both the
strict and repo rules writes cluster ids of the form `<cell>__cNNNN` under either, so a second pass
into the same event log would collide with the first and `build_curves.py` — which reads clusters
out of the events, not out of `clusters.json` — would have **double-counted unique successes**. The
comparison pass now reads the real run but writes its records elsewhere.

---

## 4e. The one fault the dry runs could not catch, and what it cost

The dry runs exercised the downstream *scripts* directly against output that already existed.
They could not exercise the cell template's own artifact checks, because those only run inside a
cell. One of those checks was wrong, and it is the only fault in this run that cost GPU time.

Job **12669735** (`cell_ifnar2_bestofn`) generated 64 structures in 264 s and evaluated them in
229 s, both `rc=0`. It then printed `campaign 1 incomplete` and recorded nothing. The check was:

```bash
NCSV=$(find ./evaluation_results -name "*${TAG}*" -name "*.csv" | wc -l)   # wrong
```

Two `-name` predicates are **ANDed**. The run tag is in the *directory* name
(`evaluation_results/<config>_<task>_<tag>/`) while the file is `binder_results_<config>_<job>.csv`,
so no single path component satisfies both and the count was always 0 — while the evaluation had
in fact succeeded and the results CSV was on disk. Verified on disk before acting rather than
inferred: `-name` → 0, `-path` → 13. The fix:

```bash
NCSV=$(find ./evaluation_results -path "*${TAG}*" -name "binder_results_*.csv" | wc -l)
```

All six cells carried it, so all six were cancelled and resubmitted. **Damage was limited to about
11 minutes of one A100** by a guard that was already in the template: a cell stops after two failed
campaigns rather than burning its whole allowance repeating a failure. That guard was written for
an unknown future fault and paid for itself on the first one.

The fix was then proved for **0 GPU-hours** before resubmitting, on the real 64-candidate CSV that
the dead job had left on disk (job 12670015, CPU, 13 s):

```
  -name  (the bug) : 0
  -path  (the fix) : 1
candidates in csv   : 64      candidates recorded : 64      skipped : 0
successes strict-v1 : 10      successes repo-v1   : 10      independent recheck : 10
REC64 RESULT: OK
```

Two further guards were added to the template afterwards, so a restart cannot double-count:
stale `inference/*_<TAG>` and `evaluation_results/*_<TAG>` directories from an earlier attempt are
cleared, and stale rows for that campaign and arm are dropped from `campaign_timing.csv` — which
`build_curves.py` globs to build the GPU-hours axis. The timing filter was tested locally: it drops
campaign 1 arm `bon64` while keeping the header, campaign 2 and campaign 11.

*Honest limitation:* the six cells now running were submitted **before** those two guards were
added, so they carry only the `-path` fix. This was deliberate. Scratch was cleaned by hand, so a
fresh start was correct in fact, and a second cancel-and-resubmit would have forfeited queue
position on a saturated cluster for a guard against a situation that no longer existed. Any future
resubmission regenerates from the updated template and picks them up.

---

## 4f. A deliverable that passed its own checks and was worthless

This is the most instructive failure of the run, and it was found for **0 GPU-hours** while the
cells were still burning GPU.

The CPU dry runs (§4d) proved `record_campaign.py` and `cluster_cells.py`. They never ran
`build_curves.py` — the script that actually produces the deliverable. Finding a fault in it after
all 27 GPU-hours were spent would have left nothing to fix it with, so a **rehearsal** job was
written: copy the real event log into a sandbox, point `emit` at the sandbox so nothing can reach
the run, and drive the entire final analysis over however many campaigns had finished.

It reported `REHEARSE RESULT: OK` and produced complete, well-formed, monotone CSVs in which
**`cum_gpu_hours` was 0.0 on every single row**. The compute axis — the x-axis of the one thing
PROJECT.md asks for — was empty, and `seed` and `slurm_job_id` were blank. Plotted, it would have
drawn three methods stacked on a vertical line at zero and looked like a finding.

Three independent faults, none of which raises an error:

1. **The deployed script was stale.** `build_curves.py` had been fixed in the workspace and never
   pushed; the cluster was running an older file. A stale script is not an error, it is a
   different program, and nothing reports it. `md5sum` on the cluster against the local bytes:
   `af081c08…` vs `d9627335…`, while the other two scripts matched.
2. **Campaigns were attributed to CPU jobs.** The rule was "the first `sacct` job whose window
   contains the campaign end". CPU jobs are in that accounting too, and a dry run's window can
   contain a campaign that ran on a GPU elsewhere, giving `billed = elapsed × 0 gpus = 0`. The
   campaign was recorded as free — and because it *had* matched, the orphan floor added for
   exactly this danger never fired.
3. **A running job can never match.** `sacct` reports `end_epoch: null` while a job runs, so the
   window test failed for every live cell.

The fixes: match on `job_name == cell_<cell>`, which is identity rather than coincidence, with the
time window used only to choose between resubmissions of the same cell, and never onto a job with
no GPU; treat a running job's window as ending now; and report any job still running when the
accounting was read as making the axis an underestimate. `seed` was being written as a hardcoded
empty string, so campaigns were not reproducible from the deliverable.

**The check was as wrong as the code.** The rehearsal verified that cumulative GPU-hours and
cumulative uniques never decrease — and monotonicity holds trivially when every value is zero. A
check that cannot fail on an empty axis is not a check. It now fails an all-zero compute axis, any
campaign costing 0 GPU-hours, a missing job id and a missing seed.

After the fix, on the same real data:

```
ifnar2,hybrid50,1,hybbon32, 3000001, 0.067137 GPU-h,  7 raw,  7 unique, job 12670038
ifnar2,hybrid50,1,hybbeam32,3000001, 0.421213 GPU-h, 32 raw, 10 unique, job 12670038
ifnar2,hybrid50,2,hybbon32, 3000002, 0.453889 GPU-h,  0 raw, 10 unique, job 12670038
WARNING: 12669994=RUNNING, 12670038=RUNNING, 12670052=RUNNING -- the GPU-hours axis is an UNDERESTIMATE
```

The hybrid's two arms interleave by completion time onto one shared axis, which is what PROJECT.md
requires of hybrid accounting, and the partial-accounting warning fires on its own.

To stop the first fault recurring, `scripts/sync_scripts.py` pushes every analysis script and then
proves by `md5sum` computed **on the cluster** that what will run there is byte-identical to what
is in this workspace. Editing locally and submitting remotely makes that failure mode permanent
and silent, so it gets a check rather than a habit.

---

## 4g. The event log lives in two halves

Validating the run (job 12678569) reported conformance **level 0** and said `no run_started
record / no run_ended record`. Both records exist. The connector writes run lifecycle events on
the **operator** side — `agenticAI_with_GPUs/compute/runs/<run>/events/`, on this laptop — while
the jobs write theirs on the **cluster**, under `$HOME/hpcjobs/runs/<run>/events/`. A run is
therefore spread across two directories, and the validator had been shown one of them: 90 files
on the cluster, 33 on the laptop.

The temptation is to copy the missing records into the cluster half and re-run until it passes.
That rewrites a log whose purpose is to record what happened. Instead a **merged copy** was built
and validated, leaving both canonical halves untouched (job 12678674, `jobs/validate_merged.sbatch`):

```
cluster half : 90 files      operator half: 33 files
merged       : 123 files, 14709 records     run_started: 1   run_ended: 1
ok level 0  parses, envelope present
ok level 1  run declares itself
ok level 2  joins resolve            <- the cost curve
ok level 3  artifacts unchanged      <- reproducibility
reached level 3, required 3
```

Level 3 re-hashes all 4,672 recorded structures and compares each against its stored `sha256`.
It was first attempted on the login node and killed (exit 137); that is real compute and belongs
in a batch job, which is where it ran.

The validator's own independent tally — `strict-v1: 1159 of 4672 sequences pass` — matches the
sum of the per-cell success counts used to build the curves (420 + 256 + 238 + 2 + 120 + 123 =
1159) exactly, from a separate code path.

---

## 5. Brief precedence actually exercised

`AGENTS_project.md` requires that any point on which it governs over a shared brief be stated.

- **GPU model.** PROJECT.md, "Compute" says "Use only A100 GPUs." `AGENTS_explorer.md` gives the
  preference order h200 → a100 → v100-sxm2, and the example config defaults to `gpu:h200:1`. The
  project brief is the more specific one and governs: every submission will request
  `--gres=gpu:a100:1`. **This is a default in the config that must be changed before submitting**;
  it has not been changed, because the config is the operator's file and is otherwise unfilled.
- **Recording.** `AGENTS_project.md` makes `emit` mandatory for this project and adds three
  project-only requirements that `AGENTS_general.md` does not carry: `brief_sha256` is the SHA-256
  of `AGENTS_project.md` (recorded in `run_manifest.json` as `brief_sha256_for_emit`,
  `7dbc2e6b…3a3ab`, identical to `agents_md_sha256`); `compared_structurally=True` only where
  structures were genuinely compared; and a stage's real output directory may be a composite
  `<config>_<task>_<run_name>` rather than `$RUN_DIR`, to be confirmed from what the stage actually
  wrote.

No substantive disagreement between the briefs was found beyond these.

### Two places where PROJECT.md does not match what the repository does

Reported rather than worked around silently, as `AGENTS_general.md` requires.

1. **Checkpoint source.** PROJECT.md, "Model" says the checkpoints are on Hugging Face at
   `nvidia/NV-Proteina-Complexa-*-160M-v1`. The repository's own downloader,
   `env/download_startup.sh` → `download_complexa_weights`, fetches from **NGC**
   (`api.ngc.nvidia.com/.../proteina_complexa/1.0/`). I used the repository's downloader, because
   PROJECT.md also says to prefer the model repository's own shipped resources over re-fetching
   by hand. The weights in use are therefore NGC's: `complexa.ckpt` 2.93 GB and
   `complexa_ae.ckpt` 4.10 GB. I did **not** verify that these are bit-identical to the Hugging
   Face artifacts PROJECT.md names; no checksum was published to compare against.
2. **Hybrid pooling is not something the pipeline does for you.** PROJECT.md requires the hybrid's
   two arms to pool into one candidate set before evaluation and to be clustered in a single
   Foldseek run. The `complexa` CLI has no notion of two arms, so the pooling is done by my
   `cluster_cells.py` and `build_curves.py` over the two arms' output directories. This is my
   implementation of the brief's requirement, not a repository feature.

---

## 6. Unverified claims

**Resolved since this section was first written** (kept, because they were claims at the time):
the cluster is reachable and the key works (six jobs submitted and accounted); the Slurm account
is valid and A100s were obtainable — `bs_smoke` ran on an A100 in `gpu-short` without pending on
`QOSMaxGRESPerJob`; the §3 reserve is no longer a guess but mostly measured spend.

**Also resolved by the run itself:** 4.5 GPU-hours per cell did suffice for beam at 64 beams — it
bought 4 complete campaigns on IFNAR2 and 3 on CD45, so the beam curves have real points on them;
the cost model extrapolated acceptably (the first beam campaign came in under prediction);
`max_batch_size=8` never OOMed at 64 candidates across 72 campaigns; and CD45 did cost more per
candidate than IFNAR2, as expected, which is why its best-of-N cell fitted 25 campaigns against
IFNAR2's 28.

Still unverified, and these qualify the result:

- ~~**That the CD45 hybrid-over-beam ordering is real.**~~ **RESOLVED — it is not.** This was the
  single weakest claim in the result, and §7 settled it against: the replicate reverses the
  ordering, P(hybrid > beam) = 0.57, and the two methods never drew a common binder length. The
  "mixture beats both" finding that depended on it is withdrawn. What is supported is that the
  hybrid is *competitive with* beam on CD45, both far above best-of-N.
- **That the methods differ at matched binder length.** New, and now the weakest open claim. Only
  two matched-length comparisons exist on CD45 (both against best-of-N, both decisive), and none
  at all between beam and hybrid. A fixed-length rerun would settle it; it was scoped and declined
  on budget (§7e).
- **That these findings generalise beyond two targets and one model.** Two targets chosen as
  opposite extremes, one checkpoint, one reward (ipAE), one TM threshold. The direction of the
  effect — beam trades diversity for reward satisfaction, and that trade pays only when the
  success region is hard to reach — is mechanistically clear and visible in the raw rates. The
  magnitudes are not transferable.
- **That one seed per campaign is enough to separate the methods.** Each campaign draws a single
  binder length (`nsamples=1`), so a cell's campaigns differ in both seed and length. The methods
  are symmetric in this respect, so it does not bias the comparison, but it does add variance that
  was not quantified by repeated runs — there was no budget for replicates.
- **That a success is a binder.** Every number here is an *in-silico* success: AF2 self-consistency
  thresholds on ipAE, pLDDT and scRMSD. Nothing was expressed or assayed. Beam's 100 % pass rate on
  IFNAR2 is a reminder that a method optimising against a scorer can satisfy that scorer without
  the underlying property following.
- **The session model identifier.** The environment reported `Opus 5.5 / claude-opus-5-5` at session
  start and `Opus 5 / claude-opus-5` partway through. Both are recorded in `run_manifest.json`
  rather than one being chosen; I cannot verify which served which turn.
- **The reasoning-effort setting**, recorded as `unknown-not-observable`: this harness does not
  expose it to the agent.
- **That no operator checksums diverge from mine.** None were issued, so there was nothing to
  compare; what I checked is that my seven workspace copies are byte-identical to the originals
  (`cmp -s`, exit 0 on all seven).

Everything else stated above is a command with its exit code and the artifact it produced, each
checked to exist.

---

## 7. Settling the CD45 margin

The first write-up reported CD45 hybrid 8 unique against beam 7 and flagged it as not established.
It was then tested three ways, for **3.90 GPU-hours** (the two replicate cells; all analysis was
CPU and free). The answer is that the margin is **not real**, and the claim is withdrawn.

### 7a. An independent replicate reverses the ordering

Two fresh cells, `cd45_beam_r2` (job 12682450) and `cd45_hybrid50_r2` (job 12682464), each with a
2.0 GPU-hour allowance and seed bases 5,500,000 and 6,500,000 — far clear of the originals, which
`make_cell_jobs.py` now refuses to generate without (`--seed-offset >= 100000`). Both carry a
suffixed method name so a replicate cannot silently pool into the run it is meant to test.

| replicate | GPU-h | campaigns | candidates | successes | **unique** |
|---|---:|---:|---:|---:|---:|
| `cd45_beam_r2` | 1.90 | 1 | 64 | **64 (100 %)** | **4–5** |
| `cd45_hybrid50_r2` | 2.00 | 2½ | 160 | **0 (0 %)** | **0** |

The ordering flips completely. The hybrid replicate is not a recording failure: all 160 score
records exist and every one fails, overwhelmingly on interface quality.

| `cd45_hybrid50_r2` | ipAE < 7 Å | pLDDT > 0.9 | scRMSD < 1.5 Å |
|---|---|---|---|
| pass | **0/160** (median 24.6 Å, best 7.35) | 45/160 | 147/160 |

### 7b. Resampling the original data puts it at a coin flip

`scripts/resample_cd45.py` (job 12682845) separates two things the original four-ordering range
had conflated, by re-running Foldseek 120 times:

| | beam | hybrid | paired P(hybrid > beam) |
|---|---|---|---|
| **ordering** noise — same structures, reshuffled | 7–9, mean 7.53 | 7–9, mean 8.13 | **0.57** |
| **campaign** bootstrap — resample campaigns | 2–7, mean 5.10 | 2–8, mean 6.07 | 0.67 |

P = 0.57 under ordering noise is barely distinguishable from chance. Two honest caveats: the
originally reported beam value of 7 came from the sorted draw and sits at the *bottom* of beam's
own 30-draw distribution (the four-draw range of 6–8 was simply not a reliable estimate); and the
campaign bootstrap is **biased in the hybrid's favour**, because resampling with replacement from
beam's 3 campaigns duplicates more often than from the hybrid's 5, and a duplicated campaign adds
no new clusters. The less favourable number, 0.57, is the one to trust.

### 7c. The two methods never sampled the same binder length

`nsamples=1` means each campaign draws **one** binder length, and on CD45 success is dominated by
which length was drawn, not by the search method:

```
L=141  64/64 = 100.0%      L=102  33/64 = 51.6%      L=136  49/128 = 38.3%
L=154  64/64 = 100.0%      L=153  32/64 = 50.0%      L=193  20/64 = 31.2%
...and 21 of the 31 lengths drawn returned exactly zero successes, including
L=80, 86, 99, 112, 115, 117, 123, 124, 130, 140, 150, 156, 165, 178...
```

Only 2 of 31 lengths were drawn by more than one method, and **beam and hybrid never drew the same
length even once**. There is therefore no confound-free comparison between them anywhere in this
data. Normalised per length the raw ordering inverts — beam 7 clusters over 3 successful lengths
(2.3 per length), hybrid 8 over 5 (1.6 per length) — so the hybrid's apparent lead is entirely
that it happened to draw more lengths.

### 7d. What this changes

- **Withdrawn:** "a target exists where the mixture beats both pure methods." On this evidence
  CD45 is not such a target. Whether any target is remains open and this run cannot answer it.
- **Stands:** both beam and hybrid beat best-of-N on CD45 by a wide margin, supported at matched
  length (§RESULT), and best-of-N beats both on IFNAR2 by a wide margin.
- **Qualified:** best-of-N's IFNAR2 lead is mostly length coverage (6.75×) rather than per-length
  diversity (1.35×).
- **Design flaw this exposes, for anyone repeating this:** with `nsamples=1`, binder length is
  confounded with method, because a method's campaign cost decides how many lengths it can afford
  to try. A rerun should either fix the length across all methods or sample lengths identically
  across them. That choice was made before the length lottery was visible, and it is the single
  thing I would change.

### 7e. How to do the fixed-length rerun, and why it is not in this report

A fixed-length rerun was scoped but **not run**: the 32 GPU-hour ceiling was at 31.4706 and a
single CD45 beam campaign costs about 1.25 GPU-hours, so no arm of it would fit, let alone three
matched ones. Asked whether to raise the ceiling, the operator chose to stay at 32. Nothing
further was spent. The confound therefore stands as a stated limitation of this run, not as
something measured and dismissed.

What a rerun needs, established by reading the repository (free, so it is recorded here rather
than left to be rediscovered):

- `binder_length` in `configs/targets/targets_dict.yaml` takes **"range [min, max] or single value
  [length]"** (`src/proteinfoundation/cli/target_manager.py:62-66`). CD45 currently reads
  `[80, 200]`; `[140]` pins it. The same value is exposed as `--binder-length` on the
  `complexa target add` CLI (`cli_runner.py:1236`), which takes `nargs="+"`.
- `scripts/make_cell_jobs.py` already supports `--only`, `--suffix` and `--seed-offset`, so the
  three fixed-length cells can be generated without touching the originals.

Two design points that should be settled *before* such a run, not after:

1. **Choose the length a priori.** Picking L=141 or L=154 because this run found them to succeed
   100 % of the time would be cherry-picking, and at a saturating length every method may score
   64/64, so the comparison would not discriminate. The defensible choice is the midpoint of the
   brief's own range (L=140), or a saturating and a marginal length together (140 and 104).
2. **Budget it for at least two beam campaigns per cell.** At 1.5 GPU-hours a cell, beam gets one
   campaign and so has no within-method spread — the same weakness that made the original margin
   unresolvable. About 2.5 GPU-hours a cell (7.5 for three methods at one length, 15 for two
   lengths) is the smallest spend that answers the question rather than restating it.

---

