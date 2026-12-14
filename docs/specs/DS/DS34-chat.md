[Specifications](../README.md) › DS34

# Chat through VSA points

> "scopul principal e sa invete sa planifice si sa apeleze tooluri, dar intai trebuie sa fie plauzibil ca un chatbot de primeste fire SOP Lang syntax, le face puncte VSA, preice alte pouncte VSA , le decodeaza in circuite si apoi in text."

[UR-55](../UR.md#ur-55-chat-through-points), UR-45, UR-48 and UR-50 through UR-53.
[FS-29](../FS.md#fs-29-dialogue-through-vsa-points), NFS-13 and NFS-15.
[Commands](../../../spark/README.md) and [result files](../../../experiments/e9_text/) for the Spark runs on 2026-12-14.
File names below are relative to that results directory.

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

## B. What a point denotes

* **wireVSS** predicts one point per wire plus role and boundary points. **searchVSS** uses the same
  trained predictor. In free generation it branches on up to eight first wires, follows greedy paths
  and accepts the first circuit recovered by reading its own realization. It can abstain.
* **circuitVSS** predicts one point for all wires of one sentence. Its present decoder chooses an
  entire training circuit. It has no way to synthesize a new sentence circuit from its fields.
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
This is the default in `spark/run.sh`. Its generation quality still requires work.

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

## Distribution and next decisions

The Python release candidate uses rowwise int8 matrices and FP16 for remaining floating-point weights.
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
