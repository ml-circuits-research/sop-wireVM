# E76 · Remembering the previous dialogue move

We trained matched small neural classifiers to interpret short replies with and without the system's preceding action.<br>
On the official SGD test split, exact recognition rose from 82.36% to 94.61%. Explicit syntax features added no measurable benefit beyond reader tokens and action state here.<br>
Test explicit open questions in toolVSS next. This experiment measures interpretation only. It neither runs a service nor demonstrates better final replies.

## Why this is useful

In two actual test conversations a user says “That sounds good.” after an offer and after a request to confirm details. The utterance-only model chooses selection in both cases. The model given the previous system operation chooses selection for the offer and affirmation for the confirmation. The predicted actions do not grant permission to make a transaction.

The earlier toolVSS tests covered speaker-scoped history, phrase selection, changing an action after receiving evidence, and [simulated catalog triples](../e42_toolvss/README.md). The [expectation table](../e54_expect/README.md) predicts common consequences of events. The question here concerns the communicative function of the assistant's own previous move. We found no earlier controlled test of this distinction on the same user utterance.

[Protocol](protocol.md) frozen at 3653192e · [Fitted parameters](training.json) frozen at 053347ed · [Primary results](test.json) and [secondary plan](controls.md) recorded at 7177c24b · [20 example pairs](examples.csv) · [Error audit](audit.json)

## Measurement

Use the [Schema-Guided Dialogue dataset](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78) from Google Research, originally downloaded for E37. See [attribution, changes, CC BY-SA 4.0 terms and published data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/b1607fe38bd5995d2b069e27c30278957694649f/dataset/toolVSS/SHORT-MOVES.md). Preserve the official splits and every user reply of at most five whitespace-separated words immediately following a system turn. [Inputs](data.json) include 58,572 fitting examples, 8,913 development and 12,521 test. Of [28,645 distinct rVSS sentence inputs](read.json), one failed in training. Both fits used 58,571. All test turns were readable. The test has 3,756 dialogues. The same normalized words can recur many times.

The target is the complete set of user action types across all frames, treated as a class. Training contained 27 different sets. All test combinations occurred during fitting. The model never sees user annotation, service, slot, state value, future turn, example ID or gold label at prediction. The state-aware model receives the **prior system action types supplied by the corpus**, simulating a bot that records its own operations perfectly. This is an upper-information condition for a bot that would otherwise need to infer that state. It does not test a full dialogue stack, long-term memory or tool argument binding.

Both models use a sum of 24-dimensional learned vectors for hashed features, a 48-unit hidden layer and 27 output scores. System actions and current inputs have different feature prefixes before hashing. Each has 395,739 parameters and the same initialization, batch order and six training epochs. All scores use the compact archives, with float16 weights and float32 biases. Neural inference in [the tool](../../wirevm/tools/open_move.py) uses NumPy. It is not connected to the shipping reply path. The reader is rVSS. This model does not predict new VSA wires or generate text.

| Test | Rows | Current wires | Plus preceding action | Gain in points, paired 95% interval |
|---|---:|---:|---:|---:|
| All | 12,521 | 10,312 (82.36%) | 11,846 (94.61%) | +12.25 [11.61, 12.88] |
| Wording absent from training | 4,603 | 3,478 (75.56%) | 4,197 (91.18%) | +15.62 [14.50, 16.77] |
| Wording with several test labels | 3,609 | 2,746 (76.09%) | 3,387 (93.85%) | +17.76 [16.49, 19.07] |

The last two slices use case-folded text with normalized whitespace. They overlap. The ambiguity slice is descriptive and uses labels only after scoring. The main comparison gained 1,602 cases and lost 68. Paired intervals resample whole conversations 20,000 times. They do not capture differences between training seeds. On [development](dev.json), the result was 7,382 versus 8,405 of 8,913.

## What accounts for the gain?

| Control | Test correct | Interpretation |
|---|---:|---|
| Training majority for each prior move | 9,416 (75.20%) | System action alone is informative in this task corpus. |
| Same state-aware network with shuffled prior acts | 4,921 (39.30%) | An unrelated action is actively misleading. |
| Frequency table for text and prior move with backoff | 10,544 (84.21%) | Stored combinations leave a large gap on new wording. |
| Reader tokens and local pairs plus prior move | 11,870 (94.80%) | Omitting explicit structural features performed similarly. |

The last two controls were specified **after** seeing the primary comparison. [Secondary results](secondary.json) show a +10.40 point difference versus the count table [9.78, 11.03] and −0.19 versus lexical features [−0.45, +0.07]. We cannot attribute the improvement to syntax on these short fragments. The lexical model still receives reader tokens in wire traversal order. The count control cannot exclude a stronger classical classifier. This result supports testing the combination of explicit dialogue state and learned interpretation. It does not establish a benefit for generation or general conversation.

## Audit and failure cases

Among 293 *exact* strings with both varying previous moves and varying user labels, 231 had at least two distinct correct interpretations and 190 were correct on every appearance. The input-only classifier produced a single decision per exact string. We checked all 40 published example records against the original archive. The table includes cases regardless of which model won.

There are 79 normalized text and action pairs with conflicting targets, covering 987 replies. The state model still missed 675 of 12,521 test cases. The most frequent error omitted a farewell while retaining thanks (125). Another 88 confused providing a value with rejecting an offered task. See [class counts](classes.csv). Explicit state is fallible and a classifier score alone cannot justify execution.

## Reproduction

Run in the same Python environment as [E72](../e72_support/README.md) with NumPy, CPU PyTorch and the sibling dataset repository. No external language model is used. The compressed models are [current](current.npz), [state](state.npz) and [lexical control](words.npz). Scoring the archived inputs needs no network or new reading.

```bash
export D=experiments/e76_open_move E76=../external-data/wirevm/e76
export PYTHONPATH=".:$D:experiments/e70_semantics:experiments/e71_brain_similarity:experiments/e54_expect:$PYTHONPATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$E76"
python "$D/score_moves.py" --run
python "$D/secondary.py"
python "$D/audit_moves.py"
python -m unittest discover -s tests -p 'test_open_move.py'
```

To rebuild the dataset and fit the weights first, use the exact [E37 source archive](../e37_planning/README.md) under external storage and soplang-nlu next to this checkout. The first command below requires the source and reader. The fit commands use the published tables. All records remain in the original official split. The audit checks against the raw source when it exists.

```bash
export SOPLANG_NLU_ROOT=../soplang-nlu
python "$D/move_data.py" extract read
python "$D/learn_moves.py"
python "$D/score_moves.py" --run
python "$D/secondary.py" --fit
python "$D/audit_moves.py"
```
