# Blackboard Assistant evidence audit

[Version history and matched attempts](compare_notes.md) · [Task types and costs](subgroups.md)

Out of 40 paired attempts, both arms answered 30. Each passed 24 of those 30, with two gains and two losses. Among the other ten attempts, V2 exhausted its step budget and V3-A passed eight. This descriptive split accounts for the net gain. Completion itself depends on the interface.

**We found a failure in the tool interface.** In the first experiment, the model received almost no information about the internal structure of a checker rule. Across 144 trials, 143 made at least one checker request. Each of the 143 first attempts had malformed JSON or failed the checker's rule validator. The remaining trial never attempted the checker.

With the original V2 task instructions held fixed on **20 new synthetic tasks**, exposing the required rule fields increased full success from **24/40 to 32/40** and eliminated ten step-budget failures. The other prompt comparisons are less conclusive.

[AI-assisted masked review](masked-review.md) · [Sample spot check](spot-check.md) · [Follow-up plan](../followup/PLAN.md) · [Post-hoc extension](../followup/EXTENSION.md)

## 1. Reconstruct the original table

The archive at `a362068` remains intact. We matched all six original summaries by running the original scorer on the local traces. The [trial rows](tables/trials.csv) contain scalar diagnostics and no response text. The [manifest](exp-001.sha256) covers 347 files including the six local judge records and 144 task logs. The archive and logs remain local.

**Public-repository note.** The [manifest](exp-001.sha256) keeps its original
provenance meaning for the local evidence bundle (including private logs and
judge records that are not published). The public seed summaries have
sanitized paths, and the harness, task verification and follow-up driver
reference the pinned checker copy at
`experiments/skills/skill-v2/scripts/check_delivery.py` (SHA-256
`ee07beada66c714d5125429cf8dd23b5c8d1b6ab2aaee8969126f1400f6d62e0`) rather
than the evolving product checker. Re-running the manifest against this
public tree is therefore **not** a valid frozen-hash check and is not
claimed; the recomputation commands below verify the published numbers
instead.

| Condition | Full success | Correct verdict / all | Exhausted 20 steps | Mean tokens in + out | Mean time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bare | 18/48 | 35/48 | 8 | 30,914 | 11.95 s |
| V1 | 25/48 | 42/48 | 0 | 21,445 | 8.49 s |
| V2 | 19/48 | 37/48 | 5 | 33,848 | 10.03 s |

Each condition reviewed the same 24 tasks twice. Bare received a neutral prompt and the common task instructions. V1 added a review workflow. V2 added instructions about the checker. **Every arm had the same four tools**, including `run_checker`. The old harness injected only the two SKILL.md files in their respective conditions. It did not inject the linked rule reference. The old table's verdict rate excludes unparseable trials. Here all attempts are counted, with no final answer treated as unsuccessful.

The seven extra V1 successes are a net difference. On tasks requiring a fail verdict, all three conditions issued the correct verdict 24/24 times and passed the complete rubric 11/24 times. On compliant submissions they passed 7/16, 12/16 and 6/16. On unresolved submissions they passed 0/8, 2/8 and 2/8. No original condition falsely cleared a truly failing submission. These data cannot establish a reduction in false clearance.

The original V1 minus Bare difference is +14.58 percentage points, with a descriptive paired 95% percentile interval from −2.08 to +31.25. V2 minus V1 is −12.50 points [−31.25, +4.17]. Each bootstrap resample selects tasks with replacement and retains both conditions and both repeats together. The code uses 20,000 draws with RNG seed 6052. Intervals describe this sample and do not cover task-authoring bias.

### Corrections to the archived interpretation

- V1 and V2 were already in the repository at `7f3a48a`. Commit `3dc5a69` revised the rubric, evidence tokens and step budget before evaluation. The subsequent typed interface is the documented evaluation-driven intervention.
- `score.py`'s historical “skill load” column is a cumulative prompt delta across all steps. The [144 separate one-token probes](tables/first-request.csv) repeated the original first input on the current endpoint. V1 adds 783 input tokens, V2 adds 921, including the skill wrapper. These are reconstructed first-request costs. They are already included in normal model usage. Do not add them to the cumulative total.
- The original scorer checks literal tokens and greedily pairs findings using text from several fields. A correct item can lose credit if another finding mentions the same filename first. Missing N/A findings are tolerated by the scorer. Missing evidence on a FAIL can cost the entire point. `wrong_verdict` returns early, so the historical finding-recall number is affected by verdict errors.
- All 13 original parse errors were step exhaustion. Four of five V2 cutoffs repeatedly used the checker. The remaining V2 cutoff had no checker call. Repetition alone does not establish causality.

