We tested whether a repeated nominal can supply the content of a response drawn from SODA.<br>
Three forms triggered on 1,327 of 1,264,254 held-out pairs. Even a verified sentence can make a false assumption.<br>
Leave all three forms out of the policy. The local review candidate remains E58.

# E59 · Can one shared detail carry a conversation?

[Protocol](protocol.md) · [Training counts](coverage.json) · [Filter](mining.json) · [Forms](frames.csv) · [Transfer](held.json) · [Source index](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e06d1c96e5c9e3d3ef31757d5c58f97a5a70d91d/dataset/toolVSS/detail-evidence-v1)

We used the train split in SODA modules 0–119. Among 5,756,120 adjacent turns by different speakers, 902,896 final sentences passed the declarative, first-person prefix, length and listener filters. A simple change of person matched a complete sentence in the next turn 487 times. It occurred as a token subsequence 1,710 times. The broader second-person and head overlap check matched 51,172 turns. This includes accidental matches, pronouns and questions about a different participant.

The [argument extractor](../../wirevm/tools/detail.py) accepted 2,376 of these pairs after exclusions. The response contained the nominal as a single token and a single nominal head in 2,333 pairs. There were 798 combinations of input pattern, response wording with a slot, and response graph shape. Sixteen met the support requirements of 10 conversations and five values. Keeping the highest conversation count per input key left three patterns with 628 source positions. The index has zero-based turn and response-sentence positions. No policy learned from it. Capitalization and a final s are crude proxies for names and number. The check for uncertainty depends on the reader and lexicon.

## All adjacent turns from different speakers in modules 120–144

We examined 1,264,254 pairs, including the previously sampled E58 modules. Only 5,053 last sentences passed the input prefix, declarative and argument checks. A new value is absent from the selected pattern's own training evidence. The archived input uses spaCy-direct. On the output side we requested an rVSS reading, verified the surface through the existing decodeNL check and required a single matching nominal. We did not require graph identity across the two readers. Exact means a whole sentence in the real next turn, counted before output verification.

| Pattern | Sources / values | Triggered | Verified | Verified with new value / new | Distinct verified | Exact |
|---|---:|---:|---:|---:|---:|---:|
| Nice to meet you, … | 508 / 461 | 908 | 904 | 805 / 809 | 823 | 123 |
| What made you want to become a …? | 99 / 6 | 383 | 383 | 290 / 290 | 70 | 13 |
| What kind of … are you looking for? | 21 / 17 | 36 | 36 | 30 / 30 | 34 | 3 |

Only 0.105% of all pairs triggered a candidate. Transferring a noun gives high surface validity (1,323/1,327) while making it easy to import an unsupported premise. Of the 99 sources for the second pattern, 83 use doctor and 11 use lawyer. Examples below were inspected after scoring. They illustrate the failure and do not estimate its prevalence.

| Module · conversation · zero-based turn | Final user sentence | Candidate passing the surface check |
|---|---|---|
| 136 · ebcda43edc178b3e7f1c · 0 | I'm a survivor. | What made you want to become a survivor? |
| 137 · 9f59a73eda6ce518b74f · 2 | I'm a failure. | What made you want to become a failure? |
| 142 · 4df2f86f8b1bae51e5a1 · 1 | I'm looking for a fight. | What kind of fight are you looking for? |

One candidate greeting had appeared earlier from the same responder. It also failed the surface check. This probe only proposes text. There is no E59 conversation model, additional training, automatic semantic score or user preference result. E54 remains stopped.

## Reproduction

Use the repository's reader environment and the archived SODA dataset. Run from the repository root. The last command writes or verifies the compressed source index in the sibling dataset checkout. The temporary overlap and transfer files stay under external-data.

```bash
export PYTHONPATH=.:experiments/e59_grounding:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export WIREVM_CACHE=../external-data/wirevm/e59/cache
mkdir -p "$WIREVM_CACHE"
python experiments/e59_grounding/coverage.py
python experiments/e59_grounding/mine_forms.py
python experiments/e59_grounding/transfer.py
python experiments/e59_grounding/archive_evidence.py
```

[Source manifest](../../dataset/toolVSS/detail-evidence-v1/manifest.csv) · SHA-256 of the uncompressed manifest is bcf52e34952fed1f7b96712306e4614e27a1bce7cef044c1443f011c90d67fa2.
