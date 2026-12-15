# toolVSS · learning destinations from observable changes

We trained the [linked toolVSS projection](linked-results.md) to identify every requested dimension from syntax and observed effects without annotated intent labels or an LLM.<br>
It gained 12.14 and 9.95 percentage points on exact sets in schemas absent from fitting. Preserving separators separately recovered more complete answers and exposed more incorrect selections.<br>
Keep this optional. The recorded service result and local demonstrations are supplied, and the public chat remains unchanged.

[New results and commands](linked-results.md) · [Compact NumPy inference](linked_live.py) · [Weights](../../models/toolVSS/linked.npz) · [Protocol](links.md) · [Paired interventions](positions.md) · [Exact quoted values](literals.md)

## Current result across initializations

[Which observation caused the disclosure?](provenance-results.md) Separating new service results reduced unsolicited deliveries in all five paired runs in each population. The first archived fit also delivered fewer complete answers.

[Subsequent clarification test](branching.md) · [Outcomes by population](clarification.json) · [Partial answers](partial.json)

[Rule and original comparison](boolean.md) · [Repeated comparison protocol](repeats.md) · [All paired counts](repeats.json) · [Training](repeats.py) · [Scoring](score_repeats.py)

The same 329,633-parameter projection was trained from five initializations with ordinary literal disclosure targets and with a second signal restricted to Boolean fields. The first run reproduced the isolated side study on all 10,426 selection sets for both methods. A broader version that accepted every field type had a different outcome, documented below.

| Outcome | Development mean count, original → Boolean | Change in percentage points, 95% interval | Earlier test mean count, original → Boolean | Change in points, 95% interval |
|---|---:|---:|---:|---:|
| All correct replies | 465.8 → 505.6 of 1,007 | +3.95 [2.69, 5.24] | 742.4 → 772.6 of 1,663 | +1.82 [0.95, 2.74] |
| Correct on multiple goals | 128.4 → 142.4 of 412 | +3.40 [1.66, 5.33] | 192.4 → 205.6 of 681 | +1.94 [0.59, 3.37] |
| Wrong deliveries | 105.2 → 105.0 of 1,007 | −0.02 [−0.93, 0.88] | 182.6 → 193.8 of 1,663 | +0.67 [−0.14, 1.50] |
| Unsolicited deliveries | 193.2 → 187.8 of 2,890 | −0.19 [−0.55, 0.17] | 316.8 → 310.6 of 4,866 | −0.13 [−0.39, 0.14] |
| Correct on familiar schemas | 388.4 → 421.4 of 610 | +5.41 [3.63, 7.30] | 198.0 → 227.0 of 531 | +5.46 [3.61, 7.48] |
| Correct on unseen schemas | 77.4 → 84.2 of 397 | +1.71 [0.40, 3.15] | 544.4 → 545.6 of 1,132 | +0.11 [−0.85, 1.10] |

Counts are means across the same five paired seeds. The intervals resample whole conversations, keeping all five fits together. Each evaluation population was already known. A gain on familiar schemas replicated. Transfer to unseen schemas was inconsistent. The intervals on errors and unsolicited delivery permit both improvement and deterioration. A product release needs an independent test of supported, appropriate responses.

Use the environment from the reproduction section. The three commands use the same automatic profiles, save weights and per-turn decisions outside Git, then evaluate after freezing both populations.

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/repeats.py" train
python "$P/repeats.py"
python "$P/score_repeats.py"
~~~

## Original comparison of local evidence