## 2. Develop and validate the revision

The four development tasks used two repeats under each new condition. The V2 control passed 5/8. V3-A exposed the nested rule schema and passed 8/8. V3-B added task-local memoization and a repeat warning, passing 8/8. V3-C added stopping guidance and a final-step answer request, passing 7/8. The simplest successful revision, V3-A, was selected before running the new transfer tasks.

On exploratory replay of the already examined 24 tasks, A, B and C passed 31, 32 and 33 of 48 attempts. Only two and four cache hits occurred under B and C respectively. Incremental effects have wide intervals. This replay informed no claim of a general caching benefit.

### New paired comparison

The 20 new fixtures and scoring keys were committed at `5e68feb` before the transfer run. They cover 8 expected failures, 8 compliant submissions and 4 cases where evidence is missing. They are synthetic variants designed by the same project assistant. Both arms used the same V2 skill text, tool implementations and names, workspace creation, task prompts, 20 model steps and a 4,096-token output limit per request. Only the nested rule description differed. The follow-up driver also confines file checks to the task workspace in both arms. The request specified `deepseek-chat`, temperature 0 and repeat IDs 0 and 1. The service identified the model as `deepseek-flash`. Repeat IDs do not guarantee deterministic sampling.

| Measure | V2 control | V3-A |
| --- | ---: | ---: |
| Full success, repeat 0 | 12/20 | 17/20 |
| Full success, repeat 1 | 12/20 | 15/20 |
| Full success overall | 24/40 | 32/40 |
| Correct final verdict over all attempts | 26/40 | 36/40 |
| Valid rule arguments on first attempted call | 0/39 | 38/40 |
| Malformed rule calls / all checker calls | 229/288 | 2/44 |
| Exhausted step budget | 10/40 | 0/40 |
| Mean steps | 10.45 | 4.28 |
| Mean tokens in + out | 33,074 | 10,481 |
| Mean elapsed time | 14.09 s | 6.41 s |

Seven tasks improved on average, twelve tied and one declined. The estimated difference was +20 points [+5, +37.5]. The 68.3% token reduction compares whole attempts, including failures. Mean time also reflects API load and concurrency. One control case never attempted the checker, so only 39 control attempts enter the first-call denominator. Neither arm produced an incorrect clearance, and both incorrectly blocked two compliant attempts. The clearest gain was completing a valid review before exhausting the budget.

A remaining failure is t02. The file `figures/map.svg` existed, yet the model required a separate physical directory entry for `figures/`. A ZIP can represent the folder through the nested path. The later local utility handles this case. It was not used in these trials.

### What is left for skill text to do?

After the paired study we ran two additional prompt conditions under the same typed schema and reused the existing V3-A observations. The [extension](tables/extension-summary.csv) gives Bare 29/40, V1 30/40, V2 prompt 32/40. The V2-prompt advantage over Bare was 7.50 points [−5, +22.50]. This later batch is exploratory. It is consistent with an important role for interface clarity. It does not prove either that the skill is unnecessary or that it reliably improves all task types.

## 3. Judge audit and human review

A condition-masked judge from the same model family is a secondary signal. Programmatic scoring remains frozen.

| Batch | Completed answers sent to judge | Agreement on completed answers | No final answer |
| --- | ---: | ---: | ---: |
| Original h01–h08 | 46 | 27/46 | 2 |
| Additional h09–h24 | 85 | 70/85 | 11 |
| Fresh V2 versus V3-A | 70 | 64/70 | 10 |

The prior figure 29/48 counted two automatic failures as agreements. For all 131 completed original responses, agreement is 97/131. In all 34 disagreements the judge accepted a response the program rejected. This does not tell us which was correct. The new 70-response batch had five disagreements in that direction and one in the opposite direction. No human ratings were generated by the project assistant.

