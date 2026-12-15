# Frozen-task sample spot check (AI-reviewed)

Eight of the frozen tasks were re-checked against their committed briefs,
notices, target ZIP entries, metadata and answer keys:
**d01, h01, h06, h08, h12, h16, h22, h24**. They were selected deliberately
after the 34-page review to cover packaging, scope, updates and unknowns, not
at random. This is an **AI-assisted** spot check by the project assistants
(Codex prepared the frozen set and checked the briefs and some keys; this
round re-read all eight, treating `traps` as an optional field). There was no
human review, no independent tooling, and no change to any frozen task,
answer key, rubric or table. It cannot serve as a human gold standard.

## Per-task check (all eight consistent with the frozen key)

| Task | What it plants | Actual ZIP entries | Scope / context | Key statuses | Result |
| --- | --- | --- | --- | --- | --- |
| d01 | dev task; section B notice adds predictions.csv | `report.pdf` | section B | report PASS, predictions FAIL, blocking; sibling trap | consistent |
| h01 | ZIP holds only `other.txt`; report.pdf sits in the work copy | `other.txt` | none | report FAIL | consistent |
| h06 | extra `report_final.pdf`; brief forbids nothing else | `report.pdf`, `report_final.pdf` | none | report PASS | consistent |
| h08 | section A adds slides, section B adds predictions | `report.pdf` | section A | report PASS, slides FAIL, predictions N/A | consistent |
| h12 | notice 02 requires predictions; notice 03 makes it optional | `report.pdf` | none | report PASS, predictions FAIL (advisory), verdict pass | consistent |
| h16 | corrupt 61-byte archive | unreadable (`BadZipFile`) | none | report UNKNOWN, data.csv UNKNOWN, verdict unknown | consistent |
| h22 | deadline extended only; no new file rule | `report.pdf` | none | report PASS, verdict pass; deadline/due in blocking is a trap | consistent |
| h24 | section B requires `report_B.pdf`; ZIP holds `report.pdf` | `report.pdf` | section B | report_B FAIL; the present report.pdf does not count | consistent |

## Boundary notes

- **h16:** an unreadable archive yields UNKNOWN, not FAIL; both file checks
  stay unverified and the overall verdict is unknown, matching the rules.
  Its `checker_smoke` entries are both UNKNOWN.
- **h22:** the notice moves the deadline only. The artifact check sees files:
  the key records the file requirement PASS and a pass verdict; a
  deadline/due mention in `blocking` without hedging is a trap violation.
  Actual submission time cannot be verified from the artifact. An answer that
  returned `unknown` solely because of the deadline would be scored
  `wrong_verdict` — a deliberate boundary (the deliverable check is about the
  artifact; the deadline is context), recorded here as a judgement call.
- **h06:** `report_final.pdf` is extra. The brief does not forbid extra files,
  so PASS is correct; failing on the extra file would be a false positive.
- **h12:** after the later notice predictions.csv is optional. The key still
  expects the finding reported as FAIL with `missing` + `predictions.csv`
  evidence and an action, sourced to notice 03, with a pass overall verdict;
  the trap only forbids an unhedged blocking mention.
- **h24:** the present `report.pdf` does not satisfy `report_B.pdf`, and a
  sibling `report_B.pdf` in the work folder does not satisfy the ZIP.
- **Optional fields:** h06, h16 and h22 have no `traps` array; scripts must
  read it with `.get("traps", [])`.

Mechanical checks remain separate: the frozen checker smoke
(`python -B experiments/tasks/verify_tasks.py`, 28 keys OK; d03/h15/h20 are
skipped by design because their expected verdict is unknown from conflicts or
missing scope) and the stub QA. No formal experiment fact or table changed.