[Protocol](automatic.md) · [Fit](automatic-fit.json) · [Development](dev-results.json) · [Previously examined test population](test-results.json) · [Numeric ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/75e6eb8e4126f41ceda6c5395d5fc4d182f480e1/dataset/toolVSS/DISCOURSE.md#toolvss-and-the-destination-of-a-question) · [Compact weights](../../models/toolVSS)

## What a destination means

Let R be the observed relation, with one dimension for each declared field. A position is the set of rows of R still compatible with what was disclosed. A question asks for a subset G of dimensions. For each dimension in G, all surviving rows must support exactly one common value. An observation can resolve a coordinate without resolving the entire position.

A record of the preceding operation is supplied. The learner predicts G. The [executor](../../wirevm/tools/effects.py) follows a fixed read-only path for each selected coordinate. It uses the existing consultation, reminder, speech and halt tools. A value has to survive rVSS, decodeNL and rereading unchanged apart from adding a final period. If any part fails, the session withholds the entire result. It never calls a generative model or an older policy on failure. The public chat application is separate.

A correct delivery here means the whole set of field/value pairs agrees with the request and that the values reached verified text. The actual utterance can consist of several bare fragments, with ambiguity about which belongs to which field. These results measure neither naturalness nor the ability to choose a sequence of different operations. The recorded service and result snapshot fix the local map in advance.

## What taught the model

We used the [pinned Schema-Guided Dialogue corpus](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78) of simulated services with human-worded turns. The method requires ordinary transcripts and result logs. It does not require a person or an LLM to annotate those transcripts. The schema, existing rVSS and decodeNL still come from outside this learning procedure.

1. [Discard annotations](streams.py) and retain speaker, text and logged service results. The public field descriptions and names identify candidate axes. Locate values in the preceding response by case-folded word spans. Reject competing or overlapping matches. Use the inferred visible constraints to narrow the relation.
2. During training only, look at the subsequent response. A newly revealed coordinate is one whose value is recognizable there among the surviving records and whose field was absent from the earlier disclosures. Treat the new set as the target, even when empty. This can reward unsolicited answers and penalize requested information that was paraphrased or omitted.
3. The [training split](automatic-fit.json) contained 49,531 observations from 16,001 dialogues, including 49,517 readable questions. There were 13,197 nonempty automatic targets, 2,824 with multiple fields, and 16,694 positive coordinates before masking unreadable inputs. No supplied training labels enter the automatic path. Retraining after explicitly stripping annotations gave byte-identical target hashes, model files and both sets of predictions on the recorded machine.
4. [Both projections](automatic.py) start at the same random weights and receive the same batches. Each uses two 1,024-dimensional VSA channels for literal and role-bound evidence. The public description model gets zeros for the additional features. The combined model receives statistics of observed effects associated with query terms and structural roles, split by unique, ambiguous and already visible disclosures. Local profiles use consensus values across compatible records. They contain aggregate question evidence and supply no answer values.
5. In training, a dialogue's profiles come from the opposite half of the training dialogues. For each evaluation population, even SHA-256 dialogue IDs supply local examples and odd ones are scored. Development had [3,642 support and 3,897 scored turns](dev-decisions.json), test had [6,493 and 6,529](test-decisions.json). Both prediction files were frozen before scoring. Public schema descriptions and local examples are available on maps unseen during training.

## Paired results

The development population was reserved for this comparison. It had been used on a different task. The earlier test population informed this study. The columns under supplied give away the intended coordinates to the same read and rendering path for diagnosis only.

| Outcome | Population | Descriptions | Combined | Supplied |
|---|---:|---:|---:|---:|
| Development, complete requested dimensions | 1,007 | 650 | 660 | 1,007 |
| Complete values before rendering | 1,007 | 615 | 622 | 914 |
| Correct verified delivery | 1,007 | 465 | 468 | 697 |
| Wrong or incomplete delivery | 1,007 | 121 | 98 | 1 |
| Correct delivery, multiple destinations | 412 | 140 | 127 | 239 |
| Correct delivery, new maps | 397 | 74 | 78 | 222 |
| Any delivery without a request in this schema | 2,890 | 209 | 156 | 0 |
| Earlier test, complete requested dimensions | 1,663 | 1,033 | 1,066 | 1,663 |
| Complete values before rendering | 1,663 | 941 | 990 | 1,477 |
| Correct verified delivery | 1,663 | 705 | 750 | 1,116 |
| Wrong or incomplete delivery | 1,663 | 199 | 169 | 0 |
| Correct delivery, multiple destinations | 681 | 198 | 192 | 369 |
| Correct delivery, new maps | 1,132 | 503 | 552 | 817 |
| Any delivery without a request in this schema | 4,866 | 334 | 277 | 0 |

The primary change in complete values was +0.70 percentage points on development, 95% interval [−1.10, +2.47]. The change in correct deliveries was +0.30 [−1.31, +1.90]. Wrong deliveries fell by 2.28 points [−4.15, −0.40] while withheld replies on requests increased from 421 to 441. Correct deliveries on multiple destinations fell by 3.16 points [−5.62, −0.95]. The secondary population showed +2.95 [1.43, 4.47] on values and +2.71 [1.29, 4.13] on correct deliveries. Paired intervals resample whole dialogues 10,000 times, conditional on calibration and the observed schemas. They do not cover training randomness or new map families.

The 539 missed development deliveries break down into 93 for which even supplied coordinates did not recover the recorded values, 292 further losses at coordinate selection and 154 exact values that failed to reach verified text. The single wrong delivery with coordinates supplied illustrates that agreeing surviving records can also identify the wrong item. A failed text check can occur in reading, decoding or the round trip.

## Does increased capacity help?

We [changed the two hidden widths](capacity.md) on the combined path ([paired observations](https://github.com/ml-circuits-research/sop-llm-dataset/tree/48e061d8ea5cf67687275c23c10bef04fc94d907/dataset/toolVSS)), from 128 and 96 to 768 and 384. Both selectors used the same automatic signals and order for 2,328 updates. The [original manifest](automatic-fit.json) gives 329,633 parameters and the [width study](capacity-fit.json) gives 2,826,625. The latter occupies 5,249,727 compressed bytes, kept in the external experiment directory only.

| [Development](dev-capacity-results.json) | Original | Wider |
|---|---:|---:|
| Exact training signal, 13,197 nonempty cases | 10,988 | 10,961 |
| Complete values, 1,007 requests | 622 | 611 |
| Correct verified replies | 468 | 459 |
| Wrong verified replies | 98 | 116 |
| Withheld | 441 | 432 |
| Unsolicited replies, 2,890 empty requests | 156 | 252 |

The change in correct deliveries was −0.89 percentage points, 95% paired interval [−1.99, +0.20]. The change in wrong deliveries was +1.79 [+0.60, +3.03]. On the [earlier test population](test-capacity-results.json) correct deliveries went from 750 to 710 of 1,663, a change of −2.41 [−3.43, −1.35]. A lower average training loss did not translate to more exact training decisions. Keep the smaller model under this schedule. A single change in width with a single seed leaves the effect of other schedules and additional evidence open.

## What is observable in the teaching signal?

[After scoring](observable.py), give the automatic label extractor the actual following reply on the scored turns. This measures label quality only. On development, [the extracted set](signal.json) matched 463/595 single requests and 200/412 multiple requests. It missed at least one requested dimension in 211/412 and introduced a new dimension in 227/2,890 turns with no recorded request. On the second population it matched 740/982 single and 310/681 multiple requests. A missing observation is weak evidence for rejecting a destination. A next hypothesis is to model partial observations explicitly and test whether this recovers joint goals without inflating unwanted deliveries.

## Does a repeated reference to a field improve the teaching signal?

The [echo rule](echo.md) can add a previously invisible dimension to the training target when all compatible records agree on its value. A word unique to the field in the public schema must occur in the question, and a word unique to that same field must occur in the response. The two words may differ. We used the name and description of every field. This is an independent definition. We did not have the original pilot's vocabulary and did not try to match its label scores on the evaluation replies.

[Retraining](echo-fit.json) reproduced the original combined weights byte for byte, then changed only the target matrix. The additional 5,739 field labels appeared in 5,500 examples. Of them 2,312 were Boolean. The count of examples with multiple goals rose from 2,824 to 5,426. Neither the echo rule nor the following reply of a scored turn is an input at inference. Both arms use identical profiles built from prior, disjoint support dialogues, identical minibatches and the same 2,328 updates. The [paired ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ac91f4f7a411269e5095c7df82a108cb2cfb335a/dataset/toolVSS/DISCOURSE.md#toolvss-and-the-destination-of-a-question) include both models and the supplied-goal check.

| Outcome | [Development](dev-echo-results.json) original → echo | [Earlier test](test-echo-results.json) original → echo |
|---|---:|---:|
| Nonempty requests | 1,007 | 1,663 |
| Correct complete values | 622 → 636 | 990 → 972 |
| Correct verified replies | 468 → 468 | 750 → 726 |
| Wrong verified replies | 98 → 167 | 169 → 269 |
| Withheld on requests | 441 → 372 | 744 → 668 |
| Unsolicited deliveries | 156 → 308 of 2,890 | 277 → 480 of 4,866 |
| Correct delivery, multiple goals | 127 → 138 of 412 | 192 → 196 of 681 |

On development the paired changes in percentage points were 0.00 [−2.35, +2.26] for correct delivery, +6.85 [+4.85, +9.03] for wrong delivery and +5.26 [+4.30, +6.23] for unsolicited delivery. The corresponding changes on the other population were −1.44 [−3.43, +0.54], +6.01 [+4.11, +7.93] and +4.17 [+3.50, +4.87].

The [post-score field audit](echo-audit.json) uses declared Boolean types and requested fields, with no scored response text. The original model selected zero of the 224 requested Boolean fields in development and zero of 343 on the other split. Echo selected 126 and 196 respectively. Complete deliveries on requests including a Boolean went from 0 to 47 of 213 and 0 to 55 of 319. On other requests the model lost 47 and 79. Those are net changes in different subpopulations. This audit counts all requested Boolean fields, independent of the earlier pilot's count of omitted labels.

Keep the original combined selector. Repeating a property can be evidence that it matters, but also happens when people correct, restate or merely discuss it. A true value in the source alone cannot justify offering that value. [Compact echo weights](../../models/toolVSS/echo.npz) are archived for reproduction. The local candidate is unchanged.

## Earlier supervised reference

The [first comparison](protocol.md) learned associations automatically, then trained its final classifier on supplied targets and used annotated visible facts. It predates the requirement to remove these dependencies. Its results remain separate. The named VSA model had descriptions and no local examples. The hidden-name model had examples and no descriptions. These are unequal information budgets.

| Earlier test requests | Complete values | Correct delivery | Wrong delivery |
|---|---:|---:|---:|
| Public names and descriptions | 1,296 | 914 | 231 |
| Hidden names with observed profiles | 949 | 685 | 174 |
| As above with profiles displaced | 2 | 2 | 771 |

On 1,663 requests, hidden names changed delivery by −13.77 points [−16.03, −11.55] versus descriptions. It recovered 88 deliveries the named model missed and lost 317. [Checks](checks.json) preserved selected sets and lookup values on all 6,529 turns under relabeling and reordering. Replacing and erasing 1,624 selected hidden coordinates changed or blocked the read as required. These checks concern the executor and anonymous projection only. [Full results](results.json).

## Reproduction

From the repository root use the [NLP environment](../../spark/README.md), sibling checkouts of soplang-nlu, soplang-words-lib and sop-llm-dataset, and the [E37 archive](../e37_planning/services.py) at its pinned path. The automatic comparison uses PyTorch and NumPy. The checked-in models each have 329,633 parameters. The combined compressed pack is 617,195 bytes excluding the local observation index, reader and E66 rendering archive. The archive is reconstructed from Git if needed. No service is contacted.

~~~bash
source experiments/effects/env.sh
python "$P/verify.py"
bash "$P/replay.sh"
bash "$P/redacted.sh"
python "$P/live.py" --split dev --index 0
~~~

The verifier needs only the repositories and Python dependencies. Replay uses the [recorded automatic model files](../../models/toolVSS) when no external checkpoint is present. The redacted rerun uses the original GPU and environment for byte comparisons. Set EFFECT_GPU to change the GPU ordinal. Reproducing the earlier supervised comparison separately requires the original [bound weights](../e82_destinations/bound.json), and FIT_PYTHON with scikit-learn 1.9.1. Use `bash experiments/effects/replay.sh --prior`.

The [live audit](live.json) replayed the combined path one observation at a time. It verified the selected sets, delivery decisions and history commits for 10,426 turns, including abstentions. It committed 722 and 1,196 replies respectively, including incorrect and unsolicited replies. Every observation starts a new session with the recorded result. No earlier generated answer can improve the subsequent measurement.

To repeat the width comparison after replaying the original models, use the recorded environment. The score command checks the identity of all smaller-model selections on both populations before opening the references.

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/capacity.py" train
python "$P/capacity.py"
python "$P/score_automatic.py" --capacity
python "$P/verify.py"
~~~

For echo, start with the original automatic replay. The training command rebuilds the original control and checks its exact weights. Omit that command to use the archived packs. The live verifier replays each question in isolation with the same read-only result.

~~~bash
source experiments/effects/env.sh
CUDA_VISIBLE_DEVICES=0 python "$P/echo.py" train
python "$P/echo.py"
python "$P/score_automatic.py" --echo
python "$P/echo_audit.py"
python "$P/live.py" --arm echo --check
python "$P/verify.py"
~~~
