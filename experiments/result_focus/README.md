# Which result was the user referring to?

We learned to rank returned rows from later operation arguments, then tested the choices within full dialogue replay.<br>
The order-aware learner recognized 1,205 of 1,636 test references. Reversing the rows left only 213 correct. The rank-free learner stayed at 473.<br>
Keep the earlier policy. All variants completed the same 160 hidden test paths and every change increased errors.

[Protocol](protocol.md) · [Training](fit.json) · [Link counts on development](dev-links.json) · [Test counts](test-links.json) · [Dialogue intervals](intervals.json) · [Mention chronology](chronology.json) · [Integrated replay](results.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/d39459519eba257414706ead90ec0da67de2b36e/dataset/toolVSS/DISCOURSE.md#local-result-focus)

## The distinction between an available row and an identifiable row

The [previous upper bound](../combined_evidence/visibility.json) made every earlier result value available. Under perfect selection and assignment this expands the set of reachable test paths from 766 to 1,235. A real user might have seen only one of those results. The history without system speech retains every row but loses which one was presented.

For a pair of consecutive calls, inspect arguments of the second operation that occur in some but not all rows returned by the first. Omit values already in the first operation's arguments. If all the constraints intersect at one row, treat that row as a retrospective reference. This works without human labels. It can count an incidental match or miss an implied choice. Only these identifiable pairs are used for the ranking task. The full replay includes every dialogue, regardless of whether any link exists.

Among 19,337 multiple-row results followed by a call in training, 8,138 supplied such a link. Each supplied two training views, before and after the subsequent user utterances. The role and value comparisons use literal spans, speaker-specific observations, column comparisons, agreement and overlap. The rank-free model scores each row with the same function and masks the three rank features. The ordered model sees them. Both received the same initialization and optimization schedule, 4,289 parameters each. Training used spaCy-direct and held evaluation used rVSS. Neither sees system speech while fitting. Neither can emit text.

| Identified correctly | Development / 1,117 | Test / 1,636 | Test with a distinguishing user literal / 227 | Test without it / 1,409 |
|---|---:|---:|---:|---:|
| First row | 736 | 1,136 | 93 | 1,043 |
| Rank-free before reply | 237 | 351 | 46 | 305 |
| Rank-free with replies | 318 | 473 | 175 | 298 |
| Ordered with replies | 779 | 1,205 | 185 | 1,020 |
| Rank-free, list reversed | 318 | 473 | 175 | 298 |
| Ordered, list reversed | 122 | 213 | 157 | 56 |
| Diagnostic, rank-free with system speech instead of replies | 878 | 1,235 | 104 | 1,131 |

The distinction is a reader-supported exact match to a value in a column that differs across rows. It need not determine an individual row. A tie leads to abstention, including 253 test cases for the rank-free model. Reversal mapped every rank-free decision back to the original row, including ties. It changed 1,413 decisions for the ordered model.

The rank-free change after observing user replies is +7.46 percentage points overall, 95% interval [5.50, 9.47]. With a distinguishing literal it is +56.83 [49.56, 63.92]. Without one it is −0.50 [−2.11, 1.07]. The ordered model improves by 4.22 points over taking the first row [2.43, 6.00], but its score depends heavily on list ordering. We resampled the 1,521 test dialogues with links 10,000 times. This is recognition among returned rows on previously inspected data.

## When does the missing reference appear?

A [separate check after scoring](chronology.md) inspects individual messages. It asks which message first restricts the set of rows to one using its matching literals alone, then checks if the row matches the next call. An ambiguous mention is insufficient.

| First utterance selecting one row | Test cases | Row agrees with later call |
|---|---:|---:|
| Initial system presentation | 1,318 | 1,039 |
| Later system message | 82 | 49 |
| User | 117 | 103 |
| None | 119 | — |

Across all preceding messages, the user ever identified the right row alone in 176 cases. The system did so in 1,355, including 1,258 with no such user utterance. A later user message may still supply indirect evidence. The initial presentation can also suggest a different row. Never equate presenting an option with the user accepting it.

## Full dialogue replay

The [tool](../../wirevm/tools/result_focus.py) only considers the most recent result with the actual preceding call. If that call returns no alternatives, it never borrows a result from another local episode. In the visible comparison it first respects recorded constraints in that presentation. It can provisionally narrow the result to a proposed row for one decision. The next step uses the original unmodified records. Before any successful operation the menu and every decision are identical across policies. Questions, approvals and external calls are never sent. Real users could respond differently to a different presentation.

### Development on 2,482 dialogues

| Measure | Retained | First row | Without rank | With rank |
|---|---:|---:|---:|---:|
| Complete without system speech | 77 | 78 | 76 | 78 |
| Of these, multiple calls | 19 | 20 | 18 | 20 |
| Wrong proposals reached without speech | 716 | 719 | 722 | 719 |
| Matched calls without speech | 1,254 | 1,255 | 1,253 | 1,255 |
| Local calls exact | 1,751 | 1,759 | 1,752 | 1,759 |
| Local wrong proposals | 397 | 395 | 403 | 396 |
| Local sequences exact | 773 | 779 | 775 | 779 |
| Complete with system speech | 326 | 328 | 326 | 328 |
| First divergence is wrong proposal with speech | 865 | 862 | 865 | 862 |
| Wrong transactional proposals on recorded prefixes | 198 | 197 | 204 | 198 |

### Test on 4,201 dialogues

| Measure | Retained | First row | Without rank | With rank |
|---|---:|---:|---:|---:|
| Complete without system speech | 160 | 160 | 160 | 160 |
| Of these, multiple calls | 20 | 20 | 20 | 20 |
| Wrong proposals reached without speech | 839 | 859 | 856 | 858 |
| Matched calls without speech | 1,736 | 1,730 | 1,733 | 1,729 |
| Local calls exact | 2,176 | 2,178 | 2,179 | 2,189 |
| Local wrong proposals | 720 | 761 | 759 | 747 |
| Local sequences exact | 899 | 905 | 900 | 908 |
| Complete with system speech | 545 | 545 | 546 | 546 |
| First divergence is wrong proposal with speech | 1,177 | 1,192 | 1,191 | 1,190 |
| Wrong transactional proposals on recorded prefixes | 801 | 815 | 816 | 802 |

All four policies propose operations for the same 199 of 5,000 isolated SODA messages. There is no preceding result to focus on in that control.

Without system speech, the three variants each gained zero and lost zero complete test paths. The rank-free estimate of the difference is 0 percentage points, with paired bootstrap interval [0, 0] on this sample. It caused 18 additional dialogues to stop on an incorrect proposal and prevented one, a net increase of 0.40 points [0.21, 0.62]. With speech, two paths improved and one regressed, a net change of +0.024 points [−0.048, 0.119]. The recommendation criterion fails. Keep the earlier policy. The two compressed trial models were 18,279 and 18,272 bytes. They remain external research artifacts.

### Why the recognition score failed to carry through

A [post hoc audit](exposure.json) joins the frozen links with the point of first divergence in each hidden replay. In 2,766 of 4,201 dialogues, the policy cannot use a preceding result. It has already missed the first required operation (2,146), proposed a wrong one there (514) or acted earlier than the reference (106). These are mismatches to a recorded trajectory. A different valid action can also be a mismatch.

Of 1,636 test links, the rank-free policy obtains the earlier result 376 times and reaches the next decision 361 times. It identifies the reference correctly in 125 of those decisions. Only **6 of 125** also give the exact next operation with all arguments. These are conditional counts on prefixes reached by that policy. They show that a correct reference alone is insufficient. They cannot identify which other arguments, method or timing decisions would need to change. A useful next check should measure which action is even expressible at the first divergence and distinguish an unobserved response from a refusal.

### Is the operation available at the point of failure?

This [retrospective analysis](availability.md) uses the [same frozen decisions](availability.json) and [published records](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ab1b262be48f2807d4c6d8fd16d0c2e8c29423cf/dataset/toolVSS/DISCOURSE.md#choices-at-reached-decisions). Exclude the 106 premature test calls and 99 premature development calls before any result. At the first required call, check whether a better selector could act without a change in proposals. The two columns in each panel separate missing operations and incorrect proposals.

| Earliest level supplying the first required call | Dev omitted | Dev wrong | Test omitted | Test wrong |
|---|---:|---:|---:|---:|
| Already offered | 238 | 119 | 489 | 46 |
| Available under early interpretation only | 204 | 28 | 206 | 31 |
| Recombine values under their own roles | 96 | 177 | 359 | 130 |
| Add observed literals or conversions | 53 | 40 | 116 | 55 |
| Add values from other projected roles | 0 | 1 | 0 | 4 |
| Add public options and defaults | 64 | 18 | 375 | 116 |
| Add system speech | 49 | 1 | 91 | 0 |
| Still missing values | 173 | 20 | 234 | 90 |
| Missing method | 69 | 24 | 276 | 42 |
| Total | 946 | 428 | 2,146 | 514 |

On test the retained menu already offers 535 of these 2,660 operations. On development it offers 357 of 1,374. Selecting better could help a minority of these cases. The other cases require changing what the system can observe, represent or offer.

For transitions after an earlier result, hold each reached prefix fixed. Compare the full result, restricting to the estimated row when there is one, and restricting to the retrospective target. Only the second condition was used by the rank-free policy. The last condition supplies the answer to the row selection problem. It is strictly diagnostic.

| Reached links | Dev / 250 | Test / 361 |
|---|---:|---:|
| Exact next operation offered using the full result | 11 | 14 |
| Offered with the estimated row | 28 | 38 |
| Offered with the retrospective row | 86 | 98 |
| Chosen with the estimated row | 5 | 10 |
| Chosen with the retrospective row | 5 | 10 |

Even with the retrospective row, the selector makes exactly the same set of correct calls. Within the 125 correct test identifications, narrowing to the right row increases the number of exact proposals from 8 to 32. The selector chooses 6 of those and omits all 26 others. The [training comparison](../observed_history/protocol.md) tests whether the retained selector depends on seeing the system language available during fitting. It cannot repair the majority of calls missing from the menu.

## Reproduction

Use the [previous setup](../combined_evidence/README.md#reproduction). The verification commands read the published ledgers. Rebuilding the exploratory model requires the prior policy and external reader caches.

```bash
source experiments/result_focus/env.sh
for split in train dev test
do
    python "$RF/identify.py" "$split" --verify || exit 1
done
python "$RF/intervals.py" --verify
python "$RF/chronology.py" --verify
python "$RF/score_focus.py" --verify
python "$RF/exposure.py" --verify
python "$RF/availability.py" --verify
```

```bash
source experiments/result_focus/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" env -u CUDA_VISIBLE_DEVICES python "$RF/learn.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$RF/identify.py" train
python "$RF/identify.py" dev
python "$RF/identify.py" test
python "$RF/intervals.py"
python "$RF/chronology.py"
python "$RF/replay_focus.py"
python "$RF/score_focus.py"
python "$RF/exposure.py"
python "$RF/availability.py"
```
