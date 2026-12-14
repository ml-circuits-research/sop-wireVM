# E22 · Learning to reuse a detail

We changed the training action for a literal shared by a SODA prompt and reply, keeping inputs and rehearsal fixed.<br>
After three passes the shared value recurred in 97/256 probes versus 86/256 for the control, but only 75/131 social replies were plausible versus 96 for E18.<br>
Keep the published checkpoint. Treat value transfer and conversational relevance as separate outcomes.

## Design

From the 145 training shards we mined 767,956 adjacent pairs with some shared vocabulary.
Masking the shared values and requiring at least four different fillings per pattern left
1,638 productive patterns. We sampled at most 128 per pattern. Length, capitalization,
representability and exact SOP string checks left 12,945 of 14,416 pairs, including 5,907
with prior context, 275,273 wires in all and 62,299 final answer wires. These are repeated
training examples from existing SODA, not an independent corpus.

Both runs restart at E18 brief. Ordinary uses the standard literal or copy target. Binding
supervises a pointer to a shared source value when supported. It changes 12,942 decisions
in 10,294 examples (3,753 vs 16,695 copy actions per pass). The 2,430 updates over three
passes include the same assistant practice batches, with 449,726 supervised wires in each
arm. The two interpolations blend E18 with the final binding model before quantization.

| Checkpoint | Shared /256 | Rare /87 | Plausible /131 | Linked /77 | Specific /77 | Recall /100 |
|---|---:|---:|---:|---:|---:|---:|
| E18 brief |43|0|96|37|2|90|
| Ordinary, one pass |76|17|64|21|0|83|
| Binding, one pass |89|27|62|25|1|83|
| Ordinary, three passes |86|19|72|28|3|90|
| Binding, three passes |97|26|75|31|4|86|
| Half |58|2|92|31|1|92|
| Three quarters |85|15|87|30|1|91|

The 256 first-turn SODA test cases were selected for having a shared value, excluding
training prompts and replies used in this adaptation. The model sees the user only.
A hit requires an eligible literal in a predicted circuit. It can still be inappropriate.
Rare means fewer than 1,500 occurrences by case-folded vocabulary count. The paired
bootstrap interval for the three-pass difference is −0.39 to +8.98 percentage points.
The E17 development review shuffled variants, hid identities and carried forward grades
for identical histories. One assistant judge counted natural and acceptable generic replies
as plausible. Linked includes situation or mood. Specific requires a concrete detail.
The panels have been reused. These results do not estimate independent human preference.

## Reproduction

Use the E18 caches and E20 environment with PYTHONPATH set to the repository root.
Run the following from this checkout. Follow the E20 masked review process for waves
1–3 using masked.py. The saved CSV files contain the judgments.

```sh
P=experiments/e22_binding
for step in harvest select_rows encode_pairs; do CUDA_VISIBLE_DEVICES='' python "$P/$step.py"; done
python "$P/learn.py"
bash "$P/eval.sh"
bash "$P/eval.sh" recall
python "$P/probe.py" create
python "$P/probe.py" brief ordinary1 ordinary3 binding1 binding3
bash "$P/blend.sh"
python "$P/probe.py" cached brief ordinary1 ordinary3 binding1 binding3 half threequarters
python "$P/paired.py"
python "$P/metrics.py"
```
