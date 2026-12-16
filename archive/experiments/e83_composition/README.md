# Composing several effects in one turn

We compared the same toolVSS goal map with one terminal decision or a sequence of memory effects.<br>
The sequence passed 332/400 controlled scenarios under all three orderings. The atomic route passed none.<br>
Keep this as a local experiment. A later correction can still fail, and interactions outside the memory contract are unresolved.

[Protocol](protocol.md) · [Results](results.json) · [Per-packet scores](https://github.com/ml-circuits-research/sop-llm-dataset/tree/a87979658621e6a53e3ecc7515d6b9375a5350f2/dataset/toolVSS/composed-turns-v1) · [Projection and controls](../e81_navigation/README.md) · [Design](../../docs/specs/DS/DS38-predictive-navigation.md)

## What was learned and what was programmed

A single predicted effect can be a poor description of the destination. A user may supply two values, correct one and request both. Use the E81 learned projection and existing E48 operations on each ordered reader circuit. At every position execute candidate paths on forks of a private state. The selected path has to produce either a persistent record with a known source or a read linked to a matching earlier record. Later actions see committed effects inside that branch. Keep their source order. One session exchange can contain several internal user observations. The returned source range groups these observations. Only the final answer enters the assistant history. Provisional confirmations are private. For several reads the emitted answers follow question order. If all operations are writes, a single final confirmation suffices.

This [composition rule](../../wirevm/tools/transactions.py) is programmed. It recognizes the existing record and row contracts. It knows no word, name, property or question pattern. A missing effect rolls back the proposal, then the model attempts the original whole turn. It has no alternate decomposition inside one sentence, global search across earlier choices, or learned test of whether two sentences belong together. A committed reference proves which record was used. Misinterpretation of a user's original statement remains possible.

| Independent script family | Scenarios | One terminal effect, all orders | Composed effects, all orders | Ordered packets composed / 300 |
|---|---:|---:|---:|---:|
| Familiar formulations | 100 | 0 | 70 | 210 |
| Held-out wording | 100 | 0 | 79 | 237 |
| Held-out values | 100 | 0 | 83 | 249 |
| Additional E38 property | 100 | 0 | 100 | 300 |

The packet contains both owners' statements, a correction in half the scenarios and both questions. The questions and initial independent writes were also independently reversed. Each success requires two replies with exact values, owner, field and latest source in the correct order. In 996 of 1,200 presentations the transaction succeeded. The remaining 204 returned to the one-result policy and missed the joint task. No scored row had a wrong assigned source or value, and no committed write was wrong under these labels. This is a structural comparison. The one-result policy cannot return two independent certified reads. The scenarios reuse templates and vocabulary. The last family tests one extra property within the same grammar. The result does not measure broad fluency or the intrinsic superiority of VSA.

On 912 E48 reasoning packets both versions passed 455. No packet admitted a transaction, so there were no gains or losses. Requiring a proof of a composable effect preserves joint processing on this panel.

## Try the experimental assistant

From the repository root use the Python and Node environment in [setup](../../spark/README.md). The compressed [goal projection](../e81_navigation/goal-vsa.npz) and [E48 parent](../../models/toolVSS-e48.zip) are included. No training is required for the CLI.

```sh
export PYTHONPATH=.:experiments/e81_navigation:experiments/e48_reasoning:experiments/e38_dialogue:experiments/e37_planning
export SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
export WIREVM_CACHE=../external-data/wirevm/e83/cache
D=experiments/e83_composition
python "$D/compound.py" --explain
```

Use `--atomic` for the original comparison. The following is a single actual local session. It is outside the benchmark.

| User | Assistant | Branch |
|---|---|---|
| My name is Ada. Your name is Borel. What is my name? | Ada. | Three effects |
| What is your name? | Borel. | Whole turn |
| What is my name? What is your name? | Ada. Borel. | Two effects |
| Actually, my name is Iris. What is your name? What is my name? | I don't know. | Transaction failed, whole turn |

The previous turns matter. A shorter [E81 exchange](../e81_navigation/README.md) can still produce “What name?” after correctly storing a name. This mechanism adds paths, with no guarantee the policy will choose them. No change was made to the public demo.

To reproduce the measurements, use the pinned E38 input readings and E48 test cases in the external data folder as in E81. Run `python "$D/test_packets.py"` and `python "$D/measure.py"`. The latter publishes a numeric CSV ledger to the sibling dataset checkout. Test cases are given the existing reader circuits from the original tasks. The interactive path also runs segmentation and rVSS on fresh text.
