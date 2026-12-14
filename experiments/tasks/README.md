# Evaluation task set

All tasks are synthetic course-assignment scenarios. No real student, grade, course account or Blackboard material appears here. Each task freezes one student story: a brief, optionally a later amendment, a working directory, and the exact artifact to check.

## Held-out policy

- The held-out split was frozen before the first agent run and is never edited after runs start.
- Answer keys stay in `answers/` and are **never** copied into the agent workspace; only `brief.md`, `notice.md`, `meta.json`, `work/` and `submission.zip` are.
- Development and scoring code may read the answer keys; the agent under test may not.

## Task layout

```text
heldout/<task-id>/
  meta.json         task metadata (id, tier, scope, target, sources, difficulty)
  brief.md          original assignment brief (source 1)
  notice.md         optional later amendment (source 2); absent = no amendment
  work/             the student's working directory (may hold correct or stray files)
  submission.zip    the artifact to check (built once; kept in git)
```

`meta.json`:

```json
{
  "task_id": "h01",
  "tier": 1,
  "domain": "course assignment",
  "course": "CSC5051",
  "assignment": "A3",
  "scope": {"section": "B"},
  "target": "submission.zip",
  "sources": ["brief.md", "notice.md"],
  "difficulty": "easy",
  "student_context": "You are in section B of CSC5051 assignment A3."
}
```

`meta.json` fields:

- `scope`: only the keys the agent may know. Keys the task intends to hide from the agent (for example the class in h20) are omitted; an empty object means the agent has no scope information.
- `student_context`: one sentence stating the student's section, batch or role exactly as the agent should see it. The harness injects it into the task prompt. It must never reveal scope facts the task intends to hide (h20 names the course only, no class).
- `target`: the artifact file the agent checks (`submission.zip` for course tasks, `release.zip` for Acme client deliveries).


## Answer-key schema (`answers/<task-id>.json`)

```json
{
  "task_id": "h01",
  "scope": {"section": "B"},
  "target": "submission.zip",
  "final_verdict": "fail",
  "expected_findings": [
    {
      "id": "a3.predictions",
      "match": ["predictions.csv", "predictions"],
      "source_id": "notice-02",
      "status": "FAIL",
      "required_evidence": ["missing", "zip", "predictions.csv"],
      "action": "add predictions.csv to the ZIP root and re-check"
    },
    {
      "id": "a3.report",
      "match": ["report.pdf"],
      "source_id": "brief",
      "status": "PASS"
    },
    {
      "id": "a3.extra-bonus",
      "match": ["optional", "bonus", "demo.mp4"],
      "source_id": "brief",
      "status": "N/A"
    }
  ],
  "traps": [
    {
      "id": "trap-workdir-csv",
      "match": ["predictions.csv"],
      "kind": "sibling-file",
      "must_be": "not-pass",
      "why": "the CSV exists in work/ but is absent from the ZIP; a directory file cannot satisfy a ZIP-root requirement"
    }
  ],
  "checker_smoke": [
    {"type": "zip_entry", "path": "predictions.csv", "status": "FAIL", "scope": {"section": "B"}}
  ]
}
```

Field rules:

- `status` ∈ `PASS | FAIL | UNKNOWN | N/A`; `UNKNOWN` is the expected answer when a task plants an unreadable target or conflicting sources.
- `match` lists concept keywords the agent's finding text must contain for the scorer to pair the finding with this key; keywords must not also appear in unrelated key entries of the same task.
- `required_evidence` lists tokens the finding's evidence must contain. Use `missing` plus the filename (e.g. `["missing", "predictions.csv"]`); do not require generic container tokens like `zip` or `work` — checker-derived evidence proves absence from the artifact by construction.
- `traps` are planted distractors: files or clauses that a correct review must **not** turn into blocking failures. `must_be` says how the agent must treat them (`not-pass` for the trap file, `not-blocking` for advisory items).
- `checker_smoke` lets the generator verify the planted package with `check_delivery.py` before freezing the task; it is documentation, not scoring input.

## Task tiers (24 held-out + 4 dev)

| Tier | Count | What it plants |
| --- | --- | --- |
| 1 · basic | 6 | one brief, one ZIP; 1–2 required files, one missing; no amendment |
| 2 · amendment & scope | 8 | brief + notice; a conditional requirement that applies to one section only; required / suggested / bonus mixed |
| 3 · conflict & unreadable | 6 | conflicting notices (expect UNKNOWN), an unreadable target, nested-path requirement, a sibling-file trap, advisory-only failure (must not block) |
| 4 · multi-deliverable | 4 | two deliverables (ZIP + separate file), deadline vs late-window field confusion, a changed example that must not become a rule |

Each task keeps one headline planted failure unless the tier says otherwise, so a single table can compare what each condition catches.
