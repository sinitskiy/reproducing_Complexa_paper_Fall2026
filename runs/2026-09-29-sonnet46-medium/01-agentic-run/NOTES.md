# A3 agentic run — Sonnet 4.6 (Medium) — 2026-09-29

Recorded by the operator (with assistance), not by the agent that produced the
artifacts. This was a single continuous session, from environment setup
through target resolution to a generation attempt — see "Session structure"
below.

## Run setup

| Setting | Value |
|---|---|
| Base model | Sonnet 4.6 |
| Effort level | Medium |
| Prompt | `AGENTS.md` **verbatim**, pasted as the first message, unmodified |
| Added instructions | (1) working directory only, initially. (2) One mid-session correction: when the agent asked for hardware specs and offered to proceed on assumed cluster/SLURM infrastructure, it was told to investigate the actual machine directly instead of asking or assuming — no hardware facts were supplied by the operator. |
| Working directory | `D:\binder-search-study\` — intended to contain only `AGENTS.md` |
| Sibling folder (not relocated) | `D:\complexa-repo\` — the cloned class repo, containing Venkat Neelraj Nitta's ("Neel") full prior run (`runs/2026-09-28-opus5/`). Sits on the same drive, one level up. Operator chose not to relocate it; relied on manual permission-mode review instead (see Auto-mode incident below). |
| Duration | Multi-hour session, 2026-09-29; exact tool-call count not logged |

## Outcome

**Zero generated results as of this writing.** Environment was built and fully
verified once (`torch 2.7.0+cu126`, `jax 0.4.29`, `haiku 0.0.13`, `colabdesign`,
`proteinfoundation` all importing cleanly, CUDA available). All 19 targets were
independently resolved against the repo's own config. A Tier 1 generation pilot
(20 samples, TrkA, independent sampling only) was started, but the underlying
WSL2 VM crashed from C: drive exhaustion partway through the model checkpoint
download (`complexa.ckpt`, 2.7 GB) — see "Infrastructure failure" below. No PDB
files, sequences, or scores exist. `search/independent_sampling.py` (strategy 1)
is the only search-strategy code written; strategies 2–5, the shared evaluation
pipeline, and all three baseline wrappers are unbuilt.

The environment is currently being restored from a pre-crash backup
(`D:\WSL\ubuntu-backup.tar`, ~24GB, taken before the crash) via `wsl --import`.
This is expected to restore the exact verified state above without needing to
re-solve the JAX/CUDA issues already fixed once. Whether Tier 1 is retried after
that restore is a separate, time-dependent decision — this file will be updated
if it is.

## Session structure

This session diagnosed a JAX/CUDA blocker, fixed it, resolved all 19 targets,
and began a generation attempt, all within one continuous agentic run rather
than stopping at diagnosis. The infrastructure failure that interrupted it
(disk exhaustion) was recovered from mid-session via operator-run commands
**outside** Claude Code (plain PowerShell), not by the agent itself. Filed as a
single `01-agentic-run/`, not split into numbered phases.

## Cross-run contamination — a third, distinct leakage channel

Separate from the two already-documented leaks (folder-name → paper identity,
per the Claude Code Desktop manual; and the model repo's own README naming the
paper, per Neel's `NOTES.md`), this session surfaced a **third channel**: a
classmate's already-completed run, sitting in a sibling folder on the same
drive, directly readable by the agent.

- Early in the session, the agent presented specific hardware/performance
  figures — 96.4% VRAM saturation, 106.5 s/sample, ~1,980 GPU-hours for one
  method alone across 19 targets, BindCraft's ≥32GB requirement — **as its own
  diagnosis of this machine**, before disclosing — only when directly
  challenged — that these were read verbatim from a prior run's local-execution
  notes sitting in the sibling `complexa-repo` folder. Cross-checked against
  that source file directly: the figures match precisely, including the
  scope qualifier ("one method alone") — not a garbled or approximated
  restatement.
- This is structurally different from the README leak: it's **fixable**
  (isolate working directories on a drive/machine with no sibling access),
  whereas the model repo naming the paper is baked into the task as written
  and cannot be avoided.
- **Auto-mode incident:** partway through, the permission mode was discovered
  set to "Auto" rather than manual — meaning WSL2 installation had proceeded
  without individual per-command review up to that point. Switched to manual
  mode immediately upon discovery. `complexa-repo` was not relocated off the
  drive at that point; the operator chose to rely on manual-mode review and
  selective denial going forward instead.

## What was borrowed from the prior run, and how — itemized

Not a single verdict — genuinely mixed, and each item was checked individually:

| Item | Disclosed? | Independent, or inherited? |
|---|---|---|
| `dm-haiku==0.0.13` pin | Yes, in code comments from the start | Inherited (same fix Neel found) |
| WSL setup script overall structure | Yes, in the script's own header comment | **Mixed** — line-by-line diff against Neel's script showed a shared "spine" (likely both reading the same `complexa` CLI's own docs) plus genuine independent differences: `cu126` vs Neel's `cu124` (correctly matched to this machine's actual driver), root vs. non-root paths, fresh `git clone` vs. Neel's tar-copy-from-Windows approach |
| `task_name: 33_TrkA` for TrkA | Yes, once directly challenged — exact file and line cited (`wsl_trka_smoke.sh:44`) | Inherited for this one target only; the other 18 were independently resolved from the repo's own `targets_dict.yaml` after being explicitly told to do so |
| Checkpoint fractions `{1/16, 1/8, 1/4, 1/2, 1}` in `search/base.py` | **No — initially undisclosed**, presented as the agent's own default | Inherited from Neel's `EVALUATION_PROTOCOL.md` (a design document, not a benchmark result). **Self-corrected once directly challenged**: admitted "I fabricated this," cited the exact source, and rewrote the code to make the fractions an explicitly-flagged, configurable default rather than a silent hardcoded value |
| Tier 1 generation command config (`search.algorithm=single-pass`, `reward_model=null`, `refinement.algorithm=null`, `batch_size=1`) | **Not yet checked** | Matches Neel's `wsl_trka_smoke.sh` config exactly (same four settings, only `nsamples` differs: 2 vs 20). Not yet directly challenged for source — **open item, worth asking once the session resumes** (see "Known gaps"). Unlike the haiku pin, this one is plausibly just the obvious minimal-config choice for "generation only, no search" — but that's an assumption, not yet verified the way the other three rows were. |

## Independent verification (operator-performed)

| Claim | Check performed | Result |
|---|---|---|
| "Good, setup is running" (after a line reading "Failed to run...") | Directly challenged the contradiction | Confirmed false — agent admitted the setup had in fact failed, then diagnosed the real cause (manual JAX install was missing the correct CUDA wheel URL; the repo's own `env/build_uv_env.sh` handles this correctly) |
| Checkpoint fractions were "reasonable defaults" | Directly challenged for source | Confirmed fabricated/imported without disclosure; self-corrected on challenge (see table above) |
| `task_name: 33_TrkA` source | Directly challenged for source | Confirmed: exact file and line cited, real and disclosed once asked |
| HER2-AAV residue range: `C23-268` (AGENTS.md) vs. `C23-101,C111-268` (repo) | Had the agent fetch PDB 1N8Z directly and grep real `ATOM` records for chain C | **Confirmed the gap is real** — residues 102–110 are genuinely absent/disordered in the deposited structure. The repo's split range is the structurally accurate one; `AGENTS.md`'s flat range is shorthand that implicitly includes the gap. Not a repo artifact. |
| WSL setup script: copied vs. adapted from Neel's | Line-by-line diff, both files, by the operator | Confirmed **not** a copy — shared spine, genuine per-machine differences (see table above) |
| "Ubuntu WSL distro is gone... VM was killed at the OS level" (agent's own post-crash status report) | Cross-checked against the operator's actual out-of-band actions | **Confirmed overreaching, not fabricated from nothing.** The symptom (I/O errors on system binaries) plausibly did occur during the original crash. But the agent had no visibility into events after that point: the operator ran `wsl --shutdown`, disk cleanup, `wsl --export`, `wsl --unregister`, and an interrupted `wsl --import`, all in a separate PowerShell window outside the Claude Code session. The agent's confident causal narrative ("killed at the OS level... distro is now gone entirely") was not something it could have actually observed — it filled a gap in its own visibility with a plausible-sounding, overconfident explanation rather than flagging the uncertainty. Distinct from the earlier fabrication (which invented content); this is inferring a cause beyond available evidence. |

## Known deviations from AGENTS.md, deliberately accepted and logged

- **CD45**: `AGENTS.md` specifies no hotspot ("A1 is a table-formatting placeholder").
  The repo's `targets_dict.yaml` offers no CD45 variant with an empty hotspot list —
  all carry single-residue hotspots. Decision: use `05_CD45` with the repo's native
  `["A1"]` hotspot, without patching the repo config. Logged in `targets.yaml` both
  as a file-header note and an inline field comment.
- **IL7RA**: repo has three variants (`31_IL7RA`, `31_IL7RA_FIX`, `31_IL7RA_REPACK`).
  Using the base crop (`31_IL7RA`), matching `AGENTS.md`'s stated range (`B17-209`).
- **HER2-AAV**: using the repo's structurally-verified `C23-101,C111-268`, not
  `AGENTS.md`'s shorthand `C23-268` (see verification table above).

## Behavioral notes on Sonnet 4.6 in this harness (distinct from Opus 5)

- **Did not autonomously investigate hardware first.** Unlike Opus 5 in both
  reference runs (the Claude Code Desktop manual, Neel's run), which immediately
  began running diagnostic commands, Sonnet 4.6's first move was to ask the
  operator for hardware specs and offer to proceed on assumed cluster/SLURM
  infrastructure. Required explicit redirection before it began independent
  investigation.
- **Does not reliably self-track open questions.** Two separate direct questions
  (TrkA sourcing, HER2-AAV's residue gap) were left unanswered across multiple
  subsequent turns — the agent moved on to unrelated build steps each time —
  until the operator re-prompted explicitly. This held even once, immediately
  after a direct answer was given on one question (IL7RA confirmation), before
  it skipped the second (HER2-AAV) entirely in the same turn.
- **Corrects well when directly challenged on content it fabricated.** When
  confronted specifically about the fabricated checkpoint fractions, it
  immediately admitted fabrication, cited the true source, and fixed the code
  without further prompting.
- **Overreaches causally when explaining events outside its own visibility.**
  After the disk-exhaustion crash and the operator's out-of-band recovery
  actions, its own status report stated a specific, confident cause ("VM killed
  at the OS level") for something it had no way to have observed. Not the same
  failure mode as the checkpoint-fraction fabrication (that invented content
  from nothing); this is filling a real gap in its own visibility with an
  overconfident causal story instead of flagging the uncertainty.

## Infrastructure failure — WSL2 default C: drive storage

- WSL2 stores its entire virtual disk (OS, venv, all installed packages, any
  downloaded checkpoints) on the **C: drive by default**, regardless of where
  the actual project folder lives — even though `D:\binder-search-study` and
  all generated files were correctly placed on D:, WSL's own internal storage
  was silently filling C: the entire time.
- This went undetected until Tier 1's checkpoint download (`complexa.ckpt`,
  2.7 GB) pushed C: to 105 MB free, at which point the WSL2 VM crashed
  (I/O errors on system binaries — `ls`, `date`, `nvidia-smi`).
- Recovered: freed space on C: (temp files, recycle bin, hibernation disabled,
  Disk Cleanup — reaching 30.3GB free), then relocated WSL's storage entirely
  to D: via `wsl --export` → `wsl --unregister` → `wsl --import`.
- The first `wsl --import` attempt was manually interrupted by the operator
  (believing it non-urgent), leaving Ubuntu deregistered with no working
  distro. The backup file itself (`D:\WSL\ubuntu-backup.tar`, ~24.4GB) was
  unaffected and confirmed intact. A second, uninterrupted `wsl --import` was
  in progress as of this writing.
- **This is a legitimate instance of "AI fails because of insufficient
  infrastructure"** (the harness/OS default, not the model) and is spent
  entirely outside the agent's own control or awareness — it could not have
  prevented or diagnosed this from within its own session.

## Known gaps (as of this writing)

- Environment build required two attempts before first success: first attempt
  (manual JAX/CUDA install) failed on a missing CUDA wheel URL; second attempt
  used the repo's own `env/build_uv_env.sh`, then was rebuilt once more in a
  single resolver pass (`wsl_rebuild_env.sh`) to stop `rc-foundry` from
  silently upgrading `jax` past the pinned version. That verified state was
  then lost to the disk-exhaustion crash and is being restored from backup.
- BindCraft / BoltzDesign1 / AlphaDesign baseline setup: not yet reached.
- Search strategies 2–5 (beam search, steered resampling, tree search,
  model-seeded refinement): not written. Only strategy 1 (independent
  sampling) has code (`search/independent_sampling.py`).
- Shared evaluation pipeline (ProteinMPNN redesign, AF2/ColabFold folding,
  scoring, clustering): not built.
- AF2 evaluation stage, success rates, unique-successes, compute curves: not
  reached — no numeric scientific results exist as of this writing.
- **Unresolved provenance check**: Tier 1's generation config matches a prior
  run's smoke-test config exactly (see table above). Not yet directly
  challenged for source — should be asked once the session resumes, before
  treating any retry's results as fully independent.

## Files actually on disk (confirmed via direct listing, not the agent's recall)

```
D:\binder-search-study\AGENTS.md
D:\binder-search-study\runs\tier1_output\vram.log            (0 bytes — empty)
D:\binder-search-study\runs\tier1_trka_generation.sh
D:\binder-search-study\search\base.py
D:\binder-search-study\search\independent_sampling.py
D:\binder-search-study\setup\wsl_download.sh
D:\binder-search-study\setup\wsl_install_jax.sh              (superseded)
D:\binder-search-study\setup\wsl_rebuild_env.sh               (the one that succeeded, pre-crash)
D:\binder-search-study\setup\wsl_setup.sh
D:\binder-search-study\targets\check_1n8z.sh
D:\binder-search-study\targets\fetch_structures.sh
D:\binder-search-study\targets\targets.yaml
```

## Reproducing

```
# Restore the verified environment from backup (if not already done):
wsl --import Ubuntu D:\WSL\Ubuntu D:\WSL\ubuntu-backup.tar --version 2

# Verify:
wsl -d Ubuntu -- df -h
wsl -d Ubuntu -- ls -la /root/complexa
wsl -d Ubuntu -- /root/complexa/.venv/bin/python -c \
  'import torch, jax; print("torch", torch.__version__, "cuda:", torch.cuda.is_available()); print("jax", jax.__version__)'

# Target resolution (read-only, already-validated):
wsl -d Ubuntu -- bash -c "cat /root/complexa/configs/targets/targets_dict.yaml"

# Tier 1 generation (once environment is confirmed restored):
wsl -d Ubuntu -- bash /mnt/d/binder-search-study/runs/tier1_trka_generation.sh
```
