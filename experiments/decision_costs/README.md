We applied three fixed acceptance floors to each of the four historical policies and reproduced each published operating point.<br>
The revised read-only policy at 60% gains 51.3 test completions versus the original general policy, with 87.7 fewer incorrect reads, but fewer multi-call completions on development.<br>
The [owner comparison](../../E53.status.md#costul-deciziilor) is descriptive. Keep all defaults unchanged.

# Acceptance and cost on the same paths

[Protocol](protocol.md) · [Results](results.json) · [Per-dialogue outcomes](https://github.com/ml-circuits-research/sop-llm-dataset/blob/29b8091fbc0b600d46df9279e6127764a29f0c4e/dataset/toolVSS/DISCOURSE.md#cost-of-accepting-an-operation)

The comparison requested in [review](../../review-feedback.md) holds the trained models fixed. The original run requires a [fresh replay](original.py) of the unmodified binding view. It applies all four rules along the same history until the last rule diverges. The other runs reconstruct probabilities from the previously frozen hidden menus and verify all unconstrained and priced choices before applying a filter. Rejection can change which later steps are reached. We rescore the entire path from the start separately for each floor. Additional proposals can sometimes move a dialogue forward to a new failure. We count only the first error. No external service is contacted.

A score is a model softmax on its own menu. A 75% floor need not represent a 75% chance of correctness. The revised read-only and unrestricted rows show the mean over the three existing fits. The two historical policies each have one fit. An owner can compare the relative cost of a missed completion, an incorrect read, an incorrect transaction proposal and a false activation on casual conversation. No weights have been inferred from the held panels.

With the sibling dataset and the normal WireVM environment, rebuild the figures and print the table.

~~~bash
source experiments/decision_costs/env.sh
python "$T/costs.py" --verify
python "$T/display.py"
~~~

To recompute probabilities, first rebuild the [original hidden policy](../observed_history/README.md#reproduction) and [revised evidence](../operation_changes/README.md#reproduction) caches. Run the following from the same environment.

~~~bash
python "$T/original.py"
python "$T/costs.py"
~~~
