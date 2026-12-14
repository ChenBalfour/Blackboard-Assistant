# Poster plan · DeliverMate (A9) — draft, fill {PLACEHOLDERS} after the experiment

Poster due **Dec 17, 17:00** (Shenzhen time). Rated by other groups + TAs on: quality 1 · oral 4 · overall 5. Layout follows the course sample poster template; this file holds the content blocks.

## Title

**DeliverMate — a skill that checks what you submit against what changed**

## The question (lead with this)

> A file can sit next to the ZIP and still be missing from it; a notice can apply to section B and not section A. **Does a packaged skill change what an agent produces on held-out delivery-check tasks, and what does the gain cost?**

## Method (three bullets, one figure)

- **Task**: check a submission (ZIP + files) against the original brief and later amendments; report each requirement with source, status, evidence, action. 24 synthetic held-out tasks, frozen answer keys, programmatic rubric.
- **One change**: the skill. Conditions: **bare agent · skill v1** (instructions) **· skill v2** (v1 + machine-checkable rule list & checker). Same model, same tools, same step budget, same clean workspace.
- **Metric**: task success on the rubric (verdict + every planted failure found + no false blocking finding), plus tokens and wall-clock per task.

## The skill (small box)

`skills/delivermate/` — SKILL.md + scripts: interprets briefs and amendments, binds obligations to scope, and `check_delivery.py` verifies `file_exists` / `zip_entry` rules with evidence. Offline unit tests: 21 passing.

## Main result (the comparison figure)

| Condition | Success | Verdict acc | Finding recall | FP tasks | Mean prompt tok | Mean wall (s) |
| --- | --- | --- | --- | --- | --- | --- |
| bare | {SUCCESS_BARE} | {VERDICT_BARE} | {RECALL_BARE} | {FP_BARE} | {TOK_BARE} | {WALL_BARE} |
| skill v1 | {SUCCESS_V1} | {VERDICT_V1} | {RECALL_V1} | {FP_V1} | {TOK_V1} | {WALL_V1} |
| skill v2 | {SUCCESS_V2} | {VERDICT_V2} | {RECALL_V2} | {FP_V2} | {TOK_V2} | {WALL_V2} |

Failure types per condition: {TAXONOMY_ONE_LINE}. Model & budget: {MODEL}, {SEEDS}, {BUDGET}.

## One failure case to show (honesty slot)

{BEST_FAILURE_CASE — one concrete task where a condition missed the planted issue, with the explanation}

## One limitation

Synthetic scenarios and presence-only checks: a PASS proves the file exists in the right place, never content quality; real Blackboard tasks need an authorized session. Skill token cost at load: {SKILL_TOKENS} tokens.

## Repo

github.com/ChenBalfour/DeliverMate — skill, frozen v1/v2, eval suite, harness, scorer; one command reproduces the table: `python experiments/harness/run_condition.py … && python experiments/rubric/score.py …`

## 90-second version (oral)

1. The problem: requirements change after the brief; a file on disk ≠ a file in the ZIP. (15 s)
2. What we built: DeliverMate skill; v2 adds a rule-list checker. (20 s)
3. The comparison: bare vs v1 vs v2, same model/budget, 24 frozen tasks, blind-friendly rubric. (20 s)
4. The number: success {SUCCESS_BARE} → {SUCCESS_V1} → {SUCCESS_V2} at a cost of +{TOK_DELTA} tokens/task. (20 s)
5. The honest bit: {ONE_LIMITATION} (15 s)
