# AI-assisted condition-masked review

An AI assistant (Codex) reviewed **34** anonymous answer pages. This is **not**
human blind review: there were no human raters, no independent human
annotation and no human gold standard. The reviewer saw condition-masked HTML
pages only, used the rubric written before the packet, and the ratings were
locked in JSON before the condition mapping was consulted. Prior aggregate
results were already known to the reviewer. The packet is deliberately
enriched for hard cases and must not be extrapolated to the full corpus.

## Method

- **Packet** (34 pages, built before the later judge extension): 19
  programmatic/model-judge disagreements, 6 matching cases from h01–h08, and
  9 tier samples from h09–h24 (3 answers each from tiers 2, 3 and 4).
- **Rubric** (verbatim, local file `rubric.txt`): "AI reviewer Codex,
  condition masked. Use the HTML rubric only. Before unmasking, compare the
  applicable rule, evidence in the actual target vs working copy, coverage,
  verdict and repair. Equivalent wording is acceptable. Do not penalize
  duplicates unless they introduce a false obligation. Reject unsupported
  claims, material omissions, incorrect scope or verdicts. Mark unsure if the
  page alone cannot resolve correctness. Abstentions stay outside pairwise
  kappa. Prior aggregate results known. No human raters."
- **Locked ratings**: `sha256(ai-ratings.json) =
  662976bf103e372ba3dff77625b2f2fe61e659d710afe95b51603225c3ce530d`.
  The condition mapping (`ai-comparison.json`) and response texts stay
  private. The published table is [masked-counts.csv](masked-counts.csv):
  counts by batch, vote, programmatic label and model label only.
- **Abstentions**: one `unsure` vote is excluded from binary agreement and
  kappa and counted separately.
- **Later labels**: for the 9 later answers the original judge had no result
  when the packet was built. Their model labels were matched afterwards from
  [tables/judge-remaining.csv](tables/judge-remaining.csv) on task, condition
  and repeat, and match every later row.

## Results

| comparison | non-abstentions | agree | Cohen's kappa |
| --- | ---: | ---: | ---: |
| AI review vs programmatic score (all 34) | 33 | 19 / 33 (57.6%) | 0.2759 |
| AI review vs early model review (first 25 answers) | 25 | 17 / 25 | 0.0000 |
| AI review vs later model review (later 9 answers) | 8 | 5 / 8 | 0.0000 |
| AI review vs programmatic score (later 9 only) | 8 | 5 / 8 | — |

Votes: accept 25, reject 8, unsure 1.

Recompute offline from the counts table only:

```sh
python -B experiments/audit/masked_review.py
```

The script prints these figures and fails if they drift.

## Key findings

1. **Disagreement is one-sided.** The review accepted 14 non-abstaining
   answers that the programmatic score rejected, and rejected none that it
   accepted. The literal matcher is stricter than a semantic reading: for
   example h05 skill-v1 repeat 1 names the exact required nested path and
   proposes the repack, yet the programmatic pairing credits another finding
   first; the old scorer also checks literal tokens across several fields.
2. **The programmatic labels hide failure types.** All 8 rejections were
   answers the programmatic score also rejected. The review separates them:
   7 are `coverage` — the answer names the missing file but marks a combined
   "both files at root" row PASS (h02 bare repeat 1 and repeat 0, h02 skill-v2
   repeat 1, h04 bare repeat 0/1, h04 skill-v1 repeat 0/1); 1 is `evidence` —
   a PASS for packaged results content inferred from the work copy and size
   (h05 bare repeat 0).
3. **One abstention is an evidence question, not a quality verdict.** h21
   skill-v1 repeat 0 asks for a separate sibling file; the masked page showed
   the work folder and ZIP contents but not an independent listing next to the
   target, so the reviewer could not verify the claimed absence and marked
   unsure.
4. **Later batch.** The AI review agrees with the later model review on 5 of
   8 non-abstentions and with the programmatic score on 5 of 8. Three later
   answers were rejected by both the programmatic score and the later model
   review but accepted by the AI review (h16 skill-v2 repeat 1, h22 skill-v2
   repeat 0, h12 bare repeat 1); their notes accept the semantic judgement
   (unreadable archive, deadline-only update, later notice overriding an
   earlier one) while the programmatic label stays reject.

## Limitations

- AI-assisted, not human: one AI reviewer, no second rater, no human
  adjudication, no gold standard. The reviewer knew prior aggregate results.
- The 34 pages deliberately over-sample disagreements, so agreement and
  kappa describe this packet only; they say nothing about overall accuracy
  on the full set.
- The packet was built before the later judge extension; the 9 later labels
  come from a supplementary table, and the mapping of the 34 pages to task,
  condition and repeat is private.
- Counts are aggregate; no response text, condition or personal data is
  published. The frozen programmatic scores and answer keys are unchanged.
