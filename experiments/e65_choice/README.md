We fitted the action scores jointly on the same 59,854 rows and tested both policies on 10,434 held SODA messages.<br>
Mean agreement across 28 families rose from 25.35% to 30.61%. Within-session repeats rose from 12 to 14 in the main replay.<br>
Keep E63 for review. E65 missed the repetition limit. The tone rules suppress several learned choices.

# E65 · The first conversational choice

[20 blind comparisons](review-20.md) · [Protocol](protocol.md) · [Family breakdown](families.csv) · [Model and runtime decisions](trace.csv) · [Review key](review-key.csv)

## What changed

E65 uses the same 46,912 feature IDs as E63. The old estimator adds separate log likelihood ratios even when several observations arise from one word. We fitted all coefficients and intercepts together by penalized multinomial logistic regression. L-BFGS used 60 iterations, with unit L2 regularization on the weights. The ZIP stores signed 8-bit weights with a scale for each action. All other tables, tools, checks and vocabulary are unchanged. There are no new response strings, hidden layers or LLM annotations.

The [E56 training traces](../e56_policy/README.md) record menu positions. The historical treatment of a time marker differs from the current treatment of a modifier in “I am just passing by.” This shifted a stored position from 50 to 42. We isolated the E56 ordering in [offline replay](../e56_policy/archived.py). Rebuilding E56 reproduced the original ZIP byte for byte. Both evaluated models use the current ordering. The E65 [training hashes](training.json) cover the 59,854 labels, feature indices and offsets. The fit also checks that the original weights and scales are reproducible from those rows.

## Observations

| Measured decision | E63 | E65 |
|---|---:|---:|
| Raw top action on training rows / 59,854 | 39,767 | 55,733 |
| Raw training negative log likelihood per example | 5.394 | 0.262 |
| Raw top action on held messages / 10,434 | 5,212 | 6,054 |
| Executed action matching the reference family / 10,434 | 2,680 | 3,131 |
| All selected cases, agreement | 25.69% | 30.01% |
| Mean agreement across 28 families | 25.35% | 30.61% |
| Empty answers in this comparison | 0 | 0 |

[Fit](fit.json) · [Selection and digest](held.json) · [Paired scores](primary.json) · [First of 11 decision logs](decisions-00.csv)

The reference is the family of an exact opening sentence from the bank in the original SODA answer. Both models see only the input circuits, with an empty history. From 105,302 matching openings in modules 120–144 outside earlier replays, we excluded 4,629 overlaps and retained 88,793 distinct normalized inputs before capping each family at 500 by hash. The macro score averages the families with at least 50 examples. E65 alone matched in 826 cases and E63 alone in 375. The primary improvement of 5.26 percentage points passes the three-point threshold. This is a deliberately selected subset of conversations with a weak label. Many other answers may be appropriate.

## Dialogue checks

| Measure | E63 | E65 |
|---|---:|---:|
| Understand / 1,992 | 929 | 139 |
| Clarify / 1,992 | 73 | 339 |
| Questions / 1,992 | 247 | 728 |
| Same action as preceding reply / 1,992 | 517 | 178 |
| Exact repeat earlier in the session / 1,992 | 12 | 14 |
| Distinct outputs / 1,992 | 50 | 55 |
| Longer replay, repeats / 200 | 21 | 17 |
| Longer replay, distinct outputs / 200 | 33 | 45 |
| Scripts, questions / 160 | 36 | 49 |
| Scripts, greeting / 6 | 5 | 6 |
| Direct actions / 225 | 186 | 187 |
| Unrelated activations / 5,251 | 39 | 46 |

[Replays](replay.json) · [Scripts](toolVSS-e65-panel.json) · [Memory](../e55_session/toolVSS-e65.json) · [Direct actions](intents.json) · [Tone](toolVSS-e65.json)

Both scored 20/20 closings, 8/9 persona checks, 5/6 contrast cases, 21/21 scripted request checks, 500/500 paired memory sessions and 99/100 full catalog records. Neither left an empty response. The 2,933 polarized comments yielded the same 824 matching and 42 opposite signs. Two additional identical repeats are enough to fail the protocol. The difference alone is weak evidence of an underlying increase. On the bike example, “What is it?” asks for information already given. Reducing one generic family can promote a different generic answer.

## Why the raw scores are higher

A post-comparison [trace](trace.csv) records the first score before priorities, intent and tone controls, and the final action. The raw ranking can include actions which the tool cannot execute. For 500 observed celebration openings, E65 ranks that family first 316 times, then selects it zero times. In 145 cases the tone detector even supplies a compatible sign. In 144 of those the default positive reaction wins. The same pattern occurs for enjoyment and interest. The existing policy both limits the sign and gives one default action priority. This can prevent distinctions that were actually learned. We did not tune E65 after this comparison.

## Reproduction

The first command rebuilds the evaluated model using the committed E60 ZIP and E62, E63 and E65 tables. For the remaining commands use the E63 data and reader environment, the E56 training modules and E58 replay inputs. The held panel is reconstructed from the SODA archive and verified against its frozen digest. Training from scratch can vary slightly with the numeric libraries.

```bash
export E65_WORK=../external-data/wirevm/e65
python -m experiments.e65_choice.assemble_choice "$E65_WORK/toolVSS-e65.zip"
export PYTHONPATH=.:experiments/e65_choice:experiments/e64_questions:experiments/e63_support:experiments/e62_context:experiments/e61_tone:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
D=experiments/e65_choice
python "$D/data.py"
python "$D/held.py"
python "$D/fit_choice.py"
python "$D/choice_audit.py"
python "$D/trace_choice.py"
python "$D/secondary.py"
python experiments/e55_session/audit.py "$E65_WORK/toolVSS-e65.zip"
```
