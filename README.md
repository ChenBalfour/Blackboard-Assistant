# DeliverMate

**Check what you are about to submit against what was actually requested.**

[中文说明](README.zh-CN.md) · [Skill](skills/delivermate/SKILL.md) · [A9 roadmap (中文)](docs/roadmap.md) · [Design notes](docs/implementation.md) · [Evidence audit](experiments/audit/README.md) · [Field check (真实场景验收)](docs/field-check.md) · [Contributing](CONTRIBUTING.md)

DeliverMate is an agent skill for requirement tracking and read-only delivery verification, built as the CUHK-Shenzhen NLP course A9 final project. An agent reads the authorised brief and later notices, records each obligation with its exact quotation, and checks one specific artifact (a ZIP, a file set, a PDF or a notebook). Python scripts verify only observable facts and never execute, edit or submit the work.

[Track teacher versions, review deadlines and replay a simulated client amendment](skills/delivermate/references/source_tracking.md). These later features have separate offline tests and no agent-level score.

## A file can exist and still be missing

A new notice asks Section B to include `predictions.csv` at the root of the ZIP. The file sits next to the ZIP, but the archive contains only `report.pdf`.

| Case | Verdict | Evidence |
| --- | --- | --- |
| Section B | **FAIL** | The required CSV is absent from the archive |
| Section A | **N/A** for the CSV | The additional requirement applies only to Section B |
| Unknown section | **UNKNOWN** | The notice alone cannot establish applicability |

`python -B examples/zip_review/demo.py` shows this end to end, and `docs/workflow.html` is an offline walkthrough with the original notebook example and two simulated delivery cases.

## Install and run

Requirements: Python 3.9+ (reported runs used **Python 3.11.5**). Only the optional PDF checks need a third-party package, **pypdf 6.19.0** (`requirements.txt`); everything else uses the standard library.

```sh
git clone https://github.com/ChenBalfour/DeliverMate.git
cd DeliverMate
python -B -m unittest discover -s tests -v     # offline, no API key or login
python -B examples/zip_review/demo.py          # Issue #12 replay demo
python -B examples/project_review/demo.py      # manifest, update and history demo
python -B docs/field-check/field_check.py      # real-scenario check of this repo
```

To use the skill, copy `skills/delivermate/` into your agent's skill directory (for Codex, for example `.agents/skills/delivermate/`). The skill folder is self-contained: `SKILL.md`, `references/` and `scripts/`.

## What works today (product V3)

| Component | What it does |
| --- | --- |
| `skills/delivermate/SKILL.md` | Use/do-not-use boundaries, evidence rules, required reading for manifests and content checks; never submits or edits |
| `scripts/review_project.py` | Reviews one target against an evidence-backed manifest: exact quotations, rules, scope, conflicts, withdrawals, local history, content checks; JSON or `--format markdown` |
| `scripts/check_delivery.py` | Small read-only checker for `file_exists` and `zip_entry` (file and directory entries); same verdict semantics |
| `scripts/check_update.py` | Compares two rule versions against the same target (changes, conflicts, revision rules) |
| `scripts/rule_history.py` | Local content-addressed history snapshots linked by hashes |
| `scripts/inspect_pdf.py` / `inspect_notebook.py` | Static PDF page/size/heading and notebook cell/output checks (no OCR, no execution) |
| `examples/zip_review/` | Offline CSV-missing / exemption / rebuilt-ZIP demo with actual replay output |
| `examples/project_review/` | Offline manifest, update and history demo |
| `experiments/` | Frozen 24 held-out + 4 dev tasks, harness, rubric, first-round and follow-up results, audits |
| `tests/` | Offline unittest suite covering scripts, checker edge cases, demos, scorer, judge, field check |

Read-only boundaries: a PASS proves that a required path exists (or a stated PDF/notebook fact holds); it never proves content quality. Unreadable targets, missing scope or conflicting sources yield UNKNOWN. A review never uploads, submits or edits the work. See "Do not use DeliverMate when" in [SKILL.md](skills/delivermate/SKILL.md).

## Research question and evidence

The A9 question: **does a packaged skill change what an agent produces on held-out delivery-check tasks, and what does the gain cost?** All reported runs are offline to recompute; no additional paid experiments were run in phase 3.

- **First round, 24 held-out tasks × 2 repeats × 3 conditions = 144 runs** (requested model `deepseek-chat`, 2026-12-14, same four tools and 20-step budget for every arm):

