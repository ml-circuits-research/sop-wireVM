# Learning from incomplete machine history

We hid prior machine values for six of twelve training passes while retaining speech and method identities.<br>
On test without those values, exact dependent pairs rose from 34 to 46 of 400. Across all decisions, 33 additional exact proposals came with 30 additional errors.<br>
Keep the earlier model. With full observations the new model produced 14 more incorrect transactional proposals on test.

[Protocol](protocol.md) · [Incomplete training view](training.json) · [Control replay](control.json) · [Mixed fit](fit.json) · [Frozen outputs](frozen.json) · [Scores and intervals](results.json) · [Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/48164b11/dataset/toolVSS/DISCOURSE.md#training-with-incomplete-machine-observations)

## Why hide prior machine observations?

In the [paired history study](../paired_histories/README.md), a projection given spoken history and earlier method names could access both names in 246 of 400 test pairs. It selected both names in just 54. Giving it the observed arguments and results raised correct selection to 249. We tested whether learning with these values present throughout training encouraged excessive reliance on them.

Each model received the same 50,623 training operations per pass. The control used all observations. The mixed model alternated passes starting with speech and method names alone and ending with full evidence. The next logged call gave the targets automatically. Each speech view dropped all earlier arguments and result rows, then recomputed the sources, inherited values and eligible targets. It used the same cross-fitted address scores because the text was unchanged. Full evidence made all supplied fields available on 31,069 training operations versus 27,335 with speech. An unavailable value trained the same empty choice as an unrequested field.

The 20,289-parameter assignment network, seed, sample order, padding dimensions, optimization and number of updates stayed fixed. Replaying the full training schedule reproduced the original compressed weights byte for byte. At inference both networks see identical candidates for the same observation policy. The original movement network sees the messages and previous method identity, and stayed fixed across all conditions. Earlier calls and replies are supplied from the archive. The model cannot choose its own previous states here.

## Changing a name earlier in the dialogue

Both calls must agree with the respective references. The primary comparison is the first row below. Brackets show 95% paired intervals in percentage points over 10,000 resamples of independent dialogue units conditional on one training seed. All panels had already been studied.

| Both actions correct | Control | Mixed | Change |
|---|---:|---:|---:|
| Test speech, 400 pairs | 34 | 46 | +3.00 [1.50, 4.75] |
| Development speech, 270 pairs | 42 | 52 | +3.70 [1.48, 6.30] |
| Test full, 400 pairs | 136 | 137 | +0.25 [−1.50, 2.00] |
| Development full, 270 pairs | 134 | 136 | +0.74 [−1.11, 2.96] |

With speech, selection of the changed name in both histories rose from 54 to 68 on test, and 63 to 80 on development. On 241 natural test pairs, the complete match rose from 76 to 80. On 1,782 unrelated changes it rose from 603 to 621. On 3,601 no-call controls, both models stayed on both sides of 3,541 pairs. The test concerns symbolic identity changes and is silent about actual changes of intent.

## All eligible decisions

| Population | Exact local proposals | All wrong proposals | Of which transactional | Entire sequences exact |
|---|---:|---:|---:|---:|
| Development speech | 1,129 → 1,160 | 817 → 814 | 504 → 496 | 470 → 482 |
| Development full | 1,723 → 1,735 | 690 → 690 | 202 → 205 | 680 → 686 |
| Test speech | 1,185 → 1,218 | 1,089 → 1,119 | 677 → 704 | 432 → 448 |
| Test full | 1,773 → 1,770 | 1,229 → 1,243 | 612 → 626 | 640 → 634 |

Development and test have 2,770 and 3,678 local calls within 18,837 and 33,219 decisions. The sequence counts cover the 1,883 and 2,594 dialogues with at least one local call. All decisions are conditional on the logged prefixes. No services were called.

On test with speech, 40 previously missed calls became exact and seven exact calls were lost. All 33 net additional exact proposals came on unfamiliar services, which also saw 28 more errors. Counting correct and wrong proposals with equal weight, the test gain was 0.009 points per 100 decisions [−0.066, 0.084]. With full evidence, this difference was −0.051 [−0.144, 0.039]. The transactional error increase on test with full evidence was 0.042 points [0.012, 0.075]. The gain on the targeted challenge does not establish greater overall utility.

## Commands

Use the source snapshots of [revisable state](../revisable_state/README.md) and [paired histories](../paired_histories/README.md). The last command verifies both tables directly against the compressed ledgers.

```bash
source experiments/incomplete_memory/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$B/direct-cache" python "$MASKED/prepare_hidden.py"
CUDA_VISIBLE_DEVICES=0 python "$MASKED/fit_hidden.py" --reproduce
CUDA_VISIBLE_DEVICES=0 python "$MASKED/fit_hidden.py"
python "$MASKED/compare.py"
python "$MASKED/outcome.py"
python "$MASKED/outcome.py" --verify
```
