# Can a new value come directly from the conversation?

A learned pointer selects a contiguous span of a reader-accepted message or returns nothing.<br>
It recovered 74 of 166 literally available unseen values on test, yet automatic insertion gained 52 whole operations and lost 60.<br>
Do not install automatic insertion. Preserve the distinction between finding a witness and deciding the operation requires it.

[Protocol](protocol.md) · [Training source](train.json) · [Packed examples](pack.json) · [Training](fit.json) · [Frozen choices](frozen.json) · [Paired scores](results.json) · [Ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/3a0da9ca/dataset/toolVSS/DISCOURSE.md#quoting-an-observed-value)

## What was learned

The label comes from the next recorded operation. Its argument names identify which public descriptions to use during training. Matching a value to a span allows every occurrence and requires the original case and internal punctuation. Missing and uncopyable arguments teach the null outcome. No author or model labeled a turn. This is a constrained extractive model.

All 50,623 training operations, including the initial operations, yielded 131,318 noncategorical questions. Of 120,793 supplied values, 60,920 were copyable and 30,742 had more than one source. The model sees the speaker, age, shape, token identity and syntax edges of earlier and current utterances. The public field name and description condition the span scores. A valid span has ordered endpoints in a single observed message. Padding and later text are inaccessible. Training marginalizes over matching addresses. Inference requires one address to carry over half the probability. Repeated mentions may split the probability.

The corrected spaCy-direct pipeline prepared 240,446 training surfaces. Its [worker fingerprint](train.json) identifies the clock repair. Evaluation used rVSS with [frozen parent decisions](../role_transfer/README.md). Only the new component was trained, from scratch. The final weights have 2,305,731 parameters and occupy 8,551,933 bytes compressed in external storage. Twelve passes took 131.09 seconds on the GB10 excluding preprocessing. No checkpoint was selected by performance.

## Does the destination matter?

For an unfilled role, present the next noncategorical role in the same operation while preserving all other inputs. Among eligible test fields with two different recorded answers, the correctly addressed query recovered 77 of 481, the shifted query zero. Development recovered 194 of 628 versus six. The role matters, though the test recovery is low. This control changes the question. It cannot establish reasoning or conversational success.

Of 201 missing test arguments unseen in training calls, 166 had a literal source and 74 were recovered. On development those counts were 205, 169 and 87. Novelty here concerns argument values, which might occur elsewhere in training text. Names alone are not the only values counted. Among all 304 attempted test assignments, 106 matched, 61 had the wrong value, 99 were unrequested fields and 38 belonged to the wrong operation. These counts include assignments to incomplete proposals.

## Effect on whole operations

| Population | Approach | Exact local calls | Wrong proposals | Wrong transactional proposals | Sequences exact given observed prefixes |
|---|---|---:|---:|---:|---:|
| Development | Parent | 1,438 | 960 | 376 | 533 |
| Development | Shifted question | 1,367 | 1,189 | 571 | 502 |
| Development | Pointer | 1,466 | 991 | 408 | 551 |
| Test | Parent | 1,609 | 1,362 | 692 | 568 |
| Test | Shifted question | 1,524 | 1,569 | 865 | 523 |
| Test | Pointer | 1,601 | 1,452 | 778 | 559 |

On 2,770 development and 3,678 test local calls, recovery changed by +1.01 [0.50, 1.56] and −0.22 [−0.79, 0.35] percentage points respectively. Wrong proposals increased by 0.27 points [0.21, 0.34] across all 33,219 test decisions. These paired 95% intervals resample whole dialogues 10,000 times conditional on this single fit. Both populations were previously examined. These are replayed prefixes, with the prior service and its outputs known. No services were called.

[Exploratory breakdown](responsibility.json), after seeing the main outcome. Among required fields, 79 of 128 attempted assignments matched. Among optional fields, 27 of 176 matched. Filling only required holes yielded 1,644 exact test operations and 1,409 wrong proposals, up 35 and 47 from the parent. This preserves already complete calls by construction. It still exposes additional bad calls. The selection problem concerns whether the field is requested, which observation supports it and whether the other arguments are ready. Merely detecting a plausible text span is insufficient.

## Reproduction

After the [transfer comparison](../role_transfer/README.md), use an empty training cache for the corrected spaCy-direct reader. The first two commands after sourcing build the corpus and require the updated reader. The last verification uses only numeric ledgers.

```bash
source experiments/text_witnesses/env.sh
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$V/prepare.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$V/pack_sources.py"
CUDA_VISIBLE_DEVICES=0 python "$V/fit_addresses.py"
CUDA_VISIBLE_DEVICES=0 python "$V/freeze_addresses.py"
python "$V/compare_addresses.py"
python "$V/responsibility.py"
python "$V/compare_addresses.py" --verify
```
