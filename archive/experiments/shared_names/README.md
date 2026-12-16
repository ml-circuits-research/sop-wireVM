# Shared interpretations before and after assigning arguments

We learned alternative names across roles from initial training calls and applied them before or after choosing an argument.<br>
Early interpretation completed 605 test paths against 545 originally, but increased wrong proposals across all prefixes from 2,523 to 2,540. Late interpretation completed 545.<br>
Keep the original offline policy. The early intervention failed the error and isolated-message controls.

[Protocol](protocol.md) · [Training-only revision](substitution.md) · [Counts](training.json) · [Alternate readings](views.json) · [Sealed decisions](frozen.json) · [Results](results.json) · [Replay](replay.json) · [Data and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/41ecf311/dataset/toolVSS/DISCOURSE.md#shared-names-across-roles)

The initial 48 associations from 16,142 training dialogues included spurious links such as Cher to San Francisco. Before testing, we required evidence of an expression occurring in the same linguistic environments as its proposed interpretation for at least two role names. We obtained 30 links in 5,927 bytes. Ambiguous interpretations remain possible. Support for a shared spelling alone cannot establish that the referent is the same.

For **late** interpretation we changed only an already selected literal supported by the original utterance. For **early** interpretation we read alternate user surfaces with rVSS, including 2,336 distinct substitutions on test. Only argument construction received the alternate interpretation. The same selector saw the resulting change in completeness. The actual observations, nominated methods, weights and recorded speech remained fixed. No live calls were made.

| Outcome | Development original | Late | Early | Test original | Late | Early |
|---|---:|---:|---:|---:|---:|---:|
| Exact local calls | 1,751 | 1,751 | 1,782 | 2,176 | 2,176 | 2,213 |
| Wrong local proposals | 397 | 397 | 365 | 720 | 720 | 686 |
| Conditional local sequences | 773 | 773 | 782 | 899 | 899 | 916 |
| Complete paths | 326 | 326 | 410 | 545 | 545 | 605 |
| Complete with several calls | 261 | 261 | 319 | 281 | 281 | 306 |
| Complete opening on an unseen service | 131 | 131 | 131 | 304 | 304 | 361 |
| Paths ending at an incorrect proposal | 865 | 865 | 874 | 1,177 | 1,177 | 1,258 |
| Wrong proposals across all prefixes | 1,363 | 1,365 | 1,328 | 2,523 | 2,523 | 2,540 |
| Wrong transactional proposals across all prefixes | 198 | 198 | 205 | 801 | 801 | 802 |

Early interpretation gained 62 test paths and lost two out of 4,201. The change was +1.43 percentage points with paired 95% bootstrap interval [+1.07, +1.81]. Both panels have been inspected repeatedly. Of the 60 net additional paths, 57 opened on a service ID unseen in training. Across prefixes 441 improved assignments matched a replacement, including 204 where neither the role nor the service supported that link in training. Another 100 such assignments were wrong. These counts describe co-occurrence. The changed interpretation can also change the selected method.

On 5,000 isolated SODA messages the early intervention proposed 200 operations against 199 originally. None were transactional. The independent replay reproduced the full-path results while admitting recorded rows only on matching calls. This still uses both speakers' recorded words. The observed gain does not establish autonomous dialogue quality.

## Reproduction

Use the [parent environment](../joint_transition/README.md#reproduction) with the sibling dataset. Verification uses the numerical ledgers. Rebuilding requires the original reader caches, selector inputs, logs and model weights.

```bash
source experiments/shared_names/env.sh
python "$FORMS/score_names.py" --verify
```

```bash
source experiments/shared_names/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$FORMS/train_names.py"
python "$FORMS/views.py"
python "$FORMS/freeze_names.py"
python "$FORMS/replay_names.py"
python "$FORMS/score_names.py" --publish
```
