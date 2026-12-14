[Specifications](../README.md) › DS35

# Assistant turns and transfer

> "tu cind judeci coerenta chatului vezi daca nu vin probleme de la  decodeNL cum o judeci? poti vedea unde se taie firul?"

[UR-55](../UR.md#ur-55-chat-through-points), [FS-29](../FS.md#fs-29-dialogue-through-vsa-points),
NFS-13 and NFS-15. [Run commands](../../../spark/README.md#e10-assistant).
All report paths below refer to [E10](../../../experiments/e10_chat/).

## What changed after DS34

E10 explores the wireVSS branch. It uses the [DS34 field representation](DS34-chat.md#compositional-decoding)
and replaces the single regression target with a sequence of factors per predicted wire.
The separation matters when interpreting recovery. Training uses next-step labels from SOP readings of
assistant turns, including deliberately authored practice conversations. The exercise design provides
supervision. The earlier E9 experiments compare the three strategies on a different objective.

* The reader is soplang-nlu spacy-direct. Training sees both roles and predicts only assistant successors.
  An input position contains a 2,048-component linked wire point, 300 normalized spaCy features and a
  384-component bundle of case-folded literal word atoms. Nonempty bundles are real valued. Control
  points represent roles and boundaries. No user reference answer is supplied in free conversation.
* The summary variant aggregates token features at the end of the user turn with inverse document
  frequency weights. In the meaning variant a frozen all-MiniLM-L6-v2 encoder reads the user literals
  in **wire order** up to 128 subword tokens. Its normalized output bound to a role replaces the final
  384 features at this boundary. This auxiliary encoder has its own tokenizer and learned parameters.
  It does not generate text. The 13,015,872 trainable predictor parameters exclude this encoder,
  the reader, spaCy features and decodeNL. The full pipeline exceeds 25 million parameters.
* A causal Transformer with six layers of width 384, six heads and 160 positions feeds a GRU.
  At each wire it predicts a direction for each successive factor. A dot product scores a fixed book of
  384-component bipolar atoms. These encode types, typed keys, literal strings, enum values, relative
  addresses, copy ordinals and control decisions. The schema limits choices at inference.
  Copying predicts the ordinal within a source wire plus attention to an earlier user position. Only
  the first eight literal occurrences of each user wire are addressable. The most recent matching
  occurrence is the training target. Unknown strings outside both inventories cannot be spelled.
* The chosen factors determine a composite point. Compose independently unbinds this point, checks
  the schema and assigns fresh IDs. Only reconstructed wires go into the next prefix. A match here
  measures fidelity after factor selection. It says nothing about the correctness of that selection.
  Inference permits 48 wires per sentence, 32 slots per wire, 72 decisions per reply and four sentences.
  The answer preserves completed sentences on a limit and reports a status. The model uses no
  dictionary of complete wires or circuits and no runtime response templates.
* The same decodeNL model realizes every run. Its gap predictor can affect meaning through punctuation
  or order. In particular, negation, quantity and who did what to whom must survive.

## Measurement

1. Inspect the input SOP against the prompt. In each free session the only previous assistant turns
   are the model's own. Inspect output wires before realization. The inspector shows literals, the
   permutation inferred from the text, native validity and readback differences. A difference may
   come from either the reader or the realizer. The counter for unbinding includes unfinished wires
   even when no complete sentence can be displayed.
2. Pass reference circuits from the test split to decodeNL in isolation. In `meaning/diagnose.json`
   all 452 reference sentences preserved their literal multiset. Of these, 401 matched exactly,
   44 differed in spacing or punctuation and seven in order. The sample includes routine greetings
   and repeated exercise families. Read examples to judge whether a difference changes meaning.
3. Give the predictor the reference history. Record the first differing decision, including stop.
   `factors.py` also supplies the correct earlier factors at every step and scores the unconstrained
   argmax of the training objective. A copy must point to the labeled position. Unknowns count as misses.
   A complete wire must match including the closing action. Restrict scoring to the final assistant turn.
4. `recall.py` starts from the same reference conversation prefixes and generates the entire response.
   Report exact normalized words and multisets **only as memorization diagnostics**. Distinct answers
   can both be correct. A swapped name or number can reverse meaning with an identical multiset.
5. Read each free reply in context against the criterion written before the run. Record useful, partial,
   abstain or wrong in a separate review CSV tied to the exact prompt and reply by digest. A useful
   clarification asks for relevant missing information. An admission of uncertainty alone is an
   abstention. Incomplete help earns partial credit only in the separate partial column. An irrelevant
   answer, unsupported assertion or failed explicit constraint is wrong. A paraphrase is acceptable.
   Reviews are qualitative judgments by the coding assistant, unblinded, with no independent rater.
   No review is consumed by the model.

## Data and controls

See [sources and limitations](../../../dataset/README.md#e10-assistant-data). The fourteen new modules
have 342,412 nonempty readings, 2,860,350 wires and 60 empty readings. All nonempty readings passed
both round trips and the native validator (`audit-data.json`, `validation.json`). The overlap report
counts training words split on whitespace in complete examples, before synthetic concatenation.
The original five modules total 9,322 examples and 437,058 words. The expanded nine total 38,914
examples and 3,404,234 words. The website and limits modules are separate controls.

The first model trained for 15 epochs. Summary also changed dropout, number of epochs and copy preference.
Meaning trained for 18 epochs and mixed random pairs of short exchanges to create changes of topic.
The `train_items` field includes these extra sequences. Each follow-up starts from the quantized meaning
predictor and rebuilds its own targets. The fit control uses all 12,314 observed assistant literals,
no dropout and 1,997 everyday dialogues. Expanded changes the frequency threshold, data mixture and
learning schedule. Scope uses generated practice and explicit unsupported requests. These changes
prevent a causal claim about the effect of any single feature. All runs use one seed.

## Memorization and distribution shift

The following counts come from `factors.json` and `recall.json` within each directory.
The sample comprises 64 distinct substantive training contexts and 64 unseen contexts from everyday.
Each number counts exact matches against one published completion. Natural conversation permits others.

| Directory | Train wires / 1,201 | Test wires / 1,198 | Train literal or unknown / 1,722 | Test literal or unknown / 1,778 | Train replies with same words in order / 64 |
| --- | ---: | ---: | ---: | ---: | ---: |
| meaning | 235 | 183 | 722 | 589 | 0 |
| fit40 | 1,173 | 178 | 1,701 | 507 | 41 |
| fit | 1,196 | 179 | 1,721 | 512 | 54 |
| expanded | 242 | 212 | 665 | 591 | 1 |

At 60 epochs, 59 of 64 training replies matched the multiset. None of the 64 test replies
did. One memorized answer claimed a hurricane warning without live data. `claims.py` flags 119
possible access or currency issues in everyday training turns for review in `claims.csv`. These
are cues, including false positives. No automatic rejection or factual verification is implied.
The expanded model improved conditional wire recovery and did poorly on free answers. In its
transfer run 87 of 92 sentences were valid and 49 survived readback. Only one of 40 turns helped.
Thus the grammar tests alone would give a misleading picture of conversational progress.

## Auxiliary encoder experiments

For current pretraining from scratch see [E11](../../../experiments/e11_scale/README.md).
The [E12 browser model](../../../experiments/e12_social/README.md) and [E13 dialogue experiments](../../../experiments/e13_dialogue/README.md)
use pure VSA input. See the [browser policy](../../../browser/README.md) for whole-exchange truncation and repetition handling.

**These results involve an additional pretrained semantic model.** This was a separate exploratory
choice beyond the original SOP and VSA design. E11 removes the auxiliary features. Do not attribute
E10 gains to wireVSS alone. We have no matched evidence that adding MiniLM is beneficial overall.

In scope, the new support and limits exercises replace everyday in fine-tuning. Copy changes
the preference for copying a known value. It uses the fraction of training occurrences where the
literal appeared earlier on user wires, with a cutoff of 0.8. Unknowns remain eligible. Context
adds reformulations and current-information limitations. Follow adds more multi-turn exercises.
The later three stages start from meaning, copy and context respectively. `train.json` in each
directory records the optimizer settings, seed, starting model and observed losses.

Smooth, anchor, blend and thread use scope, copy, context and follow respectively. They mix a user
turn's final summary with an average of its four nearest **training user** summaries. We use the
cosine of the MiniLM channel, softmax scale 40 and a blend fraction of 0.72. The memory stores
input vectors only. It can still introduce misleading associations. The small search control uses
blend, branches at fractions 0.72, 0 and 1, then favors completed paths with the best mean log
probability of all selected factors and copy addresses. Confidence can favor an unhelpful abstention.
These trials do not use VM tools.

| Model | Development / 41 | Website / 40 | Follow-ups / 25 | Open transfer / 40 |
| --- | ---: | ---: | ---: | ---: |
| meaning | 37 | 13 | — | 1 |
| expanded | 30 | 12 | — | 1 |
| scope | 35 | 16 | — | 0 |
| smooth | 39 | 22 | 10 | 0 |
| blend | 36 | 24 | 12 | 1 |
| search | 37 | 20 | 11 | 0 |
| thread | 39 | 26 | 16 | 1 |

The cells count useful answers only. See `reviews.json` and the per-run review CSVs for the four
verdicts. Thread also gave 34 abstentions and five wrong answers on transfer. This fails the chat
goal. Several panels were inspected while developing later exercises. Transfer samples the first
two substantive prompts in each of 20 held-out conversations, stripping greetings. The follow-up
prompts were fixed in advance, so a generated answer can leave their presuppositions unsupported.
Exercise families overlap. The website, follow-up and transfer prompts have no exact normalized
match in the E10 training inputs checked by `overlap.py`. The original development prompts do.

For example, in `smooth/site-stages.json` a failed second attempt to load a page elicited a
request for a photo of the damage. The output wires already contained photo, damage, seller and
order. In `thread/site-stages.json` the same exchange now elicits a support escalation. In
`meaning/transfer-stages.json` a skeletal system was described as audio episodes. The corresponding
wires contained those literals before realization. A valid circuit and a successful round trip
preserved the error. Inspect alternative readings before attributing all errors to prediction.

**Separate diagnostic only.** `context_probe.py` put previous user wires in VM session memory and
tried every permitted one-step ctx-find call over current input wires. Both codes were retrievable.
The first name was missing and three corrections yielded the stale value only. See
`context-probe.json`. This is a retrieval upper bound on six selected examples. No model was
taught to choose an action or given the results as input.

## Size and latency

The `smooth` experimental bundle is 40,545,981 bytes including 12,229,580 for the predictor,
21,239,818 for MiniLM, 1,380,040 for decodeNL, 1,106,012 for spaCy features and 4,589,374 for
the optional input vectors. See `smooth/package.json`. In comparison with float32 input vectors,
int8 compression changed the generated result on one website and one transfer prompt and zero
development prompts (`smooth/parity.json`). Do not assume bitwise parity. The main scores use
the float32 smoothing run, except follow-ups, which used the compact package.

On the Spark, generating 41 short replies (355 words) from available SOP circuits with a loaded
compact model took median 68.49 ms and 95th percentile 117.39 ms on three CPU threads. CUDA gave
17.02 ms and 30.09 ms respectively. Loading took 1.611 and 1.794 seconds after imports. Separately
processing a single uncached reader request with startup took about 1.04 seconds. See
`smooth/speed-cpu.json` and `smooth/speed-cuda.json`. The reader is a separate dependency.
The measurements are local Python timings. Browser speed, memory, reader parity and packaging
remain unverified. The checkpoints remain experimental and outside Git.
