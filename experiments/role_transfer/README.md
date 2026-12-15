# Can a new operation use a value that is already in the dialogue?

An unseen argument can inherit a unit from the names and data formats of other training fields.<br>
On test, this repaired 138 assignments. Only 53 yielded a fully correct operation, and wrong proposals increased by 48 overall.<br>
Keep the evidence check in the comparison. The next barrier is binding open text from the dialogue to a new field.

[Protocol](protocol.md) · [Frozen predictions](frozen.json) · [Results](results.json) · [Attribution after scoring](remaining.json) · [Ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/385c4692/dataset/toolVSS/DISCOURSE.md#transferring-measurements-across-contract-fields)

## Fixed movement and evidence

The first spaCy-trained selector and binder receive rVSS circuits. The previous method and observed results are provided. The original model, trained before the spaCy clock repair, is held fixed throughout. The experiment compares available assignments to the same proposed operation. It adds no source of facts. A copied measurement must have the same speaker, step, text span and reading that originally supplied it.

The data contained 95 training argument names. Three recurring words consistently predicted supported formats. The model associated “time” with clock minutes, “date” and “check” with days. The last association comes from check-in and check-out names and could give misleading evidence on other services. A duration such as a waiting time also need not represent a time of day. These are provisional candidate generators, with no authority to execute anything.

## Paired decisions

| Population and check | Exact local calls | Incorrect proposals on all steps | Incorrect transactional proposals | Exact sequences |
|---|---:|---:|---:|---:|
| Development | 1,436 → 1,438 | 926 → 960 | 342 → 376 | 533 → 533 |
| Development with the check | 1,346 → 1,347 | 184 → 182 | 107 → 105 | 497 → 497 |
| Test | 1,556 → 1,609 | 1,314 → 1,362 | 643 → 692 | 553 → 568 |
| Test with the check | 1,369 → 1,411 | 269 → 261 | 188 → 180 | 465 → 477 |

All rows compare the original and expanded candidate sets within the same policy. Development contains 2,770 local calls at 18,837 eligible decisions. Test has 3,678 at 33,219. Sequences compare every decision conditional on recorded prefixes, on 1,883 and 2,594 dialogues with at least one local call. All populations have been studied before. No external actions or chat responses were generated.

Without the check, the test gain is +1.44 points [1.07, 1.84] on local calls, at a cost of 74 new wrong proposals and 26 removed. With the fixed check the gain is +1.14 [0.80, 1.51], with 44 new exact proposals and two lost. Ten new wrong proposals and 18 removed give an uncertain change of −0.024 points [−0.054, +0.006] over all decisions. Unsolicited proposals on stays rose from 17 to 18 with the check. Development is inconclusive with the check, +0.04 [−0.07, +0.18]. All intervals use 10,000 whole-dialogue resamples.

## What changed

The primary ledger counts every selected witness from the new roles. In 615 of 809 test assignments, the value was already selected from another source. Counting these as new answers would overstate progress. The post-score comparison of actual **changes of value**, including incomplete proposals, found 138 newly correct assignments, three wrong values and 53 unsolicited assignments. Of the correct ones 133 were times and five were dates.

Of those 138 steps, 85 still failed. On 74 the name was missing or wrong, and on the others a different field still disagreed with the record. Development likewise had 37 corrected time assignments, of which 35 still failed on the name. This supports a general test of extracting previously unseen text values directly from observed utterances. It would be misleading to report this as understanding new conversations.

## Reproduction

After the [evidence check](../obligations/README.md), run from the repository root

```bash
source experiments/obligations/env.sh
export H=experiments/role_transfer T="$B/transfer-roles"
mkdir -p "$T"
CUDA_VISIBLE_DEVICES=0 python "$H/freeze_transfer.py"
python "$H/report_transfer.py"
python "$H/report_transfer.py" --verify
python "$H/remaining.py"
```

The verification line can run independently after loading the environment. The last command needs both frozen prediction caches. The [word-to-unit projection](../../wirevm/tools/role_transfer.py) is deterministic from the parent's existing alias table. No additional checkpoint or browser build is required.
