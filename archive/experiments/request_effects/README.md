We changed the automatic targets for learning which information a user requested after a service result.<br>
With value equivalence and direction of the exchange, complete test responses rose from 1,135.0 to 1,222.8 of 1,663 and unsolicited deliveries fell from 281.4 to 89.0 of 4,866.<br>
Keep the combined projection as an offline candidate. Independent progress on changing goals and natural phrasing remains unproven.

# Learning which fact was requested

[Equivalence protocol](protocol.md) · [Fit](fit.json) · [All counts and paired intervals](results.json) · [Single-turn verification](replay.json) · [Manifests](manifests.json) · [Ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/tree/a17d901070623170b2302d56274ed1d2e2edb4ba/dataset/toolVSS)

After a result has been supplied, the agent needs a set of fields as its destination. The [previous control](../effects/provenance-results.md) was taught by matching newly mentioned facts in the subsequent reply against surviving rows. If another nonempty result arrived with that reply, the target was empty. On the recorded test panel, the first fit omitted 360 requested fields. When the automatic teaching procedure could read the subsequent reply on these same turns it missed 281 of those 360. This diagnostic suggested a source of systematic errors. It cannot prove that any particular decision came from a particular training label.

## The same fact in different notation

The [automatic matcher](../../wirevm/tools/observed_values.py) compares exact decimal values with fractional digits on both sides and 24-hour times to 12-hour clock readings with explicit meridiem. For example, 3.70 and 3.7 have the same decimal value. A record with 17:19 and a reply with 5:19 pm denote the same minute. Require a unique field for that key among compatible records. A common value potentially has several roles. The match identifies candidate teaching evidence only. It never grants access to a fact at inference. This choice of representations was informed by an audit of known populations.

In 49,531 training positions we added 1,650 clock and 625 decimal field signals across 2,131 positions in 2,016 dialogues from 17 services. The model has 332,401 parameters. Every fit used twelve passes, the same order and optimizer and the original inference path. The original training matrix and first control weights were reproduced byte for byte. The disjoint support profiles stayed unchanged. The two additional representations are used only during training and in retrospective diagnostics. No language model, generated paraphrases or human request labels enter the fit.

| Verified outcome | Development, original → equivalent | Change in percentage points, 95% interval | Test, original → equivalent | Change in percentage points, 95% interval |
|---|---:|---:|---:|---:|
| Complete on requests | 710.4 → 734.2 / 1,007 | +2.36 [1.42, 3.33] | 1,135.0 → 1,231.2 / 1,663 | +5.78 [4.70, 6.91] |
| Wrong or partial | 135.6 → 131.2 | −0.44 [−1.44, 0.56] | 221.2 → 182.6 | −2.32 [−3.27, −1.38] |
| Strict subsets delivered | 69.0 → 46.2 | −2.26 [−3.25, −1.33] | 122.4 → 60.8 | −3.70 [−4.58, −2.86] |
| Complete multiple requests | 256.4 → 270.0 / 412 | +3.30 [1.71, 5.02] | 405.0 → 466.8 / 681 | +9.07 [7.10, 11.15] |
| Complete on schemas absent from weight fitting | 216.4 → 238.8 / 397 | +5.64 [3.55, 7.73] | 805.8 → 860.0 / 1,132 | +4.79 [3.53, 6.06] |
| Unsolicited deliveries | 129.4 → 142.6 / 2,890 | +0.46 [0.06, 0.86] | 281.4 → 296.0 / 4,866 | +0.30 [0.05, 0.56] |
| All observed positions in a dialogue with requests | 449.4 → 464.4 / 758 | +1.98 [0.61, 3.38] | 698.6 → 765.2 / 1,259 | +5.29 [3.94, 6.67] |

These counts average five paired initializations. Intervals resample whole dialogues 10,000 times with fits kept together. The panels were examined during earlier research. The same source-preserving quotation path must produce checked syntax, deliver the requested values and pass rereading. The system may still say isolated values. The history score requires every requested set correct and silence on every unrequested turn in the scored panel for that conversation. The agent receives each logged result separately. We measured neither autonomous routes nor fluency. With the destination given, the executor delivered 913 of 1,007 and 1,477 of 1,663.

On 308 test questions containing either representation in the reference, mean completions rose from 162.2 to 252.6. Across the other 1,355 the change was 972.8 to 978.6, +0.43 points [−0.24, 1.09]. On development, corresponding changes were 22.2 to 41.2 of 83 and 688.2 to 693.0 of 924. Improvements are concentrated. On previously inspected replies, the added signals matched 53 of 88 on development and 148 of 185 on test. Of 37 additional mismatches on test, 36 were on turns with no request.

## Direction of the exchange

