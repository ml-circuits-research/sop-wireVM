# E54 · Event expectations for toolVSS

We counted sourced SODA expectations and evaluated the frozen predictions on 193,346 linked dialogues.<br>
Top-five literal consequences gained 3.79 percentage points. Top-one relations lost 1.59 points.<br>
The owner's revised criterion permits stage 4. E66 remains the local candidate.

## Decision record

[Original protocol and owner amendment](protocol.md) · [Resumption after stage 2](resumption.md) · [Reviewer status](../../E53.status.md)

The original key missed 80% on all test sentences (76.52%). After seeing it the owner authorized continuing. The separate [single measurement](key-diagnostic.json) routed 394,799 verb-free fragments to social handling and selected a main clause in multi-verb sentences, using the first eligible clause in wire order for ties. It found 2,554,882 keys in 3,064,273 sentences (83.38%), including 2,531,267 with a predicate. Fragments stay in the denominator.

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
