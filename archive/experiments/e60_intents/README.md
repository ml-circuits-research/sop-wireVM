We added eight intent labels to E58 and evaluated the final actions on 5,476 CLINC requests.<br>
Correct actions rose from 88/225 to 194/225, while incorrect activations rose from 109/5,251 to 127/5,251.<br>
Keep E60 for local evaluation. The gain is concentrated in explicit requests and greetings.

# E60 · Direct questions and social intent

[Protocol](protocol.md) · [Pinned inputs](input.json) · [Calibration](fit.json) · [Results](toolVSS-e60-results.json) · [Changed outputs](toolVSS-e60-changes.csv) · [Twenty replayed scripts](toolVSS-e60-panel.csv)

[CLINC150 and attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/5775cd510c2782ec9d83e59969c7fb801df64249/dataset/toolVSS/CLINC.md). Source [Larson et al. (2019), An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction](https://github.com/clinc/oos-eval/tree/828f8093932c8fe6ca7936c3d2e52903b1c523de), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The data repository includes rVSS syntax readings, original labels, positions and the reasons for excluding rows. The model contains a derived index of hashed circuit features and labels. Raw utterances stay outside the code repository.

We excluded normalized overlaps with previous script panels and earlier CLINC splits. Of the 15,067 usable training examples, 780 target the eight actions and 14,287 are negatives. Each posting links an input feature to source rows. Features include literal values, roles, adjacent values and predicate links. Validation chose three neighbors and minimum vote strength 0.27, with micro F1 0.756 for accepted intent classes. A vote uses cosine similarity and inverse document frequencies. It can offer an existing action even for an indirect, unpunctuated request. It cannot supply the response or a session fact. When it abstains E58 can still choose a wrong action. An existing user property request, a nonempty result of session lookup, or attached records suppress the new proposal. The current prompt is the only input to the additional classifier.

| Held-out label | E58 | E60 | Requests |
|---|---:|---:|---:|
| Greeting | 3 | 25 | 25 |
| Farewell | 13 | 19 | 26 |
| Thanks | 19 | 25 | 28 |
| Identity | 13 | 26 | 30 |
| Name | 8 | 23 | 28 |
| Capabilities | 4 | 23 | 29 |
| Location / origin | 18 | 28 | 29 |
| Age | 10 | 25 | 30 |
| All eight | 88 | 194 | 225 |
| Other requests triggering one of these | 109 | 127 | 5,251 |
| Of those, explicit out-of-scope controls | 11 | 19 | 1,000 |

The positive gain is 47.1 points. Unrelated activations rose by 0.34 points. The eight unread test inputs are counted. The positive result on inputs with no matching bag of quoted syntax values in E56 social, persona, memory, reasoning and mood training records is 75/212 vs 181/212. This conservative signature ignores order. It does not establish conceptual novelty. The detector alone made 207 proposals, 180 correct and 22 activations on negatives. Five other proposals selected a different target class.

On the 20 visible scripts, correct persona responses rose from 6/9 to 8/9 and greetings from 3/6 to 5/6. Both variants got 20/20 closings, 14/14 grounded values, 13/13 no-question and 8/8 lexical no-advice checks, with no empty answers. There are 19/160 questions and 3/6 correct contrast responses in E60. On 1,992 SODA turns there were 63 distinct texts against 66, and seven repeated answers against eight. A duration question about fishing led to the bot's age. A request for friendship led to its name. This is a domain shift, and CLINC action accuracy overstates dialogue adequacy. [Memory](../e55_session/toolVSS-e60.json) remains 500/500, and the catalog remains 99/100.

## Reproduction

Use the repository environment with the [E58 replay fixtures](../e58_replies/README.md). Rebuild from the published dataset with the following commands. The raw import command is optional and requires the original rVSS release. The resulting ZIP is 5,848,052 bytes.

```bash
export PYTHONPATH=.:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue
export E60_WORK=../external-data/wirevm/e60
# python experiments/e60_intents/read.py
python experiments/e60_intents/train.py
python experiments/e60_intents/measure.py "$E60_WORK/toolVSS-e60.zip"
python experiments/e55_session/audit.py "$E60_WORK/toolVSS-e60.zip"
```

Source row IDs in the index and changed outputs count from zero within the combined split, with in-scope records first. Checksums are over uncompressed CSV data. E54 remains stopped.