| Condition | Full success | Correct verdict / all | Exhausted 20 steps | Mean tokens in+out |
| --- | ---: | ---: | ---: | ---: |
| Bare | 18/48 (37.50%) | 35/48 | 8 | 30,914 |
| Skill V1 | 25/48 (52.08%) | 42/48 | 0 | 21,445 |
| Skill V2 | 19/48 (39.58%) | 37/48 | 5 | 33,848 |

V1 minus Bare is +14.58 percentage points, but the descriptive paired 95% interval is −2.08 to +31.25 (it crosses zero), so V1 is **not proven** significantly better; V2 did not beat V1 in this sample. Details: [experiments/results/exp-001](experiments/results/exp-001/README.md) and [audit README](experiments/audit/README.md).

- **Follow-up, 20 new synthetic tasks × 2 repeats**: the same V2 skill text with a structured (nested) rule-tool description, V3-A, versus the old opaque description. Full success rose from 24/40 (60%) to **32/40 (80%)** (+20 points; descriptive 95% interval +5 to +37.5), mean tokens per attempt fell from 33,074 to 10,481, and step-budget exhaustion from 10/40 to 0/40. On the 30 attempts where both arms answered, each passed 24/30; the eight extra passes came from ten V2 budget exhaustions. The requested model was `deepseek-chat`; the service returned `deepseek-flash` for these calls (2026-12-15).

**The clearest current finding is that the tool-interface description materially affects task completion. The evidence does not show that the full product V3 improves semantic judgement overall.**

**Product V3 vs experimental V3-A.** V3-A is a frozen *instruction + tool-schema* condition (same V2 skill text, only the nested rule description changed) used in the controlled comparison. Product V3 is the installable skill with the review workflow, history, PDF/notebook checks and Markdown report described above; it adds features and has **not** been evaluated under the same matched-budget protocol. `pilot/` holds the early Blackboard prototypes; experimental V1/V2 are frozen instruction conditions, not the V3 product.

- **Limit of secondary evidence:** the 34-page review is an **AI-assisted condition-masked review** (not human blind review and not a human gold standard); it agrees with the programmatic score 19/33 (Cohen's kappa 0.2759) and over-samples disagreements. See [masked-review.md](experiments/audit/masked-review.md) and [spot-check.md](experiments/audit/spot-check.md). No human review has been completed.
- **Scale and cost:** 480 unique task runs across the studies (144 first round, 32 development, 144 replay, 80 fresh paired, 80 prompt extension); 4,852,764 tokens in total reported usage.
- **Replay / audits offline:** `python -B experiments/tasks/verify_tasks.py`, `python -B experiments/audit/check_tables.py`, `python -B experiments/audit/compare_pairs.py`, `python -B experiments/audit/masked_review.py`.

**Limits.** Tasks are synthetic and authored with AI assistance; held-out, but not real coursework. Only one model endpoint was used and repeat IDs do not guarantee deterministic sampling. Exact API model versions and dates are recorded in the experiment READMEs; the first-round logs store the requested name only. Programmatic scoring is literal and coarse; its known failure modes and the AI-assisted review are reported, not hidden. "when not to use it": no readable requirements, content-quality judgement, submission/editing requests, unresolved conflicts, or unrelated browsing.

## Repository map

- `skills/delivermate/` — the skill, references and scripts
- `examples/` — the two offline demos with replay output
- `experiments/` — tasks, harness, rubric, results, audit, follow-up protocol and extension
- `tests/` — offline unittest suite
- `docs/` — roadmap, design notes, workflow walkthrough, field check (with manifest and reports)
- `pilot/` — original V1/V2 Blackboard prototypes kept unchanged

## Field check and status

[Field check (Issue #18)](docs/field-check.md) runs the product against the real A9 course requirements extracted from the course guide (pages 4, 5, 16) and course website, on a snapshot of this repository. The course does not require a ZIP for the A9 repository; the script uses a ZIP only as a read-only test carrier. The check passes with 13/13 rules on the intact snapshot, blocks correctly on a simulated deletion of `SKILL.md` and the three-condition table, and returns to an identical pass after restore.

This repository is maintained by the A9 project team. It is currently public on GitHub; the team has **not** selected a public license, so no license is granted. Do not upload private materials (raw answers, condition mappings, credentials, original course files). See [CONTRIBUTING.md](CONTRIBUTING.md).
