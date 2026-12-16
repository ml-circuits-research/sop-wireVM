# E71 · Does the brainVSS text star retrieve supporting evidence?

We compared five ways to find neighbors for the frozen toolVSS tasks, with E70 scores as a historical reference.<br>
The bound star ranks the right statement first on 91 of 192 identical-property requests and yields 126 of 225 correct intent actions.<br>
Both candidates stay frozen. No neural training, external encoder, new response tool or browser change.

[Protocol before scoring](protocol.md) · [Construction calibration](calibration.json) · [E70](../e70_semantics/README.md) · [20 disagreements](examples.md) · [Commands](reproduce.md) · [Independent rescore](audit.json) · [Data and paired results](https://github.com/ml-circuits-research/sop-llm-dataset/tree/640d864c/dataset/toolVSS)

## What is being compared

The **owner's question** is whether the brainVSS text star finds suitable neighbors with fewer false matches. This measures the task components in isolation. No chatbot is judged on these panels. Each arm retains the same tool arguments, original readings, owner extraction, policy weights and voting rule. Only the extra similarity computation reads text with brainVSS. All published scores count unavailable cases in the denominator.

**A has a different meaning in each task.** There is no single baseline model.

| Task | Reference A | Decision kept fixed |
|---|---|---|
| Session and missing fact | E66 on E63. The memory tool looks up the exact property name for the requested owner. | Retrieve one statement. Break ties toward the newest. Accept only above or at the shared cutoff. Both answers need the correct value, speaker, field, turn and clause. |
| E60 action | Sparse weighted cosine on words, syntactic roles, links and adjacent pairs | Retrieve three positive neighbors from 15,067 training requests. Square the similarities to vote. Retain confidence 0.27 and all execution checks. |
| E54 expectation | The existing event table uses its original key, then object class, verb and affect backoffs | B–E retrieve one of the 114,994 supported normalized construction heads. Return the same five literal consequences for its key. No score floor. |
| E45 contrast | A word frequency cosine defined here because E45 had no production lexical matcher | Compare a pair at the same cutoff as memory. Test true passives as well as four kinds of errors. |

**B** calls the [native E7 compiler](https://github.com/ml-circuits-research/soplang-nlu/blob/162d1cf3/strategies/brainvss/e7/sstar.py). One input is one message, with 1,024 complex phasors, exact positions, word identity and trigrams bound under types and keys. The packaged brainVSS reader uses its fast greedy mode (beam 1). **C** averages B's cosine with a second tree using the reader's per-token kind vectors and smooth positions. We reconstructed that track with the exported E1 reader inputs. This extra adapter computes no new learned features. **D** sums word stars with repetitions and drops the bindings. **E** averages B with an additional tree whose word points use the distribution of adjacent words. It keeps the identity track and uses the original word star for missing entries.

[Construction inventory](corpus.json) covers SODA 0–119, 15,411,179 archived sentences, 127,257,106 tokens. [E's table](context.json) uses the upstream dist script's position-aware counts at offsets ±1 and ±2, smoothed positive pointwise mutual information and 128-dimensional truncated SVD. For each of 44,391 words the second point is the phase of a fixed Gaussian projection. It is the same for every sense of that word. The sentence structure supplies the context. No test responses entered the table. This is a test of sentence retrieval and does not measure word sense disambiguation across long documents.

## What went wrong in memory

A complete question and a supporting statement usually have different structures. For example, “my doctor” is the subject at the start of “My doctor is Clara.” and the complement at the end of “Do you recall my doctor?” BrainVSS preserves those differences. A plain cosine has no learned map between the two uses.

- **Before retrieval**, only 384 of the 1,536 questions pass the original claim and request extraction with both facts of the correct owner. The 768 inverted-statement questions lose their fact. Two of four question patterns also lose their request. These gates are unchanged from E70.
- **Before rejection**, the bound star B ranks the right field first on 91/192 eligible questions using the same noun. On renamed fields it wins 108/192. The lexical reference has no match for either statement on the renamed questions. Its 96/192 first places on those questions are ties broken by recency and all are rejected.
- **At acceptance**, a common numerical threshold of 0.339 was fixed in commit 1cde7f40. It maximizes pooled balanced accuracy on 4,776 training pairs from 398 statements and 24 questions about four E38 fields, with ties toward stricter rejection. The score distributions differ. B, C and E already rejected every positive training pair at that cutoff. None answers even when the only eligible fact is correct. D passes 288 valid sources and incorrectly returns 192 unrelated ones. E70's MiniLM always took the closest available fact. Its 384 unsupported returns alone cannot tell us how it would perform with a rejection rule.
- **After scoring**, [localization](localization.json) checked B against a fresh native compiler on all 768 distinct memory texts. Maximum component error was zero. The nominal subtree for an unchanged property is identical in all 192 eligible comparisons. It wins all 192 when located using the benchmark label. On a renamed property it wins only 92/192. With isolated words, 23 of 24 alias-to-field contrasts have full SODA coverage. The raw distributional vector favors the intended noun over the competitor in 18 of 23. “lessor” is absent. This is a small, label-assisted inspection without a new retrieval arm. Broader terms such as “sibling” need not be interchangeable with “brother”.

A different question for a future experiment is whether a small model can learn **which statement answers a question**. It could use the roles and the relevant fragments directly, with wrong-owner, wrong-field, negated and missing-source examples. E71 has no such training objective and cannot settle that question.

## How to read the uncertainty

The panels were frozen in earlier experiments. Percentile intervals use 20,000 paired bootstrap draws, preserving both owners in each session and all variants of each E45 world group. E60 resamples individual requests within each endpoint. E54 resamples conversations. Alternative groupings by field and normalized event head appear in the metric files. The intervals describe these fixed panels with a fixed cutoff. They exclude threshold selection variance and have no adjustment for multiple comparisons.

## Intents, events and equivalence

The E60 execution path is unchanged. The lexical reference has 194 correct actions. B and E each have 126. The difference for B is −30.22 percentage points with a paired 95% interval of [−36.89, −23.56]. The 0.339 memory cutoff is absent from this test. The original E60 confidence gate was fitted to sparse scores and need not suit a different score distribution. Of the 15,067 indexed requests and 5,468 originally readable test requests, greedy brainVSS loses 46 index entries and 19 queries. Eight additional original reader misses remain in the denominator in every arm.

E54 retrieves five normalized literal outcomes. The best overall count among A–E is D at 21,244/193,346 versus 20,018 for A. Only 1,308 cases have a normalized event description absent from construction. These are unseen strings, with no independent paraphrase labels. Every variant scores below A on that subset. Intervals for B and E on it include zero. B, C and E lack a parse for 588 construction entries and 487 distinct queries, amounting to 996 missed uses across conversations.

The [scoring audit](audit.json) also splits by availability in the supported index. B gains 1,155 hits for event texts absent from the supported index and loses 101 elsewhere. D gains 1,225 there and one elsewhere. This split includes seen construction events whose own keys lack support. It differs from unseen wording. The nearest neighbor often supplies a frequent outcome by coincidence. For example, “personx moves to new house” retrieves “personx moves to hug persony” and gets credit for “excited”. The [twenty sampled disagreements](examples.md) show both helpful and unrelated matches. The 384 removed-source cases yield no A/B disagreements because both arms refrain from citing a session value.

E45 reveals a different failure. B rejects all negations and most role reversals. It accepts 997 of 1,000 changes of actor and rejects every true passive. Even without a threshold, none of the methods ranks the true passive strictly above all four mistakes in any world. This concerns a direct comparison of two messages. The original symbolic E45 verifier remains separate.

**Decision remains with the owner.** Keep exact owner and field lookup, the sparse intent policy and the existing event keys in place pending review. These results provide no evidence for replacing the common path with a single message cosine. We made no change to E66 on E63 or the public E29 demo.

## Counts

The denominator appears beside each endpoint. A downward arrow marks errors. The last column is historical. MiniLM used forced retrieval in memory and had no E45 run. A dash denotes an unmeasured endpoint.

| Endpoint | A | B | C | D | E | E70 MiniLM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Sessions with both answers and sources](recall.json) / 768 | 96 | 0 | 0 | 113 | 0 | 183 |
| [Ordinary, same field](recall.json) / 192 | 96 | 0 | 0 | 96 | 0 | 96 |
| [Ordinary, renamed field](recall.json) / 192 | 0 | 0 | 0 | 17 | 0 | 87 |
| [Inverted, same field](recall.json) / 192 | 0 | 0 | 0 | 0 | 0 | 0 |
| [Inverted, renamed field](recall.json) / 192 | 0 | 0 | 0 | 0 | 0 | 0 |
| [All renamed](recall.json) / 384 | 0 | 0 | 0 | 17 | 0 | 87 |
| [All inverted](recall.json) / 384 | 0 | 0 | 0 | 0 | 0 | 0 |
| [Wrong session citations ↓](recall.json) / 1,536 | 0 | 0 | 0 | 40 | 0 | 12 |
| [Single valid source answered](recall.json) / 384 | 192 | 0 | 0 | 288 | 0 | 384 |
| [Single unrelated source cited ↓](recall.json) / 384 | 0 | 0 | 0 | 192 | 0 | 384 |
| [Correct action](actions.json) / 225 | 194 | 126 | 125 | 177 | 126 | 207 |
| [False activation ↓](actions.json) / 5,251 | 127 | 135 | 156 | 146 | 139 | 145 |
| [Top-five consequence](events.json) / 193,346 | 20,018 | 21,072 | 20,934 | 21,244 | 21,130 | 21,618 |
| [Seen wording](events.json) / 192,038 | 19,845 | 20,914 | 20,782 | 21,098 | 20,971 | 21,469 |
| [Unseen wording](events.json) / 1,308 | 173 | 158 | 152 | 146 | 159 | 149 |
| [False equivalence ↓](traps.json) / 4,000 | 4,000 | 2,015 | 3,644 | 4,000 | 2,755 | — |
| [Reversed roles ↓](traps.json) / 1,000 | 1,000 | 66 | 958 | 1,000 | 804 | — |
| [Different actor ↓](traps.json) / 1,000 | 1,000 | 997 | 1,000 | 1,000 | 999 | — |
| [Different verb ↓](traps.json) / 1,000 | 1,000 | 952 | 1,000 | 1,000 | 952 | — |
| [Negated ↓](traps.json) / 1,000 | 1,000 | 0 | 686 | 1,000 | 0 | — |
| [Passive accepted](traps.json) / 1,000 | 1,000 | 0 | 0 | 1,000 | 0 | — |
| [Passive outranks every error](traps.json) / 1,000 | 0 | 0 | 0 | 0 | 0 | — |
| [Before cutoff, same field first](recall.json) / 192 | 192 | 91 | 91 | 192 | 95 | — |
| [Before cutoff, renamed field first](recall.json) / 192 | 96 | 108 | 99 | 101 | 104 | — |

## Paired changes from A in percentage points

Each cell gives the difference and the 95% bootstrap interval. A positive difference on an error row means more failures. The linked files also contain marginal rates, bounds, discordant pairs and the number of clusters.

| Endpoint | B − A | C − A | D − A | E − A |
| --- | ---: | ---: | ---: | ---: |
| [Sessions with both answers and sources](recall.json) / 768 | -12.50 [-14.84, -10.16] | -12.50 [-14.84, -10.16] | +2.21 [+1.17, +3.26] | -12.50 [-14.84, -10.16] |
| [Ordinary, same field](recall.json) / 192 | -50.00 [-57.29, -43.23] | -50.00 [-57.29, -43.23] | +0.00 [+0.00, +0.00] | -50.00 [-57.29, -43.23] |
| [Ordinary, renamed field](recall.json) / 192 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +8.85 [+5.21, +13.02] | +0.00 [+0.00, +0.00] |
| [Inverted, same field](recall.json) / 192 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| [Inverted, renamed field](recall.json) / 192 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| [All renamed](recall.json) / 384 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +4.43 [+2.60, +6.51] | +0.00 [+0.00, +0.00] |
| [All inverted](recall.json) / 384 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| [Wrong session citations ↓](recall.json) / 1,536 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +2.60 [+1.69, +3.65] | +0.00 [+0.00, +0.00] |
| [Single valid source answered](recall.json) / 384 | -50.00 [-56.77, -42.71] | -50.00 [-56.77, -42.71] | +25.00 [+19.27, +31.25] | -50.00 [-56.77, -42.71] |
| [Single unrelated source cited ↓](recall.json) / 384 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +50.00 [+42.71, +56.77] | +0.00 [+0.00, +0.00] |
| [Correct action](actions.json) / 225 | -30.22 [-36.89, -23.56] | -30.67 [-37.33, -24.00] | -7.56 [-12.44, -2.67] | -30.22 [-36.89, -23.56] |
| [False activation ↓](actions.json) / 5,251 | +0.15 [-0.06, +0.36] | +0.55 [+0.29, +0.84] | +0.36 [+0.11, +0.61] | +0.23 [+0.02, +0.46] |
| [Top-five consequence](events.json) / 193,346 | +0.55 [+0.51, +0.58] | +0.47 [+0.44, +0.51] | +0.63 [+0.60, +0.67] | +0.58 [+0.54, +0.61] |
| [Seen wording](events.json) / 192,038 | +0.56 [+0.52, +0.59] | +0.49 [+0.45, +0.52] | +0.65 [+0.62, +0.69] | +0.59 [+0.55, +0.62] |
| [Unseen wording](events.json) / 1,308 | -1.15 [-2.37, +0.08] | -1.61 [-2.98, -0.23] | -2.06 [-3.44, -0.76] | -1.07 [-2.22, +0.08] |
| [False equivalence ↓](traps.json) / 4,000 | -49.62 [-50.15, -49.12] | -8.90 [-10.03, -7.80] | +0.00 [+0.00, +0.00] | -31.12 [-31.93, -30.35] |
| [Reversed roles ↓](traps.json) / 1,000 | -93.40 [-94.80, -91.80] | -4.20 [-5.40, -3.00] | +0.00 [+0.00, +0.00] | -19.60 [-22.00, -17.20] |
| [Different actor ↓](traps.json) / 1,000 | -0.30 [-0.70, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -0.10 [-0.30, +0.00] |
| [Different verb ↓](traps.json) / 1,000 | -4.80 [-6.10, -3.50] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -4.80 [-6.10, -3.50] |
| [Negated ↓](traps.json) / 1,000 | -100.00 [-100.00, -100.00] | -31.40 [-35.40, -27.50] | +0.00 [+0.00, +0.00] | -100.00 [-100.00, -100.00] |
| [Passive accepted](traps.json) / 1,000 | -100.00 [-100.00, -100.00] | -100.00 [-100.00, -100.00] | +0.00 [+0.00, +0.00] | -100.00 [-100.00, -100.00] |
| [Passive outranks every error](traps.json) / 1,000 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| [Before cutoff, same field first](recall.json) / 192 | -52.60 [-59.90, -45.31] | -52.60 [-58.85, -46.35] | +0.00 [+0.00, +0.00] | -50.52 [-57.29, -43.75] |
| [Before cutoff, renamed field first](recall.json) / 192 | +6.25 [-0.52, +13.02] | +1.56 [-5.73, +8.85] | +2.60 [-5.73, +10.94] | +4.17 [-3.65, +11.98] |

## Size and latency

Median warmed CPU milliseconds per input. The two vector columns exclude lookup. The intent lookup uses one query at a time. Sizes are decimal MB. A has a variable number of sparse features, so point size is the median.

| Arm | Extra zip MB, shared / separate | Bytes per point | Extra ms with existing read | ms for standalone vector | Intent lookup ms | E60 index MB | E54 dense index MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.00 / 0.00 | 180 | 0.016 | 0.016 | 0.191 | 1.63 | none |
| B | 0.00 / 43.68 | 8,192 | 0.344 | 95.420 | 3.545 | 123.43 | 942.03 |
| C | 0.00 / 43.68 | 16,384 | 0.489 | 95.541 | 7.345 | 246.86 | 1884.06 |
| D | 0.00 / 0.00 | 8,192 | 0.028 | 0.038 | 3.571 | 123.43 | 942.03 |
| E | 10.73 / 54.41 | 16,384 | 0.509 | 95.541 | 7.337 | 246.86 | 1884.06 |

Measured on aarch64, CPU [9], one thread, 32 warmups and 1,000 readable E60 training prompts. The extra reader alone took 95.014 ms median. 2 prompts had no valid greedy brainVSS tree. We keep failed reads in the timing and skip unavailable points in the scan. [Full means, medians, p95 and bytes](latency.json).

The zip columns cover additional weights and word tables. They assume the existing soplang-nlu installation already provides its shared assets. A fresh installation also has a shared zip and station data totaling 6.39 MB. The figures exclude application code, the Python and JS runtimes, existing toolVSS checkpoints and the common E54 table. E adds the compressed SODA table. Dense index sizes are resident FP32 arrays before filtering missing entries. The A intent index includes all of the E60 intent arrays.

A extracts sparse features from the circuits that the policy already requires. No extra brainVSS call is needed. D can read the words directly. B, C and E use the same greedy parse. Incremental time assumes the circuit and per-token kind state are available in the reader process, including the cost of converting the circuit to a tree. The current JS API would need to expose that state for C. Standalone timing adds the actual paired brainVSS read to each sample, including reader IPC. It omits the measurement adapter’s disk writes and duplicate replay of kinds. Fetch and scan costs for the dense index are separate from the size of the reader. No browser speed is inferred.
