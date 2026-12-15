We checked whether intent-specific circuit evidence prevents inappropriate replies on unrelated requests.<br>
False activations fell from 140 to 39. Correct target decisions fell from 193 to 186, and on longer replays E63 repeated more often than E60.<br>
Use E63 for local comparison. It still misses the requirements for a general conversational assistant.

# E63 · Does the input really support this action?

[Blind review of 20 longer conversations](review-20.md) · [Protocol](protocol.md) · [Training](fit.json) · [Paired decisions against E62](paired-actions.csv) · [Cases and call traces](toolVSS-e63-panel.csv)

## Try locally

From the repository root, with NumPy and the project's rVSS environment, run

```bash
python -m experiments.e63_support.assemble ../external-data/wirevm/e63/toolVSS-e63.zip
python -m wirevm.converse --strategy toolVSS --models ../external-data/wirevm/e63/toolVSS-e63.zip --explain --ask "What can you do for me?"
```

The assembler verifies the 5,874,121-byte archive against the digest from training. It uses the [E60 ZIP](../../models/toolVSS-e60.zip), [E62 evidence](../e62_context/context.npz) and [E63 evidence](support.npz). No corpus or external checkpoint is needed. See [CLINC data credit](../e60_intents/README.md), [GoEmotions method and credits](../e62_context/README.md) and [VADER license](../e61_tone/VADER-LICENSE.txt). The public demo has not changed.

## Why the proposal alone was insufficient

Of 5,075 GoEmotions test comments without a gratitude annotation, E62 proposed a thanks response from its intent detector on 19. Its dialogue policy actually used a thanks response 164 times. Earlier menu scores could select it independently. E63 checks for distinctive evidence on both routes. The detector alone still makes 19 proposals on this subset. The final answer uses the thanks family ten times.

We counted hashed term, role, adjacent value and predicate-link features on CLINC training data and in 40,150 readable GoEmotions training messages without gratitude labels. The score for each action and feature is the F-beta of using that feature alone to detect the action. We require one feature above a shared threshold. The feature string and the counts supporting it appear under `intent_support` in the trace. An explicit structural greeting or farewell remains eligible. The output still comes from the same checked tools. The 250 validation settings estimate which original choices would survive, ignoring replacements. All figures below use the full runtime.

| Outcome | E62 | E63 | B, main clause | C, separate nonfinite features |
|---|---:|---:|---:|---:|
| Correct actions of 225 | 193 | 186 | 162 | 185 |
| Unrelated activations of 5,251 | 140 | 39 | 47 | 36 |
| Out-of-scope subset of 1,000 | 21 | 7 | 6 | 6 |
| Thanks responses without gratitude / 5,075 | 164 | 10 | 15 | 9 |
| Thanks responses with gratitude / 352 | 173 | 170 | 167 | 170 |
| Matching tone / 2,933 | 814 | 824 | 823 | 825 |
| Opposite tone / 2,933 | 42 | 42 | 42 | 42 |
| SODA repeats / 1,992 | 10 | 12 | 11 | 13 |
| SODA distinct responses | 51 | 50 | 50 | 50 |

[Original](toolVSS-e63-results.json) · [Main clause](main_clause/toolVSS-e63b-results.json) · [Separate features](nonfinite/toolVSS-e63c-results.json) · [Gratitude](gratitude.json) · [Tone](toolVSS-e63.json) · [Memory](../e55_session/toolVSS-e63.json)

E63 passed the predeclared criterion. Every removed activation is visible in the [paired log](paired-actions.csv). Only 43 of the 101 moved to the uncertainty action. Others include generic conversation openers, surprise, and four unsupported switches to other persona fields. The score measures eight particular errors. A lower count cannot establish that 101 replies have become appropriate. Gratitude in a comment need not address the listener.

The remaining error on “My wife is helping me.” is instructive. The feature `link:helping complement me` occurs in three training requests expressing thanks, out of five background-plus-training occurrences. Each of those three uses a nonfinite subordinate predicate. Both alternatives fix this example. B loses 31 correct decisions against E62. C preserves the information in a separate feature namespace, but misses the strict promotion criterion by one correct decision and repeats more often. That single decision gives little evidence that the original is intrinsically better. Both comparisons followed inspection of the failure. The model choice for this experiment remains E63.

## Conversation review

All three variants gave identical answers to E62 on the 160 visible scripted turns. There is no new blind comparison on those prompts. The 500 two-owner memory sessions and 99/100 catalog successes held in each variant. The scripts still have 5/6 contrasts, 8/9 persona answers, 36 questions and no empty responses or violations of the scripted request checks.

For the [long review](review-20.md), we froze 20 dialogues by hash out of 168 SODA conversations in modules 120–144 with at least ten messages from the first speaker, excluding the previous 500 replays. [Source positions](long-sources.csv) · [Counts](long-results.json) · [Key](review-key.csv)

E60 and E63 each received the first ten such messages in order using archived spaCy-direct circuits, with their own prior replies. Ninety-six answers changed. E63 used 33 distinct responses across 200 turns against E60's 40, repeated itself 21 times against 16, and asked 18 questions against 16. Neither system produced an empty response. Some scripts address a family member or assume an omitted reply. This is a stress test of dialogue continuity. Human preference remains unknown.

## Reproduction

Start with the E62 environment and its cached training readings, the published CLINC data and the E58 replay fixtures. Rebuild E62 using its supplemental table if needed. For the two follow-up runs, supply `--scoped` or `--separate` to both fit_support.py and check_support.py and change the model name for the memory audit. The long source manifest is already frozen.

```bash
export PYTHONPATH=.:experiments/e63_support:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E63_WORK=../external-data/wirevm/e63
python experiments/e63_support/fit_support.py
python experiments/e63_support/check_support.py
python experiments/e55_session/audit.py "$E63_WORK/toolVSS-e63.zip"
python experiments/e63_support/transitions.py
python experiments/e63_support/long_review.py
```

The split change logs compare against the common E58 reference. The transition report reconstructs E62 versus each successor from those logs and checks the totals. The validation grid and split logs use at most 1,000 lines per CSV.
