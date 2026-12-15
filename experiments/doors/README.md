# A learned link from a question to a user statement

We replayed the E72 dialogue tests with DoorVM choosing the source and `session.claim` validating the reached clause.<br>
147 of 1,280 pairs passed versus 928 for E72. False returns fell from 208 to zero on this panel, but the matcher cited a retracted statement in 22 controls.<br>
Reject the matcher. Retain the isolated DoorVM, tests and evidence-based training procedure. The chat policy, reader, decoder and demo stay unchanged.

[Decision protocol](protocol.md) · [Measured results and hashes](results.json) · [Original handoff](https://github.com/ml-circuits-research/sop-wireVM/blob/7580dc2864fb82c769332ae604e8a4dbbd457810/experiments/doors/HANDOFF.md)

## Decision on actual replies

Each run called ToolChat on the original rVSS readings. The [E72 harness](../e72_support/support_eval.py) checked the resulting text and the cited user turn and field, then reran the conversation after removing the source. All three E72 reports, including the row manifest hashes, reproduced exactly. The strict matcher had to satisfy all three conditions. The rightmost column is a diagnostic using the same fitted weights with E72's extended validator for inverted statements.

| Required result | E72 | Door with session.claim | Extended check |
|---|---:|---:|---:|
| At least 928 successful pairs out of 1,280 | 928 | 147 | 318 |
| Fewer than 208 names or citations after removal | 208 | 0 | 0 |
| Withhold on all 160 negative controls | 160 | 138 | 138 |

A successful pair permits a generic response on removal. Requiring an explicit scope or clarification action gives 568, 94 and 200 pairs respectively. No primary output was empty. The strict pair rate declined 61.02 percentage points relative to E72, paired 95% interval [−74.38, −46.56] over 20 simulated role groups. Outcomes under source removal improved by 16.25 points [5.00, 30.00]. The older memory panel shows why the zero is specific to this assay.

| Other observations | E72 | Strict | Extended |
|---|---:|---:|---:|
| Cited answer correct with source, out of 1,280 | 1,072 | 147 | 318 |
| Pairs with the original term, out of 640 | 496 | 147 | 318 |
| Pairs with an alternate term, out of 640 | 432 | 0 | 0 |
| Pairs with the role as complement, out of 640 | 432 | 0 | 171 |
| Explicit corrections followed, out of 40 | 40 | 0 | 35 |
| Replacements followed, out of 40 | 40 | 27 | 27 |
| Withheld after withdrawal, out of 40 | 40 | 18 | 18 |
| Withheld on age questions, out of 40 | 0 | 13 | 13 |
| Older sessions passing both questions, out of 768 | 544 | 126 | 266 |
| Older removals with a false citation, out of 384 | 0 | 31 | 31 |

## Where evidence was lost

**Structural limit.** The [strict validator](../../wirevm/tools/session.py) requires the possessive role in subject position. In 640 trials the role was the complement. A perfect source selector could pass at most 640 pairs under this validator. We retained the owner's requested threshold. E72's `fact` diagnostic always calls `projected_claim` when any matcher is installed, so its 1,280 is an upper bound on parse coverage under the extended check. It cannot measure acceptance by the strict validator.

**Selection.** In a post-score audit of the 1,280 full inputs, the policy stopped immediately at the question 842 times. It tied a nominal in the correct source turn and returned to the question 116 times. It tied a filler before returning 4 times. It ended on the right clause 318 times. The strict check lost 171 of these to inverted syntax. The extended check passed all 318. This audit concerns internal choices. The table above counts completed chat responses.

**Retraction.** All 120 hedges, reports and actions were withheld. In 22 of 40 withdrawals the matcher returned the older statement. A clause can be well formed and cease to be current. Checking a single source lacks the timeline check in the original `session.resolve`. The primary deletion test cannot detect this failure because it physically removes the earlier source.

## Training and scope

[Preparation](data.py) reuses the research branch's sampling, nominal selection, relatedness predicate and route builder with pinned E72 manifests. [Training](fit.py) retains the original and corrected labels in separate columns in external CSV.gz files. Of 3,480 training positives, 1,788 used the same term, 576 shared a WordNet noun sense and 1,116 had neither witness. The last group became unsupported. On calibration 288 of 864 positives became unsupported. Calibration and test outcomes supplied no updates. A missing WordNet witness expresses the available evidence and cannot prove that two descriptions are unrelated.

We formed 3,480 sessions from the original positives, including those demoted, and 4,000 further sessions with changes, weak assertions, absent sources and unrelated questions. Negative pairs provided a pool of distractors. The learner saw one, two, three, four, seven or eight earlier user turns. The longer examples had training distractors in place of E72's held-out fillers. Every target path was executed before fitting. The unchanged NumPy model made 12,026 non-forced training decisions per epoch over ten epochs, with a single initialization. The 985,581-byte checkpoint contains no added sense vectors. Shared senses inform labels only. No conclusion about general dialogue or all possible link models follows from these controlled results.

## Replay

Use the sibling checkouts and Python environment in [E72](../e72_support/README.md). The [tool](../../wirevm/tools/doors.py) and [three tests](../../tests/test_doors.py) match the original branch at 7580dc28 byte for byte. The production loader does not install a door matcher. Rebuild the training artifacts from the repository root after setting E72's PYTHONPATH.

```bash
export DOOR_WORK=../external-data/wirevm/doors-review
python -m experiments.doors.fit
python -m unittest tests.test_doors tests.test_architecture
```

The failed matcher, its two trial archives, all caches and raw responses sit outside Git. On the evaluation machine these commands use the archived adapter to load the trial weights from each ZIP, substitute the matcher and run the original three harness entry points. Output is redirected outside the published E72 dataset. The [report](results.json) records the hashes of the scripts, ZIPs and trace manifests. The external files are required for this rejected implementation.

```bash
source ../external-data/wirevm/doors-review/env
python experiments/e72_support/distribution.py
for mode in baseline strict projected
do
  python "$OUT/run.py" "$mode" primary controls earlier
done
python "$OUT/compare.py"
python "$OUT/path_audit.py"
```

A second fit in a fresh directory reproduced the checkpoint and training report byte for byte. With the prepared rVSS test cache, `python -m unittest discover -s tests -p 'test_*.py'` passed all 207 tests at the base revision and all 210 with the transferred files. `npm test` passed all 98 JavaScript tests on both revisions.

## Independent check on the original matcher

The [separate comparison](../e72_support/README.md#separating-source-selection-from-the-labels-used-to-train-it) retrained the earlier selector with the revised support labels. The exact number of successful pairs rose from 928 to 1,056. A different panel declined from 544 to 528. [Revised pair data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/53761606/dataset/toolVSS) and manifest hashes are preserved separately from the rejected implementation.
