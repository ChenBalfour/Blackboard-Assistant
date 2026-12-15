# Proposed matched comparisons · no model run

Use `python -B experiments/next/preflight.py` for the offline checks. The development examples share a template and are ineligible for a new holdout. All annotations here are proposals. No independent review is implied.

## Matched scope test (#20)

Prepare 10 **new, independently reviewed** families. Produce two versions of each that differ only in the supplied recipient group. Keep the instructions, working copy and ZIP byte-identical within a pair. Split by family before looking at outputs. Hold out all 10 families, keeping the included engineering examples separate. Freeze the key, source hashes, group membership, interface and scorer before running anything.

Each pair supplies the same brief and notice. The primary endpoint is full success on all attempts, including no-answer failures. Check group-specific status, exact path, evidence and remediation. Report false clearances per expected failure, false blockers per compliant package, unsupported decisions per unresolved case, missing answers, first valid call, total tokens and wall time. For a task, average its two repeats, average the two contexts within each family, then resample families together. Report the paired success difference and all family counts. Failure cases remain in the record.

| Arm | Prompt | Rule interface | Prior material |
| --- | --- | --- | --- |
| A | Bare | Typed | Both original texts |
| B | V2 | Typed | Both original texts |
| C | V2 | Opaque | Both original texts |
| D | V2 | Typed | Both texts plus a derived prior-rule index |

B minus A isolates prompt instructions. B minus C varies the tool description. D minus B tests the added representation of prior information. Keep tools, source access, file permissions and context limits constant. Charge D for the extra index tokens and record its construction cost separately. Shuffle arm order within family and repeat. Use the same endpoint throughout and record the returned model. Proposed settings follow the original transfer comparison, with temperature zero, two repeats, at most 20 steps and 4,096 response tokens per call.

Planned size is 10 × 2 × 4 × 2 = 160 attempts. Applying the observed mean usage of the two transfer arms gives a planning range of 1,676,960 to 5,291,840 tokens before index construction or judging. Usage may exceed this range. A separate approved budget, an enforceable stop check, new keys and endpoint verification are prerequisites for online execution. Stop before the next request if the remaining allowance cannot cover its maximum charge. Stop on a backend change, data leakage or a broken workspace. Retain interrupted attempts and report coverage. No budget has been allocated here.

## Meaning beyond headings (#21)

The four included fragments all contain the requested heading. For the requirement “identify a limitation and say what it prevents us from concluding,” two independent readers should record source line, supporting phrase, supported / unsupported / unclear, and rationale without seeing the proposed labels. Compare their labels before adjudicating. The advisory finding cannot change file clearance. Report disagreements, false support, missed support, abstentions, review time and extra tokens. No semantic grader or human measurement has run.

## Actual installation (#22)

Install only the standalone skill into a clean host. Record host version, returned model ID, skill path, discovery signal, first triggered turn, actual loaded files and tool permissions. Repeat once without reinstalling and run the same task without a skill in a fresh workspace. Change only the host in the second comparison, retaining the model and budget if possible. If the host changes tool access or forces another model, label the result a case study. Report discovery failure, invocation failure, completion, decision, latency and metered cost separately. Local script tests and agent QA do not count as installs.