[Protocol before the second comparison](direction.md) · [Fits](direction-fit.json) · [All three variants](direction-results.json) · [Replay](direction-replay.json) · [First fit](../../models/toolVSS/request-direction.npz) · [Manifests](direction-manifests.json) · [Published deltas](https://github.com/ml-circuits-research/sop-llm-dataset/tree/3861633dccde936bfba3152051320bd1d5c0bdb2/dataset/toolVSS)

A reply can restate known data to get confirmation before an operation. Teaching this as a lookup makes an action request look like a request for information. We assigned two observable signals to that competing direction. Withhold the disclosure target when the subsequent system message contains a question mark. Withhold a field when a same-service call at the next system step after that message uses its name and a value present in the current result. This is weak supervision. Neither a question mark nor reuse proves the speaker's intent. Same service and matching value can still refer to different records.

In training, the first criterion removed 1,775 signals and the second 2,377 with 812 shared. The union affected 1,701 positions. Both apply to the automatically derived targets after recognizing equivalent values. There are still 49,531 training positions. Neither criterion is applied to model inputs or to held-out support profiles. No new field names, special replies, dialogue-act labels or intent annotations enter the fit. Comparing the teaching signals with held-out annotations after freezing the predictions, this would remove 171 extraneous and 10 genuine fields in development and 250 extraneous and 13 genuine fields in test. This cannot establish the separate effects of the two criteria on a trained model.

| Outcome | Dev original → both | Change in points, 95% interval | Test original → both | Change in points, 95% interval |
|---|---:|---:|---:|---:|
| Complete requested values | 710.4 → 739.4 | +2.88 [1.83, 3.96] | 1,135.0 → 1,222.8 | +5.28 [4.02, 6.54] |
| Wrong or partial delivery | 135.6 → 108.8 | −2.66 [−3.73, −1.64] | 221.2 → 149.4 | −4.32 [−5.36, −3.32] |
| Complete multiple requests | 256.4 → 267.4 | +2.67 [0.97, 4.44] | 405.0 → 459.2 | +7.96 [5.80, 10.24] |
| Complete on schemas absent from fitting | 216.4 → 242.8 | +6.65 [4.47, 8.88] | 805.8 → 859.2 | +4.72 [3.19, 6.22] |
| Unsolicited | 129.4 → 29.2 | −3.47 [−4.08, −2.88] | 281.4 → 89.0 | −3.95 [−4.44, −3.49] |
| Every scored position in dialogues with requests | 449.4 → 507.4 | +7.65 [5.94, 9.45] | 698.6 → 826.6 | +10.17 [8.53, 11.85] |
| Same with at least two requests | 83.8 → 97.2 / 211 | +6.35 [3.60, 9.29] | 113.8 → 161.8 / 335 | +14.33 [10.75, 18.15] |

**What generalizes?** The gain in complete responses still comes from questions with explicit decimals or clock values. Outside those 308 test requests, complete replies changed from 972.8 to 966.6 of 1,355, −0.46 points [−1.39, 0.43]. Wrong deliveries in that group fell from 140.4 to 119.4, −1.55 points [−2.26, −0.83]. More requests went unanswered. Relative to equivalence alone the direction intervention removed 207 unsolicited test deliveries at a mean cost of 8.4 complete answers. The change in complete responses versus equivalence alone is −0.51 points [−1.32, 0.31]. The model meets our criteria for further study. All five matched fits improved all three primary counts over the original control on test and development.

**Independent replay.** The fixed first fit takes 624,595 bytes without the reader, local demonstrations, decoder and the toolVSS runtime. The [one-request inspector](inspect_request.py) loads it with the original disjoint profiles. Across all 10,426 evaluation positions the CPU version reproduced the first fit's projections and delivery totals. The command below reads a real request for a phone number and a property. It delivers the number and a bare “True.” The facts are checked, but this phrasing would make a poor response to a visitor. This artifact is opt-in only.

**Navigation control.** On the [two-observation task](../conditional_navigation/README.md), the first original, equivalence and combined fits respectively passed 84, 79 and 87 of 115 development groups and 107, 117 and 109 of 164 test groups. On both goals of the crossed test they passed 2, 1 and 7 of 20 development groups and 4, 4 and 3 of 19 test groups. The panels reuse a small number of second prompts. This comparison starts from the source-isolated variant. The earlier navigation study used the linked projection before isolation. No convincing improvement on changing goals.

## Reproduction

Use the [source-isolated prerequisites](../effects/provenance-results.md#reproduce), the [controlled groups](../conditional_navigation/README.md#reproduction) and the sibling dataset repository. From sop-wireVM run the following.

~~~bash
source experiments/request_effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$MP/fit_effects.py"
python "$MP/measure_effects.py"
python "$MP/publish_effects.py"
python "$MP/check_effects.py"
CUDA_VISIBLE_DEVICES=0 python "$MP/fit_direction.py"
python "$MP/measure_direction.py"
cmp "$PD/direction/request-effects.npz" models/toolVSS/request-direction.npz
python "$MP/inspect_request.py" --split test --index 82
python "$MP/verify_counts.py"
python -m unittest discover -s tests -p 'test_*.py'
~~~

The verification script needs only Python and the two Git repositories. It checks the part hashes, row counts, automatic edit counts and the per-seed projection and delivery counts directly from the CSV ledgers.
