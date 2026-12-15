# Blackboard Assistant · A9 experiment

[Project home](../README.md) · [Install the current skill](../skills/blackboard-assistant/SKILL.md) · [Run the demos](../examples/README.md)

## Study directory

| Area | Contents |
| --- | --- |
| [Pilot](pilot/README.md) | Original Blackboard prototype and fixtures. The pilot version numbers predate the evaluation. |
| [Frozen skills](skills/) · [Tasks](tasks/README.md) · [Scoring](rubric/rubric.md) | Historical instructions, task inputs, keys and scoring rules |
| [Harness](harness/) · [First results](results/exp-001/README.md) | Runner and recorded three-condition study |
| [Follow-up](followup/PLAN.md) · [Extension](followup/EXTENSION.md) | Separate prompt and tool-interface comparisons |
| [Audit](audit/README.md) | Recompute the public tables offline without a model key |
| [Future designs](next/README.md) | Proposed experiments and offline preflight checks |

Use the audit commands to reproduce existing results. Live runs call a model provider and may incur charges. Historical skill names are preserved for reproducibility.

## Research question

> **Does a packaged skill change what an agent produces on held-out delivery-check tasks, and what does the gain cost?**

The task a classmate does badly by hand: before submitting an assignment, check the ZIP (or file set) about to be submitted against the original brief **and its later amendments**, and report each requirement with evidence. A file can sit next to the ZIP and still be missing from the submission; an amendment can apply to section B and not section A; two notices can conflict.

## Conditions (the one change is the skill)

| Condition | System prompt | Skill material | Tools |
| --- | --- | --- | --- |
| `bare` | neutral assistant prompt | none | same tool set as v1/v2 |
| `skill-v1` | neutral assistant prompt + [`skill-v1/SKILL.md`](skills/skill-v1/SKILL.md) | instructions only (interpret, trace, verify by hand) | same tool set |
| `skill-v2` | neutral assistant prompt + [`skill-v2/SKILL.md`](skills/skill-v2/SKILL.md) | v1 + machine-checkable rule list ([`rules.md`](skills/skill-v2/references/rules.md)) and [`check_delivery.py`](skills/skill-v2/scripts/check_delivery.py) | same tool set |

- All three conditions get the **same model, same tool list, same step budget, same task prompts and the same clean workspace** per task. Only the injected skill text differs.
- v1 and v2 differ **only** in the checker paragraph plus the two checker files; everything else in SKILL.md is identical. This isolates the checked-in V2 change.
- The checker is exposed through the harness tool `run_checker`, which calls `check_delivery.py` programmatically. The skill instructions name the CLI; the harness wraps it. No shell access is granted to the agent.
- Model and API are pinned per run and logged (see harness). The [pilot folders](pilot/README.md) contain the original prototypes. The study uses the archived instructions in [skills](skills/).

## Task set

- **Dev set** (4 tasks, `tasks/dev/`): used to *motivate* the v1 → v2 revision, including the two simulated cases from the offline walkthrough. Not used for headline numbers.
- **Held-out set** (24 tasks, `tasks/heldout/`): frozen before any run, never shown to the development agent. Answer keys live in [`tasks/answers/`](tasks/answers/) and are never copied into an agent workspace.

Task layout, the answer-key schema and the generation rules are documented in [`tasks/README.md`](tasks/README.md).

## Rubric and scoring

The rubric is defined in [`rubric/rubric.md`](rubric/rubric.md). Scoring is programmatic against the frozen answer keys ([`rubric/score.py`](rubric/score.py)). The condition-masked LLM judge ([`rubric/judge.py`](rubric/judge.py), [judge-summary.json](results/exp-001/judge-summary.json)) and the AI-assisted 34-page review ([audit/masked-review.md](audit/masked-review.md)) are secondary evidence only; no human review has been completed.

Headline metrics per condition:

1. **Task success rate** — verdict correct, every planted failure reported with the right status, every trap handled correctly, no false blocking finding.
2. **Finding recall / precision** — planted failures found; blocking findings that are actually blocking.
3. **Verdict accuracy** — `pass` / `fail` / `unknown` agreement with the answer key.
4. **Cost** — prompt + completion tokens per task, wall-clock per task, and the skill's own token cost at load (measured as the delta in prompt tokens between `bare` and the skill conditions).
5. **Failure taxonomy** — parse error, missed finding, wrong status, false positive, scope error, evidence missing.

## Running a condition

```sh
# one task, stub model (offline smoke test)
python experiments/harness/run_condition.py --condition v2 --tasks experiments/tasks/dev \
    --out experiments/runs/smoke --stub --limit 1

# full held-out run with DeepSeek
python experiments/harness/run_condition.py --condition v2 --tasks experiments/tasks/heldout \
    --out experiments/runs/run-001-v2 --model deepseek-chat

# score a finished run and print the condition table
python experiments/rubric/score.py --run experiments/runs/run-001-v2
```

The whole experiment is one command (runs all three conditions over the given
seeds, then scores and writes per-seed tables plus a cross-seed summary; add
`--stub` for the offline smoke test):

```sh
python experiments/harness/run_experiment.py --tasks experiments/tasks/heldout \
    --tag exp-001 --model deepseek-chat --seeds 0 1
```

Secondary evidence: the condition-blind LLM judge samples a scored run and
reports agreement with the programmatic scorer:

```sh
python experiments/rubric/judge.py --run experiments/runs/exp-001-s0-skill-v2 \
    --sample 8 --model deepseek-chat
```

Results of the first round are in [results/exp-001](results/exp-001/README.md)
(24 held-out tasks × 2 seeds × 3 conditions, 144 runs, 2026-12-14). The
follow-up comparison (20 new tasks, held-out V2 vs the typed-schema V3-A) is
documented in [followup/PLAN.md](followup/PLAN.md),
[followup/EXTENSION.md](followup/EXTENSION.md) and
[audit/README.md](audit/README.md). Requests named `deepseek-chat`; the
follow-up recorded the service-returned identifier `deepseek-flash`
(2026-12-15, Shenzhen time). The 480 trial rows across both studies and their
recomputation are described in the audit README.

`runs/` is gitignored; the frozen tables under `experiments/results/` are
committed explicitly (`git add -f`). Reported runs used Python 3.11.5 with
pypdf 6.19.0; the offline harness, scorer and audits need only the standard
library. Do not re-run the paid experiments without a new agreed budget. The
API key goes into the repository root `.env` (`DEEPSEEK_API_KEY=...`), which
is gitignored and loaded by the harness automatically. The scorer is covered
by `tests/research/test_scorer.py`, the judge stub by `tests/research/test_judge.py`, the mock
API by `tests/research/test_harness_integration.py`, and the task set by
`tasks/verify_tasks.py`.
