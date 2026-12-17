# How much do the two models rely on declaration names and addresses?

Both controls use the released models with 66 operations and value type observations. Each generated turn starts from the model's own state.
The unchanged replay has to match the original results for every subset. Only the displayed names change in the renamed test. Declaration addresses, links, declared cue words and the real executor stay fixed.
On 28,972 common requests, toolVSS falls from 13,361 to 8,202 successful effects and wireVSS falls from 18,368 to 10,562.

## Reproduction

Use the [comparison prerequisites](../../README.md) with the original typed arrays, menus and preview available in the control directory. Use a new work directory for this branch. Run from the repository root with the same explicit dataset, reader and tokenizer paths as the control.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:$PYTHONPATH"
export CONTROL="$(realpath "$DR")/compare"
export DR="$CONTROL/continued/symbols"
N=experiments/compare
node --test "$N/symbols.test.mjs"
python "$N/prepare.py" symbols
python "$N/permuted.py" control
python "$N/permuted.py" fit
for mode in toolVSS wireVSS
do
  python "$N/positions.py" "$mode"
done
```

The training projection uses a deterministic permutation per session. It remaps references, target addresses, fields in claims and category names. The executor and the request keep the original strings. The fit verifies source stream, module weights, operation targets and the control batch order. Each model sees 904,035 presentations per pass, three passes and the same 20,604 development requests. Autonomous effects on development select a checkpoint.

The public table has 170 entries in training. Five unseen declarations and links return at evaluation. This changes more than eligibility. The encoder starts numbering all state, input and result wires immediately after the public table. To isolate this effect, the development diagnostic keeps the same 170 choices in the same order and reserves either zero or five ineligible slots **after** them. No additional observation enters the model. Only the address features for session wires and references to those wires change. Both runs use the same weights. The counts include downstream effects on later requests.

In each test file, `strata` groups the held-out requests by whether the desired field or kind appears among references in `frames.match` or `frames.value-kind`. The count `unique` includes both kinds of observation. A question means the tool returned a question status. Its relevance has not been graded. The 240 complete conversations are counted separately from the 28,972 individual requests.
