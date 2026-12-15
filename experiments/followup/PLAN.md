# Blackboard Assistant follow-up | 15 December 2026

The original record at commit `a362068` is preserved. The original V2 prompt predates the development-set scoring fixes. The evaluated V2 addition was guidance for using a checker available to every condition. The old harness exposed an array of opaque objects and did not load the linked rules file.

## Development decision

Use four development tasks, two repeats, to screen three cumulative changes. The schema alone resolved all eight first-call rule errors seen in the concurrent V2 control, with 8/8 strict successes. Adding a task-local observation cache tied that result and an explicit finish instruction plus last-step answer left 7/8. Advance the simplest candidate, V3-A. The original 24 items, already inspected, are used for exploratory replay only. Keep their headline table unchanged.

## Fresh transfer comparison

Before running the new items, freeze the 20 synthetic tasks in `transfer/`, input hashes, manually specified expectations and this protocol. These are new instances within an existing task family, authored by the same project assistant. They do not test deployment or independent human agreement. Use a concurrent V2 control and V3-A. Only the rule object schema differs. Same V2 skill prompt, tool list, neutral user template, 20 model steps, 4096 output tokens per call, fresh disposable workspace, requested temperature 0 and repeat identifiers 0 and 1. The endpoint is asked for deepseek-chat. Record the actual returned identifier. No assumption of deterministic seed support.

Primary endpoint is paired full-task success using the original scorer with the new keys, averaged within task over the two repeats. Report the alternative minus control in percentage points, with a descriptive 95% paired percentile bootstrap interval from 20,000 task resamples, seed 6052. Secondary outcomes include correctly completed verdicts over all attempts, first-call argument validity conditional on attempting the checker, exhausted budgets, total prompt plus completion tokens per task, initial prompt difference, and wall time. Required missing evidence uses the original literal "missing" convention, so synonymous answers can lose points. The new keys score explicit file obligations only, without extra traps. Do not compare absolute rates across sets as an intervention effect.

Use the pre-shuffled order in run.py, interleaving variants. Preserve failures. No cherry-picking, no tuning on transfer outcomes, no score-based early stopping. Stop dispatching at the shared project token guard. If incomplete, report coverage and restrict paired inference to complete tasks. No rerunning tasks in response to a low score. A transport interruption may be resumed using cached completions and keeping outstanding token reservations.

The follow-up confines checker paths to the disposable workspace and masks temporary prefixes in all arms. Prompts from a different run date are historical references only. A first-request difference measures incremental serialized context, whereas cumulative prompt costs also include every later step.
