We applied three fixed acceptance floors to each of the four historical policies and reproduced each published operating point.<br>
The revised read-only policy at 60% gains 51.3 test completions versus the original general policy, with 87.7 fewer incorrect reads, but fewer multi-call completions on development.<br>
The [owner comparison](#owner-comparison) is descriptive. Keep all defaults unchanged.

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

## Owner comparison

The original review table uses the recorded user turns. Multiple counts successful paths with several calls. The error columns count the first wrong proposal. The last two policies average three fits.

| Politică | Prag minim | Dezv. complete | Multiple | Consultări greșite | Tranz. greșite | Test complete | Multiple | Consultări greșite | Tranz. greșite | SODA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Reper | 90% | 12 | 4 | 21 | 0 | 48 | 2 | 14 | 0 | 17 |
| Reper | 75% | 42 | 5 | 193 | 0 | 81 | 6 | 178 | 0 | 59 |
| Reper | 60% | 64 | 11 | 447 | 0 | 132 | 17 | 454 | 0 | 127 |
| Reper | publicat | 77 | 19 | 716 | 0 | 160 | 20 | 839 | 0 | 199 |
| Combinație | 90% | 14 | 0 | 41 | 0 | 65 | 1 | 30 | 0 | 22 |
| Combinație | 75% | 80 | 8 | 316 | 4 | 134 | 15 | 319 | 8 | 54 |
| Combinație | 60% | 95 | 14 | 530 | 20 | 192 | 24 | 640 | 29 | 105 |
| Combinație | publicat | 112 | 31 | 752 | 37 | 225 | 33 | 983 | 69 | 176 |
| Doar consultări | 90% | 15 | 0 | 39,7 | 0 | 65,7 | 1 | 23 | 0 | 22 |
| Doar consultări | 75% | 79,7 | 5 | 379,3 | 0 | 151,7 | 15 | 355 | 0 | 53 |
| Doar consultări | 60% | 92,3 | 13,3 | 593 | 0 | 211,3 | 25,7 | 751,3 | 0 | 83,3 |
| Doar consultări | publicat | 106,7 | 26,3 | 671,7 | 0 | 226,3 | 33,7 | 867,7 | 0 | 84,3 |
| Orice propunere | 90% | 15 | 0 | 39,7 | 0 | 65,7 | 1 | 23,7 | 0 | 22 |
| Orice propunere | 75% | 90 | 11,3 | 379,3 | 5,3 | 157,7 | 16 | 356 | 6 | 53 |
| Orice propunere | 60% | 114 | 24 | 603,3 | 37 | 233,7 | 34 | 762,7 | 30 | 106,3 |
| Orice propunere | publicat | 142,7 | 50 | 864,7 | 76 | 299 | 63 | 1180,7 | 87 | 180,7 |
