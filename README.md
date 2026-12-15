# Blackboard Assistant

**Teammate project** · [sophia-yisio/bb-assistant](https://github.com/sophia-yisio/bb-assistant)

[简体中文](README.zh-CN.md) · [User guide](docs/guide/README.md) · [Examples](examples/README.md) · [Research](experiments/README.md) · [MIT](LICENSE)

**Check the ZIP you are about to submit against the assignment brief and the latest announcements.** Blackboard Assistant is an independent agent skill and a set of local Python tools developed for the CUHK-Shenzhen NLP course (A9).

A notice asks Section B to add `predictions.csv`. The file sits beside `submission.zip` on your laptop. Is it actually inside the archive?

| What the checker sees | Result | Next step |
| --- | --- | --- |
| Section B, ZIP contains only `report.pdf` | **FAIL** | Add `predictions.csv` at the ZIP root and recheck |
| Section A, same ZIP | **PASS** | The CSV requirement does not apply |
| Section unknown, same ZIP | **UNKNOWN** | Confirm which section the notice covers |
| Section B, both files at the ZIP root | **PASS** | Review any requirements outside the checklist |

## Try it offline

Use Python 3.9 or newer. The demos need no account, model API or additional packages.

```sh
git clone https://github.com/ChenBalfour/Blackboard-Assistant.git
cd Blackboard-Assistant
python -B examples/zip_review/demo.py
```

The demo runs all four cases above and compares them with the expected results. It exits successfully when all four match, including the deliberately incomplete ZIP. [Read the sample output](examples/zip_review/replay/transcript.txt).

## Check your own work

**With an agent** — Copy the entire [`skills/blackboard-assistant/`](skills/blackboard-assistant/) directory into your agent's skills folder. For a Codex project, use `.agents/skills/blackboard-assistant/`. Start a new session in that project and try this prompt.

> $blackboard-assistant Read brief.md and notice.md for Section B. Inspect submission.zip. Quote the source for each missing item, list anything you cannot verify and tell me what to repack. Leave my files unchanged.

**With Python** — Run the checker on a ZIP that follows the [sample brief](examples/zip_review/brief.md) and [notice](examples/zip_review/notice.md). Replace `submission.zip` with its path.

```sh
python -B skills/blackboard-assistant/scripts/review_project.py --manifest examples/zip_review/rules.json --target submission.zip --scope section=B --format markdown
```

For a different assignment, [make a checklist from your own sources](docs/guide/README.md#use-your-own-brief). The sample checks only the two file requirements above. Omit `--format markdown` for JSON. The [optional PDF dependency](requirements.txt) is needed only for PDF content checks.

## What the skill checks

- **Announcements** — Record exact quotations, compare revisions and distinguish due dates from publication dates and late windows. [Track sources](skills/blackboard-assistant/references/source_tracking.md).
- **Files and archives** — Check exact paths, flag misplaced files and recheck the repaired package against the same requirements.
- **PDFs and notebooks** — Check supported page constraints and saved notebook structure without executing cells. [Supported rules](skills/blackboard-assistant/references/project_review.md).
- **Blackboard materials** — An agent with browser access can read authorized course pages and keep optional local teacher copies separate from student edits. [Blackboard workflow](skills/blackboard-assistant/references/blackboard.md).

### When to stop

A pass covers only the applicable checks. It cannot establish answer quality, successful upload or timely submission. Ask for clarification when the brief is unavailable, sources conflict or the scope is unclear. The reviewer never submits work or runs code from the archive. The Python demos work offline. Browser access and any model processing depend on your agent.

## Find your way around

| Goal | Start here |
| --- | --- |
| Install, migrate from DeliverMate or interpret a result | [User guide](docs/guide/README.md) |
| Run the three offline examples | [Examples](examples/README.md) |
| Inspect the installable skill | [SKILL.md](skills/blackboard-assistant/SKILL.md) |
| Understand the implementation and field check | [Documentation](docs/README.md) |
| Reproduce the research or inspect the early prototype | [Experiments](experiments/README.md) · [Pilot](experiments/pilot/README.md) |
| Run tests or contribute | [Test suites](tests/README.md) · [Contributing](CONTRIBUTING.md) |

## A9 research results

Does a skill improve an agent's ability to check a delivery? On 24 synthetic held-out tasks with two attempts each, every condition had the same four tools and 20-step budget.

| Condition | Full success | Correct verdict | Step limit reached | Mean tokens |
| --- | ---: | ---: | ---: | ---: |
| Bare | 18/48 | 35/48 | 8/48 | 30,914 |
| Skill V1 | 25/48 | 42/48 | 0/48 | 21,445 |
| Skill V2 | 19/48 | 37/48 | 5/48 | 33,848 |

The V1 gain over Bare was 14.58 percentage points. Its paired 95% interval crossed zero (−2.08 to +31.25). [First study](experiments/results/exp-001/README.md).

On **20 different synthetic tasks**, describing the checker's nested arguments while keeping V2 instructions fixed raised success from 24/40 to 32/40. Eight gains came from ten V2 step-limit failures. The result concerns the **V3-A tool description**. The current product has no equivalent agent score. Evidence is limited to one endpoint, literal scoring and AI-assisted review. Independent human review is pending.

[Recompute the 480 recorded runs](experiments/audit/README.md) · [Inspect the 13-rule repository check](docs/field-check/README.md) · [Read the limitations](experiments/audit/masked-review.md)

## License

Project code, including the original pilot, is available under the [MIT License](LICENSE). Third-party dependencies and quoted course material retain their respective terms. Blackboard Assistant is an independent student project.
