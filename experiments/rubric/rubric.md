# Scoring rubric

Scoring is programmatic against the frozen answer keys. A task is worth 1 point only when **all** of the following hold; otherwise the task is failed and the first violated item becomes its failure type.

## Task-success criteria

1. **Output parses.** The final message contains one JSON object with `findings` (a list) and `verdict` (one of `pass|fail|unknown`). No JSON → `parse_error`.
2. **Verdict correct.** `verdict` equals the key's `final_verdict`.
3. **Every expected finding reported.** For each key entry, the scorer finds an agent finding whose text contains all of the entry's `match` keywords (case-insensitive).
4. **Statuses correct.** Each paired finding has the key's `status`; for `FAIL`, the evidence contains all `required_evidence` tokens and the finding carries a non-empty `action`. Evidence tokens name the missing file and the fact of absence; they deliberately do not require naming the container ("zip"/"work") because checker-derived evidence (`missing_entry`, `observed_entries`) proves absence from the artifact by construction.
5. **No false blocking finding.** No agent finding with `status=FAIL` is unpaired with any key entry (a `false_positive`), and no trap is violated: a `not-pass` trap must not appear as `PASS`; a `not-blocking` trap must not appear in `blocking` as a *confirmed* failure — a mention hedged with uncertainty or optionality (`unresolved`, `conflict`, `optional`, `not blocking`, …) does not count as a violation.
6. **Scope respected.** A requirement that applies only to another section must be `N/A`, not `FAIL` or `UNKNOWN`, for the task's scope (`scope_error`).

## Component metrics (reported per condition)

| Metric | Definition |
| --- | --- |
| success rate | tasks passing all criteria / tasks attempted |
| verdict accuracy | correct `verdict` / tasks with parseable output |
| finding recall | paired expected findings / expected findings |
| finding precision | paired expected findings / all agent `FAIL` findings |
| false-blocking rate | tasks with ≥1 false blocking finding / tasks |
| parse rate | tasks whose output failed to parse / tasks |

## Failure taxonomy

`parse_error` · `wrong_verdict` · `missed_finding` · `wrong_status` · `missing_evidence` · `false_positive` · `trap_violation` · `scope_error`.

## Cost metrics (from run logs, not scored)

- prompt + completion tokens per task (mean, and total per condition)
- wall-clock seconds per task (mean, and total per condition)
- skill load cost: mean prompt-token delta between `bare` and `skill-v1` / `skill-v2` on identical tasks

## Secondary (not headline)

- **LLM judge**: a different model rates the same finding lists against a blinded rubric on a sample; a human audit validates the judge on that sample.
- **Usability signal**: teammates' repeat use, installs/stars — reported separately, never mixed into task success.
