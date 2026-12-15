# Using Blackboard Assistant

[Project](../../README.md) · [简体中文](README.zh-CN.md) · [Examples](../../examples/README.md)

Use the agent when you need help interpreting prose or navigating a course site. Use the Python checker when you have specific requirements and a ZIP to test. Both paths work with local assignment files.

## 1. Get the project

Install Git and Python 3.9+. Run these commands in a terminal. On Windows, `py -3` can replace `python`. On macOS and Linux, use `python3` if needed.

```sh
git clone https://github.com/ChenBalfour/Blackboard-Assistant.git
cd Blackboard-Assistant
python -B examples/zip_review/demo.py
```

If you downloaded a source ZIP from GitHub, extract it and run the last command from the directory containing `skills/`. The demo expects `fail → pass → unknown → pass`. Its inputs are synthetic. No login or API key is required.

Optional PDF content checks use `pypdf`. In your chosen Python environment, run `python -m pip install -r requirements.txt` from the repository root. Checking that a file called `report.pdf` exists does not require this package.

## 2. Install the agent skill

For a Codex project, copy [the whole skill folder](../../skills/blackboard-assistant/) into `.agents/skills/` in the project you want to review. Preserve the directory structure. You can also run the following from the repository root, replacing the example destination with your project folder. The command refuses to replace an existing installation.

```sh
python -c "import shutil; shutil.copytree('skills/blackboard-assistant', '../my-course/.agents/skills/blackboard-assistant')"
```

Check for `my-course/.agents/skills/blackboard-assistant/SKILL.md`. Open that project in a new agent session. If you use another skill host, follow its discovery rules and keep `references/`, `scripts/`, `agents/` and `LICENSE` with the skill.

> $blackboard-assistant Read the assignment brief and the newest notice for Section B. Compare them with submission.zip. Quote the line behind each finding. Separate missing requirements from optional items and unresolved questions. Do not edit or upload anything.

For a Blackboard course, provide the specific course link and assignment. Your agent needs browser access to your authorized session. Complete sign-in in the browser yourself. Never put passwords, cookies or session URLs into a manifest. Check which documents your agent sends to its provider before sharing coursework. [Course workflow](../../skills/blackboard-assistant/references/blackboard.md).

## Use your own brief

Keep private materials outside the checkout. The following example uses a folder called `my-course` next to the repository. Run the commands from the repository root unless a step says to change directories.

```text
workspace/
├── Blackboard-Assistant/
└── my-course/
    ├── brief.md
    ├── notice.md
    └── submission.zip
```

### A. Write or review a manifest

For ordinary prose, have the agent read the original instructions and draft `manifest.json` next to the sources. Check every quotation, location, scope and revision against the originals. [Open a complete example](../../examples/zip_review/rules.json). The [manifest guide](../../skills/blackboard-assistant/references/project_review.md) covers withdrawals, conflicts, PDF rules and notebooks.

For the **limited English format** below, you can generate a draft without a model. Keep one clause per line, including the backticks around filenames. Save both files as UTF-8. Do not replace your real course materials with this sample.

`brief.md`

```text
Required at the ZIP root: `report.pdf`.
```

`notice.md`

```text
Section B only: Required at the ZIP root: `predictions.csv`.
Section B only: Due: 2026-12-17 17:00+08:00
```

Change into `my-course`. Generate the manifest **once**, using one of these commands. Choose a new output filename if `manifest.json` already contains edits.

**Bash or zsh**

```sh
cd ../my-course
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/extract_brief.py --course DATA3020 --assignment A3 brief.md notice.md > manifest.json
```

**PowerShell**

```powershell
Set-Location ../my-course
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/extract_brief.py --course DATA3020 --assignment A3 brief.md notice.md | Set-Content -Encoding utf8 manifest.json
```

Open `manifest.json` before using it. Expect two file rules, one deadline and an empty `unresolved` list for this example. Check any unmatched line manually. For other languages or complex amendments, read the original text and use a reviewed manifest. [Supported formats](../../skills/blackboard-assistant/references/source_tracking.md).

### B. Check the intended ZIP

From `my-course`, use the section that actually applies. If it is unknown, omit both `--scope` and `section=B`. Keep the source files beside the manifest.

```sh
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/review_project.py --manifest manifest.json --target submission.zip --scope section=B --format markdown
```

Markdown produces a Chinese report with the archive digest, evidence and next steps. Omit `--format markdown` for machine-readable JSON. Inspect `summary.verdict` and individual rule statuses.

| Verdict | Exit | Action |
| --- | ---: | --- |
| `pass` | 0 | Covered mandatory checks passed. Review remaining instructions. |
| `na` | 0 | No mandatory item applied. Confirm the scope. |
| `fail` | 1 | Fix the named path or other confirmed failure, then recheck. |
| Input error | 2 | Check paths, source quotations, JSON and history. |
| `unknown` | 3 | Resolve missing scope, conflicting evidence or unreadable inputs. |

### C. Recheck after a change

If `predictions.csv` is beside the ZIP or nested under a folder, put it at the ZIP root and rebuild the package yourself. Repeat the command against the intended archive. The report identifies the bytes by SHA-256. A deadline observation cannot prove when you submitted.

By default the review does not save history. Add `--history .delivery/history --record` only when you want to retain a verified rule set and its sources locally. To compare with that baseline later, use the same `--history` without `--record`. Keep this directory private. [History and source tracking](../../skills/blackboard-assistant/references/source_tracking.md).

## Migrating from DeliverMate

Existing clones can keep their local directory name. Update the remote from the checkout root with `git remote set-url origin https://github.com/ChenBalfour/Blackboard-Assistant.git`. Use `skills/blackboard-assistant/` in scripts and `$blackboard-assistant` in prompts. The script names, review flags and verdicts are unchanged. Keep local work and history separate when replacing a previous installation. Older experiment snapshots preserve their original names.