An offline review packet was prepared before extending the judge. It contains all 19 original h01–h08 disagreements, one randomly selected matching case per run and three additional parseable examples each from tiers 2, 3 and 4. Its 34 responses are deliberately enriched for hard cases. That human review has **not been completed**: no human ratings exist, and the participant should open only the review HTML and export the completed JSON; the answer map stays on the analyst's machine. Abstentions are excluded from binary pairs and counted separately.

The project assistant completed that packet as an **AI-assisted
condition-masked review** (no human rater): 25 accept, 8 reject, 1 unsure.
Against the programmatic score it agrees 19/33 (kappa 0.2759); against the
early model review 17/25 (kappa 0); the 9 later answers match the labels in
[judge-remaining.csv](tables/judge-remaining.csv) and agree with the later
model review on 5/8. The packet over-samples disagreements and cannot be
extrapolated. Details and the offline recomputation are in
[masked-review.md](masked-review.md) (`python -B
experiments/audit/masked_review.py`); a sample re-check of eight frozen tasks
is in [spot-check.md](spot-check.md).

## 4. Reproduce the statistics without API calls

From the repository root, using Python 3.9+:

```sh
python -B -m unittest discover -s tests
python -B experiments/audit/check_tables.py
python -B experiments/audit/compare_pairs.py
python -B experiments/tasks/verify_tasks.py
python -B experiments/audit/masked_review.py
```

The commands need Python 3.9+ and the standard library only; the reported
runs used Python 3.11.5 with pypdf 6.19.0. The second command checks 480
unique trial rows across the studies, paired intervals, measured context
costs and per-batch usage. The 40 V3-A transfer rows also appear in the
extension table and are counted once. Recreate the charts locally with
Matplotlib and NumPy via `python experiments/audit/figures.py` (optional;
figure images and the poster are not published yet). No API calls are needed.

Local maintainer commands that need the ignored original records:

```sh
python -B experiments/audit/freeze.py
python -B experiments/audit/analyze.py
python -B experiments/followup/analyze_runs.py
python -B experiments/audit/review.py
python -B experiments/audit/review.py --compare PATH_TO_COMPLETED_JSON
```

### Optional model replication

The following commands are dry runs. Adding `--online` uses the configured DeepSeek account and spends tokens. Use a fresh clone with an independent budget for a new experiment. The shared ledger reserves input and output headroom before dispatch, and preserves uncertain requests against its cap. Do not erase the usage ledger or active lock to rerun a trial.

```sh
python experiments/followup/run.py dev --variants skill-v2 v3a v3b v3c --workers 6
python experiments/followup/run.py replay --variants v3a v3b v3c --workers 8
python experiments/followup/run.py transfer --variants skill-v2 v3a --workers 6
python experiments/followup/run.py transfer --variants typed-bare typed-v1 --workers 5
```

To rebuild the original three conditions with a separate budget, see [exp-001](../results/exp-001/README.md). Its original runner lacks the new spending guard. The new run ledger total excludes the 4,137,902 previously consumed task tokens. This follow-up used 4,540,933 trial tokens, 192,732 first-request probe tokens and 119,099 additional judge tokens. Total **4,852,764**. The provider reported usage for all 2,031 requests.

## Post-hoc sensitivity checks

Run `python -B experiments/audit/robustness.py` on the released rows. On the 20 fresh tasks the two-repeat success count changed by −1 for one task, 0 for twelve, +1 for five and +2 for two. Removing any one task leaves a gain of 15.79 to 23.68 percentage points. Each task used fewer mean tokens with V3-A. For the 30 jointly completed pairs, mean token totals were 18,243 versus 10,514, conditional on the observed completion pattern.

A two-sided label-swap calculation keeps both repeats of a task together and counts absolute differences at least as large as observed. Under within-task exchangeability, only eight nonzero task differences contribute, giving a discrete tail of 14/256 (0.05469). This exploratory check tests a different assumption from the planned 20,000-draw bootstrap. We retain both and avoid declaring population-level significance. The later typed Bare to typed V2 comparison has a much wider range of plausible effects than its point estimate suggests.

[Offline preflight and future study design](../next/README.md) · No new online runs.
