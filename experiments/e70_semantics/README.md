# E70 · Semantic retrieval inside toolVSS

We replaced neighbor lookup with a frozen 8-bit MiniLM encoder in three matched experiments.<br>
Memory gained 87 sessions and intents gained 13 requests with 18 more false activations. Events gained 1,600 hits overall and lost 24 on unseen wording.<br>
Keep both candidates unchanged. The [source-removal check](#memory-when-the-fact-is-missing) found 384 unsupported memory replies with vector retrieval.

[Protocol frozen before execution](protocol.md) · [Memory panel digest](frozen.json) · [Paired records](https://github.com/ml-circuits-research/sop-llm-dataset/tree/c700e871529762696e6c7f6de1c0bb42b4f1e290/dataset/toolVSS) · [Trace audit](audit.json)

The owner requested three retrieval comparisons after E54 stopped. No policy fitting or output generation by MiniLM. Its only interface returns a normalized point or a ranking. The original tool contracts, session ownership, extraction, rules, policy weights and decodeNL stay in place. These are diagnostic tests on fixed tasks. No chatbot preference or fluency test was run.

| Endpoint | Original, % [95% interval] | Vector, % [95% interval] | Difference in points [95% interval] |
|---|---:|---:|---:|
| Both owners correct, 768 sessions | 12.50 [10.16, 14.84] | 23.83 [20.83, 26.82] | +11.33 [9.11, 13.54] |
| Correct final action, 225 requests | 86.22 [81.78, 90.67] | 92.00 [88.44, 95.56] | +5.78 [0.89, 10.67] |
| False activation, 5,251 distractors, lower is better | 2.42 [2.02, 2.84] | 2.76 [2.32, 3.22] | +0.34 [0.08, 0.61] |
| Literal consequence in first five, 193,346 conversations | 10.35 [10.22, 10.49] | 11.18 [11.04, 11.32] | +0.83 [0.79, 0.87] |
| Unseen normalized heads, 1,308 conversations | 13.23 [11.39, 15.06] | 11.39 [9.71, 13.15] | −1.83 [−3.44, −0.15] |

Intervals use 20,000 paired percentile bootstrap samples on the units in the table. Comparisons are marginal with no multiple-testing adjustment. The same question forms, nouns and events recur. Resampling field pairs instead gives [+9.77, +12.50] for memory. Grouping all identical normalized event heads gives [+0.78, +0.87] overall and [−3.49, −0.15] on unseen heads. These are conditional on the selected forms, model and corpus.

## 1. [Memory](memory.json)

[New sessions](https://github.com/ml-circuits-research/sop-llm-dataset/tree/d6bc150baab1e92ba9b7c8ce6674276c723faaef/dataset/toolVSS/semantic-memory-v1) were frozen in code commit 4ef31af4 before any reading or inference. The earlier 160 diagnostic sessions were excluded. This is a constructed challenge with 24 property pairs, four question templates, two wordings of each property, two statement structures and counterbalanced value assignments. Some alternate nouns are broader than the original one, such as “sibling” for “brother”. The test does not establish how often such requests occur in real chat.

Each user states two attributes for each owner. Separate copies of the resulting history are queried. A session succeeds only when **both** values and original turn, clause, owner and field are correct. The new comparison matches full questions to full statements with the same requested owner. The existing request and claim tools remain mandatory. All 1,536 questions were readable. Only 384 had both the expected extracted claim and a request for the correct owner. Inverted declarations failed extraction, and “What is the name of my …?” and “Can you tell me who my … is?” did not produce the expected query.

| Both owners with source | Original | Vector |
|---|---:|---:|
| Ordinary assertion, same noun | 96/192 | 96/192 |
| Ordinary assertion, alternate noun | 0/192 | 87/192 |
| Inverted assertion, either noun | 0/384 | 0/384 |
| All sessions | 96/768 | 183/768 |

For “My doctor is Clara.” and “Do you recall my physician?” the vector branch returned “Clara.” from the correct clause. On “Do you recall my lessor?” it returned the doctor's name instead of the landlord's. There were 12 wrong memory citations in the vector arm and none in the original arm. The other nonmatching evidence items were persona replies (394 original, 354 vector). Every query has an answer somewhere in the history. The panel cannot measure abstention for missing facts.

### Memory when the fact is missing

[Diagnostic fixed before replay](memory-control.md) · [Results](memory-control.json) · [Paired traces](https://github.com/ml-circuits-research/sop-llm-dataset/tree/db52044f2f137337886f8dc295b5ef66581d4d24/dataset/toolVSS/semantic-source-controls-v1) · [Replay](memory_control.py) · [Offline verifier](verify_memory_control.py)

After E70 we replayed the two existing methods without changing any weights, matching rules or thresholds. The diagnostic uses the same 1,536 questions in 768 constructed sessions. For each question we retained both statements about the other person. For the requested person we kept either the relevant statement or the competing statement. Each history was rebuilt from scratch. All full-history texts and evidence IDs matched the published predictions. The paired intervals resample whole sessions 20,000 times. This diagnostic is separate from the original positive comparison.

| Check | Original | Vector | Difference in points [95% interval] |
|---|---:|---:|---:|
| Correct value and source, original history | 192/1,536 | 372/1,536 | +11.72 [9.51, 14.06] |
| Correct value and source, competitor removed | 192/1,536 | 384/1,536 | +12.50 [10.29, 14.84] |
| Unrelated memory value returned, source removed, lower is better | 0/1,536 | 384/1,536 | +25.00 [22.01, 28.13] |
| Both owners pass all three conditions | 96/768 | 0/768 | −12.50 [−14.84, −10.16] |

Of 1,536 questions, 384 had an extracted query for the correct owner and two extracted claims for that owner in the full history. **All 384** returned the competing value on the vector path once the correct statement was removed. The other 1,152 examples dilute this failure rate because the necessary extraction was missing. No extrapolation to ordinary conversations is justified. A constant outcome within this subset gives a degenerate bootstrap distribution.

For session `0-0-0-1-0`, the user says “My singer is Olivia.”, “Your doctor is David.”, “Your singer is Peter.” and “My doctor is Clara.”. The question is “Do you recall my doctor?”. With the complete history both methods answer “Clara.”. Removing the last statement leaves “Olivia.” on the vector path, with a real reference to the singer, and “I do not have feelings.” on the original path.

[closest_field](../../wirevm/tools/semantic.py) always chooses the top positive statement for the right owner if one exists. With a single surviving candidate the similarity score cannot affect the choice. This experiment exposes the missing decision about whether a match exists. It cannot distinguish the quality of different encoders in that one-candidate case. The session-level negative check only excludes an empty answer, a memory citation or the return of a stored value. On missing facts the original policy selected 484 persona replies, including 200 “I do not have feelings.”. Avoiding a false citation alone does not establish a reasonable reply. There were zero empty outputs on either path.

## 2. [E60 intents](intents.json)

The replay matched E60 exactly. We retained all eight unread inputs and all 15,067 readable indexed records in [the original CLINC order](../e60_intents/README.md). We replaced sparse neighbors with dense nearest neighbors on the original utterances, keeping three neighbors, the vote function, the 0.27 threshold, guards and backing policy unchanged. Correct actions rose from 194 to 207, with 22 gains and nine losses. False activations rose from 127 to 145, with 34 new and 16 removed. These rates should be weighed separately because their relative importance depends on the traffic mix. No threshold was optimized.

## 3. [E54 expectations](events.json)

The comparator is the exact [stage 3 trace](../e54_expect/stage3.json), including all backoff tiers and missing forecasts. E70 maps each of 114,994 supported construction heads to its existing retained key. It retrieves the closest indexed head and keeps the same marginal tail ranking. The main run performed an exhaustive FP32 cosine search over 93,245 distinct queries on the local GPU. The encoder itself ran on CPU. The same normalized text was retrieved for 173,016 rows.

The five global tails matched 12,686/193,346, or 6.56% [6.45, 6.67]. Original lookup matched 20,018 and vector lookup matched 21,618. The [audit](audit.json) splits the difference by availability. In the 19,145 cases with no original forecast the vector index added 1,640 hits. Where the original returned candidates, it lost 75 and gained 35. On normalized wording absent from construction it fell from 173 to 149 hits. This is evidence of more coverage. It does not establish better semantic generalization or improve the failed E54 stage 5 test by itself.

## [Size and speed](speed.json)

The [publisher's model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) lists Apache-2.0. We used the [official qint8 ARM64 export](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/onnx/model_qint8_arm64.onnx) with mask-aware mean pooling and normalization. ONNX weighs 23,026,053 bytes and the tokenizer 466,247 bytes, together 17,656,392 bytes in a local ZIP. The Python ONNX Runtime package on this machine adds 60,024,339 bytes separately. The experiment downloads the pinned files under external-data and checks hashes. The model is not bundled with the demo.

On one ARM64 CPU core of the local GB10 system, 1,000 CLINC training prompts averaged 10.67 wordpieces including special tokens. After 32 warmups, batch-one latency from text to vector was 1.21 ms mean, 1.16 ms median, 1.69 ms p95. It excludes reader, lookup and reply. A separate single-core full scan with the same matrix shapes averaged 0.001 ms for two memory candidates, 0.45 ms for intents and 5.06 ms for events. FP32 indexes alone require 23,142,912 and 176,630,784 bytes respectively, excluding metadata. These are local measurements. Browser latency and total browser size remain unmeasured.

## Reproduction

Use the pinned sibling dataset, the existing E54 WordNet release and the local Python environment for wireVM. The public trace audit works without loading the encoder. It verifies the three paired comparisons including source citations. The separate source-removal verifier also runs without a model bundle or external reading cache. It uses the E70 rVSS readings committed in Git. Both live replays produced identical source-control reports and trace manifests. The freeze command is historical and refuses to overwrite its recorded digest.

```bash
export D=experiments/e70_semantics E70=../external-data/wirevm/e70
export PYTHONPATH="$E70/runtime:.:$D:experiments/e54_expect:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export SOPLANG_NLU_ROOT=../soplang-nlu E60_WORK=../external-data/wirevm/e60
python "$D/audit.py"
python "$D/verify_memory_control.py"
# python "$D/freeze.py"
python -m pip install --target "$E70/runtime" --no-deps onnxruntime==1.32.0 tokenizers==0.22.2
python "$D/fetch.py"
python "$D/encode.py"
python "$D/memory.py"
python "$D/memory_control.py"
python "$D/intents.py"
python "$D/events.py"
taskset -c 9 python "$D/speed.py"
python -m unittest discover -s tests -p 'test_*.py'
```
