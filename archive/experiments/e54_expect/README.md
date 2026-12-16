# E54 · Event expectations for toolVSS

We tested whether SODA events predict the relation expressed in the next reply.<br>
The table lost 1.03 points against the constant prediction on 4,451 attributable replies.<br>
Stop E54 at stage 5. E66 remains the local candidate.

## Decision record

[Original protocol and owner amendment](protocol.md) · [Resumption after stage 2](resumption.md) · [Archived review](https://github.com/ml-circuits-research/sop-wireVM/blob/4ce0bb30bac38c7bc9c0b9b90aae28a8cbb65c4e/E53.status.md)

The original key achieved 76.52%, below the 80% target on all test sentences. After seeing it the owner authorized continuing. The separate [single measurement](key-diagnostic.json) routed 394,799 verb-free fragments to social handling and selected a main clause in multi-verb sentences, using the first eligible clause in wire order for ties. It found 2,554,882 keys in 3,064,273 sentences (83.38%), including 2,531,267 with a predicate. Fragments stay in the denominator.

## Stage 3

Two [builds](table.json) were byte-identical. The table contains 213,081 retained rows from 959,948 linked construction conversations. The auxiliary turn table uses independent, unambiguous whole-sentence evidence. It labels only 23,790 of 6,372,711 construction pairs. A comparable label on the conversation's originating triple does not establish what the next speaker said.

| Endpoint | Table | Global frequency | Difference in points | Paired 95% interval |
|---|---:|---:|---:|---:|
| Relation first | 46,291 (23.94%) | 49,360 (25.53%) | −1.59 | [−1.76, −1.41] |
| Normalized consequence in first five | 20,018 (10.35%) | 12,686 (6.56%) | +3.79 | [+3.65, +3.94] |

The [original score](stage3.json) missed the original ten-point threshold on both endpoints. The owner amendment arrived after scoring. The [retrospective analysis](stage3-bootstrap.json) reuses exactly the same [prediction trace](https://github.com/ml-circuits-research/sop-llm-dataset/tree/94cb3cc3660b7b8fb50fb448da1197a347ab372a/dataset/toolVSS/expect-predictions-v1) and verifies all five totals and the original digest. The consequence endpoint passes the amended rule. Only 1,308 test conversations had an unseen normalized head. The interval resamples conversations, so repeated heads can occur on both sides of the split. These scores measure literal retrieval on triples. They cannot establish dialogue quality. [20 frequent misses](stage3-misses.csv) include “is happy” against “happy”.

Run from the code repository with the sibling dataset checkout. The last command verifies the amended decision without rebuilding the tables or scoring the test again.

```bash
export PYTHONPATH=.:experiments/e54_expect
D=experiments/e54_expect
python "$D/verify.py"
python "$D/build_table.py" a
python "$D/build_table.py" b
python "$D/rebuild.py"
# Historical single runs only. The result files guard against remeasurement.
# python "$D/key_diagnostic.py"
# python "$D/stage_three.py"
# python "$D/bootstrap.py" --export
python "$D/bootstrap.py"
```

## Stage 4 passed · mechanical readback

[Construction evidence](construction.json) · [Forms and first source](forms.csv) · [Panel](stage4-panel.csv) · [Replay](stage4.csv) · [Result](stage4.json)

The fixed route uses [typed calls](../../schemas/tools/expect.sop). The expectation carries a ranked row reference with a support count and a tier. Reply and triple rows stay separate. The first supported reply relation takes precedence. A triple can provide a reaction cue. Explicit tone takes priority. No hypothesis becomes a session record. The reaction repertoire reuses E60 phrases observed in construction. Question candidates require an interrogative circuit, no unbound content and a following attributable reply in at least two conversations. Only the emotional reaction slot is realized by a question. Its three forms were selected by the feeling and addressee fields. The policy is fixed.

All 49 distinct decoded forms passed independent syntax validation and fresh rVSS readback. The 120 construction dialogues yielded 475 valid attempts and 602 valid sentences, with zero empty responses. There were 145 questions, 127 from the expectation follow-up call. Only 55 turns used inferred polarity. Of 27 distinct replies, “I see.” and “Oh, I see.” account for 196 turns. This demonstrates how a valid reply can be generic.

## Stage 5 failed · stop before stage 6

[Score and counts](stage5.json) · [20 misses with the matched sentence](stage5-examples.md) · [Full examples](stage5-misses.csv) · [Predictions](https://github.com/ml-circuits-research/sop-llm-dataset/tree/7a20cf38801629df32fee8856b747f107e40b794/dataset/toolVSS/expect-turn-predictions-v1)

The lower endpoint of the paired 95% interval had to exceed zero. On 4,451 labelled test pairs, the predictor achieved **3,849 (86.47%)** versus **3,895 (87.51%)** always selecting xReact, the training mode (21,065/23,790). The difference was **−1.03 points [−1.85, −0.20]** across 20,000 conversation resamples. There were 154 exclusive wins and 200 exclusive losses. Of the latter 146 came from a missing forecast. All 179 missing predictions counted as errors. A missing forecast is different from an empty delivered response.

| Coverage across 1,264,254 adjacent different-speaker pairs | Count |
|---|---:|
| Event key present | 1,206,889 |
| Any forecast | 1,172,104 |
| Exact or class tier for predicted relation | 709,520 (56.12%) |
| Exact or class tier for triple outcomes | 410,428 (32.46%) |
| Uniquely attributed replies | 4,451 (0.35%) |
| No match / ambiguous / unread / conflicting | 1,242,755 / 16,991 / 56 / 1 |

Only 4,255 of 194,156 conversations contributed a labelled reply. All conversations were resampled together with all their pairs. The literal label can be misleading even when unique. For instance “Correct.” was classified as an attribute. This is a failed prediction test on a highly selected proxy. It cannot tell us which bot a human would prefer. No further E54 variants or stage 6 comparisons ran.

```bash
# Same setup as above, with SOPLANG_NLU_ROOT pointing to the sibling checkout.
python "$D/construction.py"
# Historical single runs with result guards
# python "$D/stage_four.py"
# python "$D/stage_five.py"
python "$D/stage_five.py" --verify
python "$D/report_misses.py"
python -m unittest discover -s tests -p 'test_*.py'
```
