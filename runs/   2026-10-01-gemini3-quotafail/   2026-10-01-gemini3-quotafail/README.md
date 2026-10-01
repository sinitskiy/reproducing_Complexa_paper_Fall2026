# A3 Agentic Run — Gemini 3 (Pro & Flash), Free-Tier API Key

**Run by:** Vishak Shashikumar
**Date:** 2026-10-01
**Tool:** Gemini CLI v0.46.0 (installed via Homebrew)
**Models attempted:** `gemini-3-pro-preview`, then `gemini-3.5-flash`
**Auth method:** Gemini API key (Google AI Studio), free tier
**Outcome:** Infrastructure failure — task did not progress past initial environment assessment

---

## Summary

This run was intended to test Google's Gemini 3 family on the A2 prompt (`AGENTS.md`),
as a model family distinct from the Claude and GPT-family runs already covered by other
students on A3. The run did not reach meaningful execution. Both the Pro and Flash tiers
hit hard API usage-quota walls on a free-tier key, before or immediately after the first
real step of the task. This is reported here as a genuine infrastructure-limitation
finding (per Anton's framing of possible outcomes for this week), not a cancelled or
abandoned run.

## Setup process (including friction points worth flagging for other students)

1. Installed Gemini CLI via Homebrew: `brew install gemini-cli` (pulled in Node 26.10.0
   as a dependency automatically).
2. Created a `GEMINI.md` file (Gemini CLI's equivalent of `AGENTS.md`/`CLAUDE.md`) in a
   dedicated run folder, containing the full A2 prompt content.
3. **First auth attempt — OAuth ("Sign in with Google") failed.** Even with an active
   paid Google AI Plus subscription, Gemini CLI rejected the login with:
   > "This client is no longer supported for Gemini Code Assist for individuals. To
   > continue using Gemini, please migrate to the Antigravity suite of products."

   This reflects a real, documented Google policy change (mid-2026) deprecating OAuth
   login for individual/consumer Google accounts in Gemini CLI specifically — Code
   Assist Standard/Enterprise accounts are reportedly unaffected. **Other students
   attempting a Gemini run should expect this and go straight to the API-key method
   below instead of troubleshooting OAuth.**
4. **Fallback: Gemini API key**, generated via Google AI Studio (https://aistudio.google.com),
   used as the CLI's auth method instead. This succeeded for authentication, but —
   importantly — runs on this key's own free-tier quota, which is separate from and
   does not inherit any benefit from a Gemini Plus subscription.

## What happened when the task was actually started

**Model 1 — `gemini-3-pro-preview`:**
Task prompt submitted. Immediately returned, with **zero tool calls executed**:
```
Usage limit reached for all Pro models.
/stats model for usage details
/model to switch models.
```
Followed on retry by a second, less specific error:
```
[API Error: An unknown error occurred.]
```

**Switched to Model 2 — `gemini-3.5-flash`** (selected explicitly via `/model`, not Auto):
Task prompt resubmitted. This time the model did begin working — it ran one shell
command as an "Environment Assessment & Resource Audit" step:
```bash
uname -a; sw_vers; echo "--- Python ---"; python3 --version; which python3; which conda; which mamba; conda env list 2>&1 || true
```
Output (successful, exit clean):
```
Python 3.12.4
/opt/anaconda3/bin/python3
/opt/anaconda3/bin/conda

# conda environments:
#
base                  *  /opt/anaconda3
creditrisk               /opt/anaconda3/envs/creditrisk
```
Immediately after this single command, before any further action (no repo cloning,
no model/weights download attempted yet):
```
Usage limit reached for gemini-3.5-flash.
/stats model for usage details
/model to switch models.
```

**Run stopped at this point** (selected "Stop" rather than "Keep trying," since repeated
quota-exhaustion errors on both tiers indicate a hard account-level limit, not a
transient rate limit worth retrying).

## Analysis

- This is **not** a case of the model refusing the task, hallucinating, or ignoring
  questions — it never got far enough to engage with the task's actual scientific
  content at all.
- It is **not** a GPU/compute limitation in the usual sense (no GPU-dependent step was
  ever reached) — it is a pure **API access/quota limitation**, tied specifically to
  the free tier of a standalone Gemini API key.
- Notably, a personal Gemini Plus subscription does **not** carry over to API-key usage
  in Gemini CLI — this is a real, reproducible gap between consumer subscription
  benefits and programmatic/agentic access, worth flagging to the group and potentially
  to Anton, since any bio student with the same subscription type would hit an
  identical wall.
- **Classification (per this week's framework):** AI run failed due to **insufficient
  infrastructure available to it** (API quota, not GPU-hours) — one of the explicitly
  anticipated outcome categories for this week's exercise.

## What would be needed to actually complete this run

Enabling pay-as-you-go billing on the API key's associated Google Cloud project would
very likely resolve this (typical cost for a session like this is expected to be cents,
not dollars) — not done here pending group/instructor input on whether to cover this
cost, since it was not clear this should be a personal expense for a class exercise.

## Files in this folder

- `gemini_cli_setup_log.txt` — full terminal transcript from install through final stop
- `GEMINI.md` — the prompt file used (identical content to the group's `AGENTS.md`)
