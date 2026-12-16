# E79 · What can the system actually say?

We measured whether prior context improves learned reaction selection and separately inspected every available source of dynamic content in two chat builds.<br>
The earlier message added 0.49 points to conditional classification. In 5,000 isolated messages and 200 longer-session turns, even forcing memory lookup and inference returned no contextual value or supported conclusion.<br>
Prioritize making conversational content available to the planner. Neither neural classifier is deployed. The fixed review candidate and the public demo remain unchanged.

## Capability before preference

An [audit of reachable operations](capacity.py) followed the owner's challenge about first principles, after the classifier comparison. It asks what a perfect choice among the current outer actions could do in ordinary dialogue. It is an output-capability diagnostic, not a semantic score for how well a person could answer. A fixed answer can be excellent in context.

The [outer policy](../../wirevm/tools/chat.py) can select a social or persona family from 197 forms in 42 families and some two-part combinations. The other choices are memory consultation, inference and inspection of attached results. No service is attached in these conversations. The [memory tool](../../wirevm/tools/session.py) must identify the requested property and retrieve a compatible assertion. The [inference tool](../../wirevm/tools/ontology.py) accepts only a small fragment starting with a single binary clause of three wires. Operational names in the inner model do not imply reachability. The topic expansion operation requires a topic-producing call that is not a starting action here. Reflection is offered by the listener but absent from both models' learned outer action sets. The optional binding extension is absent too. The audit checks these properties at runtime.

We forced the two dynamic paths independently **before** each actual turn on separate forks. We counted even values that would later fail rendering and supported or refuted conclusions backed by a proof. We checked the actual output against a superset containing the fixed banks, verdicts and supported combinations. This deliberately favors the existing planner. No string match against a human reference is needed.

| Cohort | Model | Messages | Dynamic opportunities | Actual replies from fixed material | Distinct texts |
|---|---|---:|---:|---:|---:|
| E75 isolated | E66 on E63 | 5,000 | 0 | 5,000 | 42 |
| E75 isolated | E73 | 5,000 | 0 | 5,000 | 42 |
| E66 twenty dialogues | E66 on E63 | 200 | 0 | 200 | 43 |
| E66 twenty dialogues | E73 | 200 | 0 | 200 | 43 |

[Counts, action sets and positive controls](capacity.json) · [Input provenance](long-inputs.json) · [Per-turn ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ce8e66cf34af2a708adfef7544616728a531aa9c/dataset/toolVSS/RESPONSE-HISTORY.md)

Nine isolated inputs failed to read. The remaining 4,991 and all 200 longer turns yielded unsupported inference in both builds. The same audit recovered Ada after a name statement and Mia after “Mia owns Rex.”, “Rex is a poodle.” and “Who owns a mammal?”. Positive controls are separate. Both cohorts use SODA, a synthetic corpus. Isolated messages lack earlier context. The longer panels replay a single recorded speaker with the model's own prior responses. The recorded next speaker message may presume a different reply. These are observed trajectories. Changing the entire conversation could create different future opportunities. This finding neither bounds subjective quality nor rules out responses from a future attached service.

## What the learned selection comparison tells us

[Protocol](protocol.md) frozen at ce2bbd44 · [Fit](fit.json) frozen at 54465440 · [Test](test.json) · [Development](dev.json) · [Confusion matrix](test-confusion.csv) · [Sensitivity probes](probes.csv)

Take four alternating turns. The user speaks, the partner asks a question, the user answers and the partner reacts. Compare predicting the reaction family using only the question and answer to adding the initial user message. This is a direct test of availability of context in selection. The question is supplied by the corpus. The reaction's first sentence must match a single permitted surface in [the inventory](inventory.json). Out of 1,069,422 such question windows in training, 154,820 matched and 154,813 had all three readings. Of 251,953 question windows in test, 36,186 matched. The rest are *unlabeled*, with no inference about their plausibility. The label distribution is uneven. Five training targets concern affection, 68,816 concern positive reactions.

Use existing SOP readings in [archived SODA modules](data.json) with original module and conversation IDs. The two networks use the same 16,384 × 24 feature table layout, three mean-pooled channels, 48 hidden units and twelve outputs (397,308 parameters). The control always zeros channel one. Seed, initialization, six passes and minibatch order match. Both use CPU training and the same [frozen inference code](../../wirevm/tools/reply_context.py). The archives use float16 matrices. Loss fell from 1.196 to 0.608 and 1.187 to 0.584 respectively. No external encoder was involved.

| Test | Cases | Question and answer | Plus earlier user | Difference in points, paired 95% interval |
|---|---:|---:|---:|---:|
| Known reaction | 36,186 | 25,080 | 25,257 | +0.49 [0.20, 0.77] |
| Answer ≤5 words | 1,036 | 750 | 755 | +0.48 [−1.45, 2.42] |
| Same question and answer, different prior statements | 319 | 248 | 257 | +2.82 [0.31, 5.64] |
| Question from current inventory | 1,137 | 764 | 779 | +1.32 [−0.44, 3.08] |

The majority family got 15,968/36,186. Opposite signed predictions fell from 471 to 467 of 28,396 signed targets, with 13 in each model on short answers. The small overall effect offers little support for a major fluency improvement. Within inventory questions, shuffling the prior message while keeping the last sentence of the question matched reduced the second model's score by 39/1,137. The real context matters to this model. The comparison against the model that never saw context was inconclusive on this subset. The secondary slices overlap. Intervals resample 31,549 whole test dialogues for the primary comparison, without accounting for training-seed variation. These modules have been used in earlier experiments.

On the controlled E78 “Really?” / “Yes.” cases, the second model selected a positive family 176 times and generic acknowledgment 100 times. The first model always chose acknowledgment. These are classifier outputs with rVSS, without gold labels. They were never served as chatbot replies. Variation alone cannot demonstrate progress.

## Reproduction

Use the pinned sibling datasets with Python 3.12 and NumPy. Fitting additionally uses CPU PyTorch. Run `bash experiments/e79_prior_statement/replay.sh` to index the published readings, validate the fingerprints and rerun both measurements. The optional `--fit` flag refits both networks. The compressed [pair](pair.npz) and [triple](triple.npz) models are separately portable. The scripts cache computed feature IDs in external storage. All output tables use hashes and at most 999 records plus a header per CSV file. The source [SODA terms and credits](https://github.com/ml-circuits-research/sop-llm-dataset/blob/ce8e66cf34af2a708adfef7544616728a531aa9c/README.md#attribution) apply.

Verification included a clean replay with the published data and all 184 repository tests via `python -m unittest discover -s tests -p "test_*.py"`. The existing import test emitted its open-file warning.
