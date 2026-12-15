# E75 · Require evidence for the requested persona fact

We trained a verifier for the persona operation and tested false self-description against retention of direct answers.<br>
Persona replies on unrelated CLINC requests fell from 81 to 3. Correct direct persona actions also fell from 121 to 101 of 146.<br>
Keep the evidence requirement under investigation. Do not replace either candidate with this stricter model.

[Protocol](protocol.md) · [Interpretation](inventory.md) · [Fit](training.json) · [Test counts and intervals](intents.json) · [Changed CLINC actions](clinc-changes.csv)

## What changed

The E73 parent sometimes tells the user its own name when asked about a different person. This archive adds an eligibility check inside the existing persona operation. A nested property of a different entity cannot supply the bot's own fact. A multinomial linear model scores the requested field from the last sentence. If a fact is refused, other non-persona acts can still run in the existing order. No new wording or ranking weights. The SODA sample and protocol were frozen at b421f778. The weights and [review of original responses](source-review.md) were frozen at 727c7705 before candidate replay.

Of 17,800 fitting examples, 15,067 are E60 construction examples, 101 weak body and feeling labels from E56 and 2,632 negative nested requests from E73. The validation set has 3,486 records. CLINC supplies five persona classes. The older SODA examples of the two others use pattern labels, which can be noisy. The E73 nested tests use familiar construction frames and serve only as diagnostics.

## Tradeoff

| Observable | E73 | E75 | Paired change, percentage points, 95% interval |
|---|---:|---:|---:|
| Persona operation on unrelated CLINC inputs / 5,251 | 81 | 3 | −1.49 [−1.81, −1.16] |
| Correct persona actions / 146 | 121 | 101 | −13.70 [−19.18, −8.22] |
| Correct actions across all 8 CLINC intents / 225 | 186 | 166 | −8.89 [−12.89, −5.33] |
| False activation of the 8 tracked intents / 5,251 | 38 | 8 | −0.57 [−0.78, −0.38] |
| Empty CLINC responses / 5,476 | 0 | 0 | 0 |

The first row includes body and feelings. The historical eight-intent metric excludes them and includes greetings, thanks and farewells. Its count can be lower. The direct losses included six location, four name, four identity, three age and three abilities requests. These are paired measurements on an existing diagnostic. The [42 additional contrasts](contrasts-scored.csv) lost 3 correct persona calls (17 to 14 of 21) and avoided 5 unrelated calls (10 to 5 of 21). For example “Can you remind me what your name is?” became “I'm not sure.”

On the [768 earlier triples](memory.json), the correct name with full source stayed 720. After removal all 96 cases where the bot gave its own name became an explicit uncertainty or clarification. Strict triple success rose from 630 to 720. The new experiment combines a structural restriction and a learned check. These figures cannot attribute the gain to either alone.

## Fresh dialogue inputs

[5,000 SODA utterances](sample.json) were sampled from separate dialogues in modules 120–144. We excluded all E74 sample and panel IDs and the E66 long panel. The isolated messages use [10,586 archived rVSS sentence rows](readings.json). Nine unread turns were retained. The tool answered with a persona fact 66 times before, 17 after. [All cases](soda-changes.csv) · [Full counts](soda.json) · [Descriptive review](review.json).

In an assistant review of the 66 original calls, 55 did not directly request the supplied fact. Eight of those 55 remained. Among five requests explicitly seeking that fact, four remained. Five of six permission-to-ask openings retained the same answer. Of the 47 removed mismatches, 37 now give a scope response such as “I'm not sure.” That can be safer and still unhelpful. The replies changed on 49 of the 5,000 utterances in total. There is no evidence of general fluency from a verifier of one operation.

## Reproduction

Use the E73 environment in [its instructions](../e73_grounding/README.md) including the E72 path, the [paired dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/cbb39e9bb03ceab4788ca26f1caa2985fbbad58e/dataset/toolVSS) and CPU PyTorch. E74 is not a model dependency. The [compressed verifier](persona.npz) is 465,053 bytes. Rebuilding it with the parent yields a 6,441,335-byte distribution.

```bash
export D=experiments/e75_persona E75=../external-data/wirevm/e75
export PYTHONPATH=".:$D:$PYTHONPATH"
mkdir -p "$E75"
python "$D/fit_persona.py"
python "$D/persona_replay.py" original verified paired
python "$D/check_persona.py" memory clinc contrast soda
```

To rebuild the input sample from the original modules and refit the weights, run the following before replay.

```bash
python "$D/sample_persona.py"
python "$D/fit_persona.py" --fit
```
