# Dev-set findings (eval-driven revision record)

The dev set (d01–d04, the walkthrough scenarios) is run against the real API
before the held-out set. Its purpose is exactly what A9 asks for: find where
the harness, rubric or skill is wrong, and fix it **before** freezing the
held-out runs. This file records what the dev runs changed. Dev run details:
model `deepseek-chat`, seed 0, 20-step budget, run dirs `experiments/runs/dev20-*`
(kept out of git).

## What the dev runs showed

First pass (12-step budget): the bare agent repeatedly re-ran the checker and
d02/d04 were cut off mid-loop. Two rubric problems surfaced after scoring:

1. **Over-strict `not-blocking` trap on conflict tasks (d03).** All three
   conditions correctly returned `verdict=unknown` for the conflicting-notice
   task, but named the conflicted item in their `blocking` list *with explicit
   uncertainty* ("unresolved", "conflicting same-day announcements"). The trap
   treated any keyword mention in `blocking` as treating the item as a
   confirmed failure. Fix: the trap now fires only on **unhedged** blocking
   mentions (see [`rubric.md`](rubric/rubric.md) criterion 5); a hedged mention
   does not violate it.
2. **Over-strict `required_evidence` tokens.** Skill v2's FAIL evidence on d01
   came straight from the checker (`missing_entry="predictions.csv"`,
   `observed_entries=[...]`), which proves absence from the ZIP by
   construction — but the answer key demanded the literal token `zip`. Fix:
   the 28 frozen answer keys now require `missing` plus the filename, and
   deliberately do not require container tokens.

Both recalibrations were committed (3dc5a69) before any held-out run; the
held-out answer keys were otherwise untouched since their generation.

## Dev results after calibration (seed 0, 20 steps)

| condition | success | notes |
| --- | --- | --- |
| bare | 2/4 | d03: reports the conflicted item as FAIL under one notice (`wrong_status`); d04: never converges on the unreadable archive, exhausts 20 steps (`parse_error`) |
| skill-v1 | 4/4 | instructions alone fix scope binding, conflict handling and the unreadable-target loop |
| skill-v2 | 4/4 | checker-verified evidence passes the rubric |

The two bare failures are genuine behavior differences, not harness artifacts:
the bare agent treats one side of a conflict as confirmed (d03) and loops on a
corrupt ZIP (d04, 20 consecutive checker retries), while both skill versions
stop and report UNKNOWN. These become the failure-analysis examples in the
write-up.

## Step-budget note

The 12-step budget from the original design truncated competent reviews
(dev runs took up to 20 steps on the hardest tasks, mostly tool exploration).
The experiment therefore uses a 20-step budget for **all** conditions; the
step count itself is logged per task and reported as a cost signal.
