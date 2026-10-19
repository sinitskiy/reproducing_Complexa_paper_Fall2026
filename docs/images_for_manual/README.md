# Screenshots for step-by-step-manual.md

Numbered in the order they appear in the manual. Save with the exact filename below, then replace
the matching `` `[SCREENSHOT nn-...]` `` line in `../../step-by-step-manual.md` with:

```markdown
![short description](docs/images_for_manual/nn-name.png)
```

## Captured

| File | Shows |
|---|---|
| `01-explorer-check.png` | PowerShell: `ssh <user>@login.explorer.northeastern.edu` at the password prompt |
| `02-desktop-start.png` | Claude Code Desktop on first open: New, No folder, tier, model |
| `03-desktop-folder.png` | Folder selector once a working folder is set |
| `04-vscode-download.png` | VS Code download page, "YOUR OS" marked |
| `05-claude-code-extension.png` | Claude Code extension page, publisher Anthropic |
| `06-claude-code-signed-in.png` | Claude Code panel in VS Code, signed in |
| `07-connector-repo.png` | The connector repository |
| `10-agents-md-edited.png` | `AGENTS.md` in Notepad with the paths replaced |
| `11-folder-open-trust.png` | VS Code Restricted Mode banner (Route B only) |
| `12-permission-prompt.png` | A permission request: Deny / Always allow / Allow once |
| `14-audit-log.png` | `audit.log` in Notepad: push, submit, status, logs, sacct |

## Still needed

| File | Capture |
|---|---|
| `08-download-zip.png` | GitHub's green **Code** button open, **Download ZIP** visible |
| `09-ssh-works.png` | Terminal: `ssh explorer hostname` returning `explorer-01` |
| `13-audit-files.png` | The `compute\` folder with `audit.log` and `jobs.jsonl` present |
| `15-example-image.png` | One output image, opened |

`08` is optional: the manual already shows that output as text, and a code block is sharper than a
photo of a terminal. `14` needs a completed run.

## Where 01, 02 and 11 came from

Extracted from `docs/Claude_Code_Desktop_Manual.docx`, the HW3B desktop manual written by this
group. Claude Code Desktop is not installed on the machine used to build this manual, so these
could not be retaken.

## Redaction outstanding

- `01` shows an NEU username in the ssh command and the prompt.

- `01`, `02` and `11` show **another student's name and seat type**.
- `02` shows a folder name that names the project. The manual captions it as an example of what to
  avoid, but a neutral retake would be better.
- `05` shows the account **email address**.
- `06` shows a GitHub avatar and a `Private` badge.
- `13` shows the Slurm account `aly6980.202710` and a cluster home path containing a username.

## Recapture when convenient

- `11-folder-open-trust.png` predates the connector moving into the workspace, so its Explorer pane
  shows two items instead of three. The Restricted Mode banner it exists for is still correct, so
  this is cosmetic.

## Capture notes

- **Crop to the relevant panel**, not the whole desktop.
- **Blank out anything private**: username, email, Slurm account, paths containing your name.
- PNG, not JPEG. Screenshots of text go blurry as JPEG.
- If a step fails and the fix is interesting, capture the error too. Those belong in the
  troubleshooting section, which is the part users will actually need.

## Known issue with the repository capture

The connector repository is **private**, so `06` carries a `Private` badge and an anonymous reader
following the manual's links gets a 404. Either the repos are opened up before this ships, or the
manual needs an access step with lead time.
