[Specifications](../README.md) › DS34

# Chat through VSA points

> "scopul principal e sa invete sa planifice si sa apeleze tooluri, dar intai trebuie sa fie plauzibil ca un chatbot de primeste fire SOP Lang syntax, le face puncte VSA, preice alte pouncte VSA , le decodeaza in circuite si apoi in text."

[UR-55](../UR.md#ur-55-chat-through-points), UR-45, UR-48 and UR-50 through UR-53.
[FS-29](../FS.md#fs-29-dialogue-through-vsa-points), NFS-13 and NFS-15.
[Commands](../../../spark/README.md) and [result files](../../../experiments/e9_text/) for the Spark runs on 2026-12-14.
File names below are relative to that results directory.

For the subsequent assistant experiments see [DS35](DS35-assistant.md).
The [field decoder](#compositional-decoding) is the current default. The earlier closed-set experiments
below retain the original measurements for comparison.

## Review and scope

* E1 through E7 refer to archived M0. The tool model in DS31 and DS32 uses a generic encoder
  (default D = 1,024) and scores legal calls. Its closed candidate sets and short tasks tell us
  little about generating language. The three chat names here refer to analogous strategies for dialogue.
* DS33's WireLM learns a sequence of serialized tokens. Keep it as a control. A lossless token
  round trip tests serialization. Only the native reader can check syntax and literal coverage.
  Neither check establishes meaning or whether the reply answers the question.
* The earlier Spark recipe included domain fine-tuning in the default run. The current order is
  representation, dialogue, then tools. The earlier scale estimates are hypotheses. A preparation
  limit of 20,000 items never established a sufficient training size.
* The trained readers used to depend on per-machine training folders. soplang-nlu commit
  `162d1cf` pins its selected inference ZIPs (rVSS vsa2k2hmm-d22seg-e1, brainVSS v24-ka-c24-slim
  and shared dependencies). Use the release checks before comparing readings. Cached results are
  separated by the release digest or spaCy model name. A changed parser under the same name needs
  a fresh cache and a new dataset version.

## A. Formalization and data

All analysis comes from soplang-nlu. The chat model learns the observed next point without manual
reply labels or a judge. The input parser itself was trained elsewhere. The realization model learns
from automatically paired readings and source text.

| Reader | Seconds including startup, 256 SODA texts | Valid | Matches an accepted core on a different 256 texts |
| --- | ---: | ---: | ---: |
| spacy-direct, en_core_web_lg | 2.183 | 256 | 163 |
| rVSS | 19.467 | 256 | 216 |
| brainVSS | 166.141 | 256 | 209 |

See `readers.json` for the single-worker timing and `quality.json` for 32 evaluation texts from each
of eight webmeet-dataset domains. An alternative valid reading can miss the accepted cores. These
numbers support rVSS for a pilot and spacy-direct for fast provisional data. There is a measurable
quality tradeoff. The latter is the direct spaCy strategy, using the large English model.
In a separate sample of 256 pilot texts, 105 needed review (`disagreements.json`).
[The queue](../../../dataset/review-soda/pending.csv) has no adjudications. For a future cleanup,
reread with brainVSS and rVSS, blind the alternatives for the judge and save a new version.

The [dataset guide](../../../dataset/README.md) gives the split, provenance and 1,000-line CSV
limit. Raw files, large caches and training products stay under `../external-data/wirevm`.
`audit.json` and `native-validation.json` cover 434,465 nonempty readings across both overlapping
versions. Every one passed the native validator and both round trips. Empty readings are retained
and incomplete items excluded from prediction training. A literal less-than sign had been confused
with a control token. A regression test covers this case.

The larger run prepared 20,000 SODA dialogues, 2,000 assistant conversations and 2,000 stories
(`spacy-v1/data.json`). The training partition used 17,739, 1,774 and 1,796 complete items respectively,
3,560,770 whitespace words and 2,558,943 wires. Roles and end markers bring wireVSS to 3,174,647
predicted positions. circuitVSS has 972,289. The 20,000 figure counts source dialogues in one domain.

## B. First experiments with whole-entry lookup

* **wireVSS** predicts one point per wire plus role and boundary points. **searchVSS** uses the same
  trained predictor. In free generation it branches on up to eight first wires, follows greedy paths
  and accepts the first circuit recovered by reading its own realization. It can abstain.
* The original **circuitVSS** pilot predicted one point for all wires of one sentence and chose an
  entire training circuit. That closed-set pilot is archived. In [E19](../../../experiments/e19_circuits/README.md)
  the prediction unit is the **complete assistant reply**. One point binds all wire positions,
  including the boundaries between sentences. Only previous turn points and speaker IDs enter
  prediction. Schema-based unbinding recovers fields, ordered repeated keys and local references.
  A literal inventory supplies value atoms. No stored reply or sentence catalog is used.
* A prediction is a direction in a real vector space. The exact SOP identifier and values come from
  the selected symbolic entry. A nearest neighbor always exists for a nonempty dictionary. Its proximity
  alone does not guarantee relevance. There is no calibrated uncertainty threshold in this pilot.

The implementation in `wirevm/vss.py` uses a multiply-add VSA. A SHA-256-derived seed fixes an
independent pseudorandom bipolar vector per symbol. BIND multiplies corresponding components.
BUNDLE sums and rescales to norm √D. No sign threshold is applied to a bundle. The predictor
takes float32 tensors and uses mixed precision during CUDA training. A 512-component float32 point
takes 2,048 bytes. Weight quantization is independent of this representation.

The initial `spacy-v1` representation encodes the type, key × value, and an additional unbound lexical
value. A string bundles lowercased word atoms. An enum has an atom. A reference stores the signed
difference in wire positions. Renaming IDs leaves the code unchanged. The `linked` variant reads the
version 3 contract from soplang-nlu and stores it in the checkpoint. A role bundles owner type × key
and a domain marker × the declared kinds, enum options and target types. An individual bipolar atom is
its own multiplicative inverse. A mixed role generally is not.

The linked wire adds one normalized bundle of one-hop edges to its local point. Backward links can see
the local target. A forward link keeps its offset and creates an incoming binding when its target
arrives. The source cannot see the future target's contents. Whole circuits can encode both directions.
The incremental decoder checks required slots, multiplicities, types, enum values and compatible targets.
Pending constraints at one address intersect. A stop cannot leave an unresolved target. Full graph and
text validation still belongs to soplang-nlu. `linked/refs.json` checks 175,029 held-out wire vectors
against incremental replay with the true prefix. All matched, including 63,112 forward and 81,516
backward reference occurrences. This checks implementation consistency only.

The original circuit point is the normalized sum of each wire plus its binding to its position.
The predictor has eight causal Transformer blocks of width 512, eight heads and a window of 256 positions.
It contrasts each next direction with 256 sampled positions from the batch. Duplicate negatives are
possible, particularly for repeated boundaries. Window length in words differs by strategy.
The `text` control uses the same network on fixed random token points. All reported dialogue
scores use the reloaded compact model.

### Dimension and field extraction

The initial D matched network width by convenience. The input and output projections now map
D → width → D. Increasing D at fixed width adds (2 × width + 1) parameters per component.
The output projection has rank at most the width before bias and normalization. Enlarging D alone
does not enlarge the internal state. See `aliases.json` for parameter counts from instantiated models.

| D | Parameters with 8 blocks | Wire word | Wire reference | Circuit word | Circuit reference |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 25,876,480 | 8,264 | 5,379 | 160 | 1,562 |
| 1,024 | 26,401,280 | 8,472 | 5,407 | 532 | 2,187 |
| 2,048 | 27,450,880 | 8,482 | 5,408 | 1,255 | 2,920 |
| 4,096 | 29,550,080 | 8,482 | 5,408 | 2,601 | 3,874 |

`dimensions.json` gives the counts for **direct field extraction from exact linked points**.
The test supplies position, type and key. It multiplies by the positional atom for a circuit and by
the role for the requested field. It then scores the result against 23,446 training word atoms or all
other wire positions. A tie fails. The denominators are 8,483 single-word fields and 5,408
single-target keys. The same 192 distinct held-out circuits per length group (1–3, 4–7, 8–15,
16+ wires) are used for each D. This deliberately overrepresents long sentences. Excluded are
553 complex string keys, 53 unknown words and 121 trivial reference sets. Repeated reference
keys are scored separately by exact set given the cardinality, ignoring order.

At 4,096 components for 8–15 wires, word recovery rises from 32.1% to 88.7% on removing the
unbound wire sum while preserving links (`position-only`). With only positional bindings and local
offsets it reaches 99.5% (`position-local`, also changes role encoding). Repeated unbound components
increase interference. The effect depends on how the circuit is composed. These are diagnostics
for designing a compositional decoder. They do not describe the current whole-point lookup.

### Whole-point recovery and actual prediction

`recovery.py` sends **two inputs to the same decoder**. First it sends the exact reference point.
Then it sends the model's next point given the real prompt, speaker and correct preceding wires.
The second test conditions on the true prefix so errors cannot accumulate. Neither test counts the
stop marker. A different plausible reply counts as a miss against this single reference.

The sample is the first sentence of the first reply in 768 held-out SODA conversations (seed 1).
This is a different sample from the stratified field test. The dictionary contains 179,016 distinct
wires and 183,835 circuits from the SODA training partition. It represents 2,423 of 2,640 wire positions
and 414 of 768 circuits in this sample. Coverage sets a hard limit on exact recovery.
The wire decoder retrieves up to 256 local entries and reranks feasible entries after binding their
neighbors in the given prefix. The circuit decoder scores all complete dictionary entries.

| Run directory, see recovery.json | Exact wire from true point / 2,423 | From prediction / 2,423 | Exact circuit from true point / 414 | From prediction / 414 |
| --- | ---: | ---: | ---: | ---: |
| linked, D = 512 | 2,222 | 173 | 414 | 16 |
| linked-2048 | 2,215 | 310 | 414 | 15 |
| ordered, D = 512 | 2,423 | 195 | 414 | 15 |

All 201 and 208 wire misses on true points gave numerically indistinguishable alternatives under
`numpy.allclose`. The representation collapses case and the order of words and slots. In `aliases.json`
5,205 groups in the dictionary contain different entries with the same commutative signature.
Of the 2,423 known wire occurrences, 1,133 have such alternatives and for 1,095 the difference is
case alone. A tie can be resolved correctly by chance. A bigger vector cannot restore a discarded
distinction. The `ordered` run keeps the previous signal and adds 0.35 times a binding of slot
index, role and exact value. For a string the exact component represents the complete case-sensitive
literal. The coefficient is an experimental choice. Relative offsets remain invariant to ID renaming.
At D = 512 the ordered code recovered every known wire on this sample, with all wires correct for
584 sentences given the true points. The remaining 217 wire occurrences have no dictionary entry.
This was the last closed-set control. Its generation quality still requires work.

Across the full SODA test partition (`linked/refs.json`), the dictionary has all individual wires
for 20,063 of 30,463 sentences and the whole circuit for 11,634. The 24-wire generation cap also
excludes 47 sentences. Adding new lexical values, names or reference patterns will require composition
or a copy mechanism from the prompt and working memory.

## C. Realizing and evaluating a reply

**decodeNL** is a separate GRU-based model. It ranks literal occurrences, copies each once and predicts
the gaps between them. It has a feature vocabulary. The VSA predictor has no learned word lookup
table. The system still needs a mapping between symbols and points. `spacy-v1/decodeNL.json` reports
186,085 aligned training examples and 1,191 unaligned exclusions. On 19,055 distinct held-out
sentences excluding training overlap, 14,296 matched the text exactly and all retained the literal
multiset. Of 18,974 alignable cases, 17,168 had the right order versus 10,077 following raw wire order.

**Four-way test.** Each candidate is the correct first reply once and a distractor three times.
First replies are unique and excluded if seen as a complete training turn. Score the mean cosine
of successive predictions against the supplied reply points and subtract the score with no prompt.
The number of random-choice successes expected is 394 out of 1,576. searchVSS filters these same
choices by the round trip through decodeNL and the reader. Of 3,040 distinct candidate circuits,
2,857 survived. This test measures ranking with supplied continuations. It gives no measure of free
generation. Each row is one epoch and one seed. See `wireVSS.json`, `circuitVSS.json` and `search.json`
under the corresponding directory.

| Run | wireVSS | circuitVSS | searchVSS |
| --- | ---: | ---: | ---: |
| spacy-v1, offsets | 555 | 512 | 553 |
| linked | 529 | 483 | 522 |
| linked-2048 | 525 | 515 | 516 |
| ordered | 554 | 503 | 543 |

The token point control obtained 650 (`spacy-v1/text.json`). TF-IDF on the literal words obtained
802 (`controls.json`). This metric rewards lexical overlap. Use hard negatives as well as free replies
before interpreting gains. Changing from offsets to linked changes both role encoding and neighbors.
The ranking differences cannot be attributed to either one in isolation.

The smaller rVSS pilot (`vss.json`, `search.json`, `tokens.json`, `controls.json`) scored 49, 44
and 50 of 160 for wireVSS, circuitVSS and searchVSS. The text point control got 49, the smaller
serialized WireLM got 38 and TF-IDF got 82. That run used three epochs, different data and a different
reader. It cannot establish a reader effect.

**Generation.** The six two-turn probes in `free.py` give the model its own previous output.
The model proposes one sentence. The reader separately reports native validity and equality
after reading back the realized text. An abstention counts as a miss. The JSON examples in
`free-*.json` include prompts and actual replies. For example in `spacy-v1/free-circuitVSS.json`,
after “My name is Mira.” the question “What is my name?” received “Well, maybe it was a cheap candle.”
Both syntax checks passed. This fails the dialogue requirement.

Counts out of 12 prompts per strategy, in the order **finished / valid / same on readback**.

| Run | wireVSS | circuitVSS | searchVSS |
| --- | ---: | ---: | ---: |
| spacy-v1 | 9 / 5 / 1 | 12 / 12 / 12 | 2 / 2 / 2 |
| linked | 6 / 0 / 0 | 12 / 12 / 12 | 0 / 0 / 0 |
| linked-2048 | 12 / 3 / 0 | 12 / 12 / 12 | 0 / 0 / 0 |
| ordered | 5 / 1 / 0 | 12 / 12 / 12 | 0 / 0 / 0 |

## Earlier distribution and plan

The earlier prototype uses rowwise int8 matrices and FP16 for remaining floating-point weights.
decodeNL uses FP16. `dictionary.zip` contains the shared symbolic entries and source attribution.
Points are rebuilt at load time. The two `ordered/package-*.json` files record sizes and SHA-256.
The wire/search bundle is 35,292,983 bytes and the circuit bundle 35,597,775 bytes, excluding the
reader and Python runtime. A dense float32 table with 179,016 rows at D = 2,048 alone requires about
1.37 GiB at runtime. Small distribution size does not ensure browser feasibility. Prototype weights stay
outside Git. Pin a complete compact bundle at a successful milestone.

1. Preserve the exact-point checks. Test compositional decoding with an explicit stop and copying
   from the prompt. Compare position-only circuits against the current bundle and measure performance
   on held-out names, target types and longer sentences. Report coverage and abstentions.
2. Freeze a separate multi-turn evaluation before scaling. Include greetings, useful clarifications,
   changed constraints, retaining names and acknowledging unknowns. Compare against the text and
   lexical controls on the same prompts with independent blind review. The present probes are
   development diagnostics. There is no evidence yet for GPT-3-level chat.
3. Stream training batches and bound caches before moving to 30M, 100M and 300M training words.
   Balance domains and repeat seeds. `spacy-v1/scale.json` counts 430,563,045 raw whitespace words
   across pinned SODA and assistant files before filtering. Its time projections extrapolate the
   small offset run linearly. They omit decoder fitting, evaluation, I/O changes and memory limits.
4. Once unscripted chat is useful, prepare a JavaScript port with parity tests and replace the
   previous demo attempts. Teach tool selection and plans with session and external KB references,
   keeping dialogue replay and regression tests.

## Compositional decoding

[Reproduction commands](../../../spark/README.md#current-default) and [field run reports](../../../experiments/e9_text/fields/).
The new default builds each wire from its parts. A model archive with architecture `vss-fields-v1` must
use `Compose`. The older whole-entry decoder rejects it. The training procedure and split are unchanged,
and the new representation requires new predictor weights.

### How repeated slots work

In `wirevm/fields.py`, let ⊙ mean coordinatewise multiplication and U rescale a sum to norm √D.
For slot i, the tag is position(i) ⊙ owner type ⊙ key ⊙ declared domain. All factors are bipolar.
The local wire point is

```
U(type + arity + Σᵢ (tagᵢ + tagᵢ ⊙ valueᵢ))
```

The position is the slot's index in the wire, including other keys in between. Two occurrences of
the same key have different tags, even when their values are identical. The count and order survive
the commutative sum because each value is bound before summation. The value is an exact literal,
enum or signed relative wire address. A separate neighbor bundle has weight 0.35, with the same
causal rule for forward references as before. The owner, domain and multiplicity constraints come
from the actual schema. Weight and dimensions are experimental choices.

`wirevm/compose.py` infers type and arity, unbinds the slot position to select each permitted key,
then multiplies by its tag and scores permitted values. The decoder respects required keys, `many`,
known target types and pending constraints. Each output uses fresh IDs. A circuit includes a length
atom plus position-bound linked wire points. A second pass subtracts the estimated contributions
of the other wires and retains the proposal with higher cosine to the original point. This directly
addresses interference among positions. The limits are 24 wires and 32 slots per wire.

No complete wire or circuit is stored in this decoder. It enumerates 58,580 exact string values from
the eligible training items across all three domains. A value can be a multiword literal. A literal
from a user turn can be added for the duration of that conversation. A string absent from both
sources cannot be recovered by inverting a hash. Unit tests cover a new multiword name, interleaved
keys, identical literals, repeated forward references and order. The free probe stores the user's
literal atoms per session and clears them between sessions.

### Recovering unseen combinations

`novelty.py` scores membership after canonicalizing IDs to relative offsets. It compares the same
768 held-out first replies as before with all complete training items in all three domains. Adding
assistant and story data reduced the number of unseen wire occurrences from 217 to 201.
These membership flags affect only scoring. The model receives no target length, key or type.

| Exact input, see compose-*.json | Wires / 2,640 | New wires / 201 | Repeated groups / 323 | New circuits / 354 |
| --- | ---: | ---: | ---: | ---: |
| wireVSS, D = 2,048, decoded prefix | 2,591 | 152 | 322 | — |
| circuitVSS, D = 4,096, first pass | 2,555 | 137 | 310 | 290 |
| circuitVSS, second pass | 2,591 | 152 | 322 | 306 |

All 49 remaining wire failures involved unavailable literals. The 322 available groups were exactly
recovered, including all 91 reference groups. A group is one repeated key in one wire. A match requires
the entire ordered list of typed values with duplicates. The second pass recovered 720 of 768
circuits exactly. These are representation tests on real held-out readings. Exact next-point
prediction remains weak. With the correct preceding wires, wireVSS recovered 315 of 2,640 reference
wires and 27 of 323 repeated groups from predicted points, with 234 premature stop preferences
scored separately. circuitVSS recovered 21 of 323 repeated groups and zero complete reference
circuits. Neither predictor exactly matched any of the 201 new wire occurrences. Many continuations
are possible. This metric alone does not establish conversational quality.

`repeat-*.json` stresses repetitions beyond first replies. We selected three disjoint strata of distinct
held-out SODA readings, up to 256 sentences with pairs, 256 with longer lists, and all 97 with at least
one duplicate value. Three exceeded 24 wires. Of 1,073 repeated groups in the remaining 606 sentences,
wireVSS recovered 1,069 and circuitVSS 1,067. Both recovered the count for every group and the ordered
addresses in all 316 reference groups. Of 95 groups with identical repeated values, 94 and 93 matched
respectively. No target strings were supplied here. The two tests can overlap and should be reported
separately.

### Prediction and distribution

The one-epoch, one-seed four-choice scores are 506 (wireVSS), 459 (circuitVSS) and 498 (searchVSS)
of 1,576. See `wireVSS.json`, `circuitVSS.json` and `search.json`. In the 12 free prompts, wireVSS
finished 9 sentences. Eight passed native validation and zero survived the round trip. circuitVSS
finished 12 with zero valid. searchVSS tried up to eight first-wire alternatives, changing a field
value before continuing greedily. It accepted one answer. That reply, “Benzene.”, illustrates why
a successful round trip is insufficient. `generated.json` checks outputs generated from the unpacked
ZIPs against training membership. Six distinct new wires occurred in valid wireVSS outputs.
The current prediction and search objectives still fail the free chat requirement.

Each distribution includes one predictor, decodeNL, SHA-256 checksums and `literals.zip`
(265,768 bytes). See `package-*.json`. The wire/search package takes 29,667,392 bytes, the circuit
package 32,038,696 bytes. The reader is separate. The runtime currently expands literal atoms to a
dense matrix. Test memory and loading time before considering a browser port. The next prediction
experiment should measure type, number of fields, stop decisions, references and lexical choice
separately and compare their errors against the representation tests.

### Sensitivity to interference

`interference.json` uses the same 323 repeated groups and the true prefix. At each dimension we
project a seeded Gaussian vector onto the orthogonal complement of the correct wire point, normalize
it, and mix the two to achieve the specified cosine. The decoder sees only the perturbed point and
prefix. The maximum possible score here is 322 because one group has an unavailable literal.

| Wire dimension | Cosine 1.0 | 0.9 | 0.7 | 0.5 |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 301 | 278 | 183 | 75 |
| 1,024 | 322 | 322 | 303 | 187 |
| 2,048 | 322 | 322 | 322 | 297 |
| 4,096 | 322 | 322 | 322 | 322 |

This tests tolerance to unstructured noise with one draw per wire. A wrong predicted type, offset,
slot count or value can cause structured errors even at high cosine. Only the actual predictor test
can estimate those errors.
