# How much of the request reaches the answer?

The projector learns which fields the user wants. An executor consults a recorded result and checks that all compatible records agree on every selected field. A renderer must reproduce the observed values, then the reader verifies the output. We changed the first and last steps separately. A supplied result table fixes the local environment. No complete site, choice of service or social conversation was evaluated.

## Learning destinations

[Protocol](links.md) · [Training statistics](links-fit.json) · [All counts and paired intervals](links.json) · [Per-turn ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/9eded5a3/dataset/toolVSS/DISCOURSE.md#mention-links-and-position-changes)

The [new representation](../../wirevm/tools/mention_links.py) keeps a word attached to its own slot and the incoming roles of its wire. A shared network compares each such mention with each field. It pools the strongest response along each of 16 learned dimensions and combines that evidence with the previous VSA sketch. The comparison with only public cues uses the same 332,401 parameters, zeroing the additional local associations. Both retain the previous global profiles. The linked variant uses aggregate counts of co-occurrences with disclosed fields from different support conversations. Those counts also use the Boolean teaching signal. The comparison cannot attribute a gain to syntax alone.

We ran ten GPU fits on the same 49,531 observations, twelve passes apiece. Each matched the earlier automatic target hash. The old model and two new variants use the same five seeds, examples, batches and optimizer schedule. The new networks share identical initial weights within each pair. Means below average over the five fits. Each 95% interval samples entire dialogues with the five results kept together. Both test populations were previously examined. A new schema was absent from weight fitting but still had a public description and local demonstrations.

| Measured outcome | Previous Boolean | Public links | Full links | Full minus previous in percentage points, 95% interval |
|---|---:|---:|---:|---:|
| Exact destination set, new schemas in development, 397 requests | 203.4 | 238.0 | 251.6 | +12.14 [8.84, 15.57] |
| Exact destination set, new schemas in test, 1,132 requests | 761.4 | 808.2 | 874.0 | +9.95 [8.33, 11.61] |
| Complete verified delivery, development, 1,007 requests | 505.6 | 531.6 | 529.8 | +2.40 [1.08, 3.77] |
| Complete verified delivery, test, 1,663 requests | 772.6 | 787.0 | 824.2 | +3.10 [2.21, 3.99] |
| Complete multiple requests, development, 412 | 142.4 | 154.0 | 162.6 | +4.90 [2.82, 7.09] |
| Complete multiple requests, test, 681 | 205.6 | 210.0 | 229.0 | +3.44 [2.03, 4.92] |
| Wrong or partial delivery, development | 105.0 | 90.8 | 107.6 | +0.26 [−1.02, 1.51] |
| Wrong or partial delivery, test | 193.8 | 173.4 | 172.8 | −1.26 [−2.09, −0.45] |
| Unsolicited delivery, development, 2,890 other turns | 187.8 | 189.6 | 193.6 | +0.20 [−0.18, 0.58] |
| Unsolicited delivery, test, 4,866 other turns | 310.6 | 283.8 | 334.6 | +0.49 [0.22, 0.77] |

Full links improved the primary comparison in every fit. Against public links alone, the differences on new schemas were +3.43 [1.18, 5.79] and +5.81 [4.46, 7.20] points. A public rule completing a nonempty original projection by a matching Boolean term recovered 225.4 and 808.8 sets on these schemas. That control can inspect actual values. Among all requests where this cue did not find a requested field, full links versus the previous Boolean model changed exact selection by −0.14 [−1.39, 1.14] and +3.85 [2.80, 4.90] points. The evidence for transfer beyond lexical cues is mixed.

## Changing the position while keeping the question

[Protocol](positions.md) · [Results](positions.json) · [Replay](positions.py)

On the original data, the first record alone contains every required value in 977/1,007 and 1,624/1,663 requests. This shortcut motivates the paired intervention. We changed a single visible value in the preceding disclosure, extracted the constraints again and required a different supported answer with the same question. Each version also ran with the table reversed. The first paired seed was used throughout. No human responded to these synthetic changes.

| Required on both positions and table orders | Development, 244 pairs | Test, 455 pairs |
|---|---:|---:|
| Previous Boolean, complete values | 197 | 330 |
| Full links, complete values | 199 | 356 |
| Previous Boolean, exact verified text | 114 | 166 |
| Full links, exact verified text | 118 | 174 |
| Full links, answer given after evidence removal | 1 | 6 |

The verified differences of +1.64 [−1.66, 4.98] and +1.76 [0.00, 3.68] points do not establish a reliable gain. The learned destination did not change when the visible value changed. The executor supplied the appropriate value. This tests a single position change, leaving a long-term representation of conversation open.

## Exact output of retrieved values

[Audit of blocked values](roundtrip.json) · [Protocol](literals.md) · [Paired outcomes](literals.json) · [Quotation tool](../../wirevm/tools/quotation.py)

Across the two populations, the linked model determined both answers on 555 position pairs. Only 292 survived the original renderer. In 257 of the remaining 263 pairs, the literal order already matched the required answer. Two more needed a separator unavailable to the decoder. Four did not align under the existing alignment algorithm. A gap includes spaces, punctuation and symbols.

The optional quotation path tries the existing renderer first. On failure, it checks each ordered decoder token against the exact string logged by the tool. Only separators, punctuation and symbols from that string may be interleaved. The final value and the reread circuit must match exactly. No answer annotation is available at inference. This method uses source information beyond the syntax circuit. It is appropriate only for faithful quotation. Its gain is independent of learning a better dialogue policy.

| Same first linked fit, original → source separators | Development | Test |
|---|---:|---:|
| Complete requests | 526 → 700 of 1,007 | 818 → 1,125 of 1,663 |
| Complete multiple requests | 162 → 254 of 412 | 229 → 406 of 681 |
| Strictly correct subset | 45 → 65 | 96 → 124 |
| Correct set plus extra fields | 49 → 60 | 70 → 89 |
| Other mismatches | 14 → 18 | 23 → 30 |
| No delivery on a request | 373 → 164 | 656 → 295 |
| Unsolicited replies | 216 → 234 of 2,890 | 372 → 392 of 4,866 |
| Both positions and both orders verified | 118 → 199 of 244 | 174 → 356 of 455 |
| Answer given after evidence removal | 1 → 1 | 6 → 6 |

Complete delivery gained 17.28 [15.03, 19.60] and 18.46 [16.70, 20.32] percentage points. This is a post hoc test of previously diagnosed failures. Restoring separators can also expose incorrect selections. We retain this as an opt-in path. The next bottleneck is distinguishing requested information from other facts the source could supply. A verified value can still be irrelevant, and a series of bare values need not make a natural response.

## Reproduction

Use the [support and cache preparation](README.md) including the five paired fits and the first Boolean checkpoint. Commands start in the project root.

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/links.py" train
CUDA_VISIBLE_DEVICES=0 python "$P/links.py"
python "$P/score_links.py"
python "$P/linked_live.py" --build --check
python "$P/positions.py"
python "$P/roundtrip.py"
python "$P/literals.py"
python "$P/publish_links.py"
~~~

The [compressed first-seed projection](../../models/toolVSS/linked.npz) is 624,425 bytes including its vocabulary. Reader, decoder, local profiles and recorded observations are separate. Its independent NumPy implementation [matched](linked-live.json) all 10,426 field selections and delivery decisions of the batch implementation. The first command below uses the original renderer. The second enables quotation. Both require the prepared corpus and parent archive.

~~~bash
source experiments/effects/env.sh
python "$P/linked_live.py" --split test --index 0
python "$P/linked_live.py" --split test --index 0 --quote
~~~
