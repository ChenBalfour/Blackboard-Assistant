# What changed in Blackboard Assistant?

**The eight extra full passes came from cases where the original interface ran out of steps.** On the 30 matched attempts in which both agents answered, each earned 24 full passes. The data support a gain in completion under a fixed budget. A broader claim about answer quality needs more evidence.

## What the agent actually saw

| Milestone | Evidence and interpretation |
| --- | --- |
| `7f3a48a` | The original V1 and V2 instruction files were already present. Bare received the neutral system prompt. V1 added the review procedure. V2 added a checker paragraph and a reference to the rule format. The harness injected the instruction text alone. All three conditions had the same four tools, including the checker. |
| `91cc842` → `3dc5a69` | The original set contained 4 development and 24 held-out tasks. Development feedback changed the scoring of hedged statements and evidence, and raised the step limit from 12 to 20. The V1 and V2 instructions remained unchanged. |
| `ecc09ac` → `a362068` | Two runs per task and condition gave Bare 18/48, V1 25/48 and V2 19/48. Of 144 attempts, 143 tried the checker. Every first attempt failed rule validation or JSON parsing. One never tried it. |
| `5e68feb` | V3-A retained V2 instructions and specified the nested rule fields. In development, V2 passed 5/8, V3-A 8/8, V3-B with repeated-call caching 8/8 and V3-C with extra stopping guidance 7/8. The simplest successful revision advanced. Replay on the inspected 24 tasks is exploratory. The 20 new synthetic tasks and their keys were committed before the paired comparison. |
| `6d37de9` | The team recorded the new comparison and planned an extra prompt comparison under the same typed interface. That later comparison reused 40 V3-A attempts. The complete product workflow, including change tracking, was developed separately. |

**A9 interpretation.** The available history supports an evaluation-driven interface revision after the original three-way comparison. It cannot establish that the original V2 prompt itself was rewritten after the recorded development review. Under identical typed rules on the new items, the later Bare, V1 and V2 prompt comparison gave 29, 30 and 32 passes out of 40 respectively. The V2 versus Bare paired interval spans −5 to +22.5 percentage points. The later comparison was exploratory.

## A real trace from a synthetic task

In t15 the ZIP contained `edges.tsv` and the working directory held `nodes.tsv`. Both were required inside the ZIP. These shortened examples preserve the fields from the first checker attempt for `nodes.tsv` in repeat 0.

**Original interface.** The model supplied a flat rule. Validation stopped at a missing `strength` field in the first rule of the call.

```json
{"id":"R3","requirement":"nodes.tsv present at the root of project.zip","source":"brief.md","type":"zip_entry_exists","entry":"nodes.tsv"}
```

**Typed interface.** The schema made `id`, `strength` and `check` required. It specified the allowed check types and the relative path.

```json
{"id":"R2","strength":"required","check":{"type":"zip_entry","path":"nodes.tsv"}}
```

| t15 | Original V2 interface | V3-A |
| --- | --- | --- |
| Repeat 0 | 18 checker attempts, 20 steps, 71,476 tokens. No final answer. | 1 checker attempt, 4 steps, 9,683 tokens. Full pass. |
| Repeat 1 | Full pass. | Correct overall verdict. The frozen scorer flagged a wrong finding status. |

This second repeat is a useful counterexample. Valid arguments alone cannot establish a correct, well-supported review. See [the paired attempts](tables/pair-rows.csv) and [the underlying rows](tables/transfer-trials.csv).

## Where did the gain come from?

Each pair uses the same task and repeat index. All attempts count toward the primary endpoint. Both conditions used the same V2 prompt and 20-step budget. The service returned `deepseek-flash` for the follow-up calls requested as `deepseek-chat`. Matching repeat IDs does not guarantee identical random draws.

| Matched attempts | Pairs | V2 passed | V3-A passed | Gained | Lost | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Both answered | 30 | 24 | 24 | 2 | 2 | 0 |
| Only V3-A answered | 10 | 0 | 8 | 8 | 0 | +8 |
| All | 40 | 24 | 32 | 10 | 2 | +8 |

In the 30 shared completions, 22 passed in both arms and four failed in both. Correct **verdict** counts there were 26 and 27. A full pass additionally requires the expected findings and supporting evidence. This decomposition conditions on an outcome of the intervention. It is descriptive and cannot identify a causal effect on reasoning accuracy.

On all 20 new tasks, seven improved on average, twelve tied, one declined. The primary difference was +20 percentage points, with a paired 95% bootstrap interval of +5 to +37.5 points (20,000 task resamples, both repeats retained, seed 6052). Mean tokens per attempt dropped from 33,074 to 10,481. The interval reflects this synthetic sample. Generalization to real coursework and other models remains untested.
