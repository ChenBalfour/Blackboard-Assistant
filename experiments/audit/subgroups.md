# Which tasks benefit? An exploratory breakdown

**The results do not support a steady increase in benefit with difficulty.** The easiest group contains only four tasks. It had the largest observed V1 gain in the original difficulty labels. Different groups also had different rates of unfinished reviews.

![Success rates by task group](strata.svg)

## Keep the comparisons separate

| Original difficulty | Tasks | Bare | V1 | V2 |
| --- | ---: | ---: | ---: | ---: |
| Easy | 4 | 1/8 | 4/8 | 4/8 |
| Medium | 13 | 14/26 | 15/26 | 12/26 |
| Hard | 7 | 3/14 | 6/14 | 3/14 |

The frozen task **tiers** group types of work. They are distinct from the difficulty labels. In tier 4, which includes separate files and changes to examples or deadlines, V2 passed just 1/8 attempts versus V1's 5/8. With four tasks this is a signal for error inspection. It cannot establish a general penalty for detailed instructions.

| New synthetic tasks | Tasks | Original V2 | Typed V2 (V3-A) | V2 unfinished | V3-A unfinished |
| --- | ---: | ---: | ---: | ---: | ---: |
| Brief alone | 9 | 8/18 | 12/18 | 7 | 0 |
| Brief and notice | 11 | 16/22 | 20/22 | 3 | 0 |

The interface gained four full passes in each group. Under a shared typed interface the later Bare versus V2 prompt comparison changed from 11 to 12 passes without notices and from 18 to 20 with notices. Those same V3-A attempts appear in both comparisons and count once in the unique-run total.

**Counterexample.** In t07 repeat 1 both arms issued the right verdict, yet the typed arm lost full credit for missing required evidence. In t15 the direction of the effect reversed across repeats. Error categories describe the frozen scorer. Human review is still needed to adjudicate borderline wording.

## Analysis rules

- [Group map](groups.csv) records 44 tasks. The original 24 use their existing tier and difficulty fields. For all 44, notice means a separate notice file exists. The 20 new tasks have no preassigned difficulty rating. Their numeric tier placeholder in raw trial rows is ignored.
- Scope, obligation replacement, conflicting instructions and separately delivered files are overlapping annotations from task wording. The map was saved before computing these subgroups, after the aggregate study had already been examined. Treat every subgroup result as exploratory. No new calls were made.
- [Strata](tables/strata.csv) reports unique tasks, all attempts, full passes, missing answers, mean tokens and seconds, false blocks per truly compliant attempt, and false clearances per mandatory failure. A zero denominator means unavailable. The first arm within each comparison is the reference. Never sum counts across axes.
- [Matched attempts](tables/matched.csv) and [failure types](tables/failure-types.csv) keep the original prompt study, fresh interface contrast and later prompt comparison separate. Each task has two attempts per arm. Report small strata as counts, without treating repeats as independent tasks.
- A future test could hold the files and rubric fixed, varying only the presence of a conditional update in matched task families. The current groups differ in multiple ways. No further paid experiment has started.
