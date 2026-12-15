# E81 · Does a predicted effect help navigate a graph of tool calls?

Frozen before scoring. This tests the decision between interpreting a request and speaking the result. It uses the original E48 toolVSS model and tools, each branch with the full menu. No text generator, new contract, per-question rule or score tuned to these data.

## Hypothesis

A destination can be specified independently of a path. Represent a completed turn by its observable effect, the pair of the semantic group of its `dialog.ready` wire and the presence of a new `dialog.record` write. This is a deliberately coarse, existing ontology. Several different paths, arguments, output texts, claims and even a clarification can share the same effect. The aim is to test both what this abstraction buys and where it collapses distinct goals.

Learn to project the initial working memory to that effect on all 14,757 E48 training turns. Replay their verified calls only to observe effects and advance histories. Never put a call or target in the input representation. Use the four unweighted domains once, no added examples. Fit a least squares map to one-hot effects with unit row norms and unit ridge penalty, no intercept. Use two projections, each with 1,024 coordinates.

* The packaged model's VSA representation of the initial state.
* Signed hashing of counts of local graph features. Include each wire type, each slot with its type and the literal or neighboring type, and each slot without the literal. Separate the origin of each wire. L2 normalize. No hand selection of words, fields or edge meanings.

## Execution and controls

Enumerate **every** legal path up to eight calls on isolated VM forks. Use actual observations, refusals, certified speech and successful halt. Maximize the product of the original E48 transition probabilities along a completed path. Evaluate five decisions on the same starting state.

1. Direct policy, greedy choice, no retries.
2. Best complete path with no effect target. This is the primary control.
3. Highest predicted reachable effect from the VSA map, best path within it.
4. Same, using the hashed graph map.
5. Supply only the requested effect from the evaluation task. This oracle diagnostic never receives the answer, provenance or required operation. If no path exists for that target it abstains.

Use the same graph and probabilities for 2–5. Separately show if any path could produce the right answer, if the supplied effect was reachable, how often paths in it disagree in correctness and how often the best one was wrong despite a successful alternative. No scoring labels enter search, ranking, or projection fitting. The oracle effect is supplied only after enumeration. Read-only tools may inspect the local snapshot on forks. Do not apply this search to actions with external side effects.

## Fixed tests and measures

* E38 `scenarios(split,100)` in each of test, value, wording and long. Run all assignments in order and evaluate the two owner queries independently on the resulting history. Compare decisions on shared **prepared** histories built by executing an assignment with the supplied write effect. Do not inject a record or repair a missed write. Retain all questions even after failed writes. Also score closed-loop pairs, advancing each policy on its own actual assignments. Report both replies correct (decoded text, most recent source, owner and field), plus each query. A pair is a conjunction of independently posed requests, not a multi-clause request.
* E41, all 100 held-out triples. Require the exact certified response, requested field and record key, or the correct clarification on ambiguity. Vary visibility under an identical request. Also disable reuse on the visible field, then separately disable lookup when the field is absent. Examine whether a different path still succeeds and whether a missing answer leaves an incorrect factual claim. Do not require a specific call.
* E48 full single-message reasoning panel of 912 cases. Require the reference answer and proof, or a certified uncertainty response for unknown, conflict or multiple. Report both members correct under the 120 paired changes to premises. Also test all 573 of its selected SODA cases. Use exact decoded text and source head for noun follow-ups and required group for the social examples. Report exact text separately. Neither proves conversational utility.

Report every panel separately. Compare both learned projections to the best complete path by paired accuracy difference with a percentile 95% bootstrap over whole sessions or question clusters (10,000 draws, seed 81001 per contrast). Treat the SODA rows as single items. The SODA selection is biased, previous experiments have seen all these tests, repeated templates limit inference and these are exploratory intervals. No general chat score, release decision or universal threshold. Tests assess one-step projection and finite planning, with oracle reachability as a diagnostic of the action repertoire. Success would not demonstrate autonomous discovery of new tools or goals.
