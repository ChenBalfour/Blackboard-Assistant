# Final report outline · DeliverMate (A9) — due Dec 25, 23:59

Six pages max of main text in the course template. Fill {PLACEHOLDERS} from the frozen runs; keep the failures honest.

## Abstract / Introduction
- One-sentence question: *Does a packaged skill change what an agent produces on held-out delivery-check tasks, and at what cost?*
- One-sentence result: *On 24 frozen delivery-check tasks, skill v1 raised task success from {SUCCESS_BARE} to {SUCCESS_V1}, and the v2 checker revision raised it further to {SUCCESS_V2} at +{TOK_DELTA} tokens per task.*
- One limitation: *Synthetic scenarios and presence-only checks; content quality is out of scope.*

## Related work
- Agent Skills open standard (Anthropic, Dec 2025) — skills as load-on-demand folders; cite spec + `anthropics/skills`, `superpowers`, `vercel-labs/agent-skills`.
- Skill evaluation practice: claude plugin eval, the skill-eval playbook posts — "measure whether a skill changes outputs".
- Agent harness discipline: SWE-bench [1], MLE-bench [2] — sealed tasks, frozen splits, executable checks.
- Gap: public skill evals focus on repo-fixing/artifact tasks; few measure a *requirement-tracking* skill on *amendment + scope* scenarios with per-finding evidence.

## Method
- Task definition and why classmates do it badly by hand (three failure modes: sibling-file confusion, scope confusion, amendment-as-replacement confusion).
- Conditions: bare · v1 · v2; identical model, tools (read/list/list_zip/run_checker), step budget, workspace; the only delta is the injected skill text. v2 = v1 + rules.md + check_delivery.py (checker exposed as a hermetic tool).
- Task set: 4 dev (motivating the v2 revision, incl. the walkthrough cases) + 24 held-out; tiers: basic / amendment & scope / conflict & unreadable / multi-deliverable; frozen answer keys never enter the agent workspace.
- Rubric: parse → verdict → per-finding pairing (match keywords) → status → evidence → traps (sibling file, advisory-as-blocking) → false positives; programmatic, deterministic.
- Metrics: task success (primary), verdict accuracy, finding recall/precision, false-blocking rate, failure taxonomy, tokens & wall-clock, skill load cost (prompt-token delta).
- Model, seeds, temperature, dates, spend table.

## Evaluation & Results
- The three-condition table + the success-rate figure + cost table (from `experiments/results`).
- Ablation: v1 vs v2 isolates the checker; per-tier breakdown (where each condition loses points).
- Failure taxonomy table with a named example per class.

## Failures and limitations
- One concrete failure case per condition with explanation (e.g., bare agent passing the sibling-file trap; v1 misreading a conflicting notice).
- What the result does not show: content quality, live Blackboard, real classmates (usability signal pending), second-agent bonus not run.

## Contribution & generative-AI use statements
- Who did what (fill with the team).
- Material AI use: coding (harness, checker), task-scenario drafting (human-reviewed), scoring (programmatic, not LLM-judged — or say if a judge is added), writing (drafting with {TOOLS}, human-edited).
