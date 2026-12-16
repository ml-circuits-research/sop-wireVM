We required toolVSS to ask for each reply before the first read, with the same read actor in every comparison.<br>
Field-level supervision gained 22 test reads after questions over the previous questioner, yet long paths fell from 8 to 6 of 1,254. Isolated social activations fell from 2,072 to 109.<br>
The main hypothesis failed. Keep the questioners offline. Grouping requests can help under a simulator assumption, with no clear test gain over the earlier model.

# Obtaining the next observation

[Protocol before fitting](protocol.md) · [Access audit](access.json) · [Training inputs](training.json) · [Targets](targets.json) · [Fits](fit.json) · [Replay digests](sealed.json) · [Paired comparisons](results.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/9930c68adb4c044a7683aa53e79c93d7c7a42bad/dataset/toolVSS/DISCOURSE.md#questions-before-the-first-read)

## What earlier results establish

The [read-only actor](../alternative_paths/README.md) completed 242 test dialogues with system speech hidden. In 173, the first call followed at least one plain request by the recorded system. In 53, it followed two or more. Across the 1,798 correct first calls, 527 were immediate, 1,171 followed plain requests alone and 100 followed at least one other intervention. An opportunity to see an answer does not prove dependence on it.

We freeze every decision of that actor. Each time it waits, a questioner may request one to three fields on one public service. Only an exact match releases the original next user message. Examples, confirmations and unmatched alternatives stop the test. Success requires the first read at the right position with the whole argument dictionary. A different plausible question has an unknown continuation. We never perform a transaction. All 2,482 development and 4,201 test dialogues stay in the denominator. A first read never earns credit for completing the remaining dialogue.

## What the questioners learn

The [previous memory model](../matched_interventions/README.md) keeps its original menu. When it selects anything except a request, its role here ends. The two new [scorers](../../wirevm/tools/question_coordinates.py) score the same stop and request options, with the user syntax point and features of the public menu including earlier actions. Exact learns the whole demonstrated request. Coordinates also learns the probability of each requested field on that service, averaged across target fields in log space. The marginal sums over every offered request that contains that coordinate. It can reward asking about several fields together. Both select one whole request or stop by maximum probability.

We rebuilt 49,765 positions twice with identical bytes. There are 33,623 SGD positions across 16,142 training dialogues through the first operation or first unsupported step or confirmation. The 17,481 supported requests contain 24,656 requested fields. Other targets are stops, including 12,015 operation positions, 2,296 confirmations and 1,831 unsupported requests. Add 16,142 SODA opening sentences as weak stops. The first readable opening sentence per dialogue is selected from training modules 0–2 and sampled by hash. SODA may itself contain genuine service requests. Training uses spaCy-direct and evaluation uses rVSS. SGD inputs reuse the partially cross-fitted parent choices. Neither scorer receives the recorded system wording or future actions. No new human or language model labels.

Six fits used the GB10, 172,994 parameters each, 12 passes and 2,340 updates each. Each matched pair starts from identical parameters and has identical batch order. Average predictions over three starts before taking an action. The compressed files are about 649 kB each and stay in external storage. Only the comparison between the two new models isolates the field objective. Relative to Previous, the input representation, action choices, training distribution and ensemble all changed.

## Exact historical prefixes

| Outcome | Dev previous | Dev exact | Dev coordinates | Test previous | Test exact | Test coordinates |
|---|---:|---:|---:|---:|---:|---:|
| Matched first question | 666 | 673 | 724 | 1,188 | 1,132 | 1,207 |
| Matched two successive questions | 9 | 12 | 10 | 19 | 15 | 10 |
| First read exact, including immediate | 747 | 764 | 807 | 1,247 | 1,247 | 1,269 |
| First read exact after questions | 427 | 444 | 487 | 720 | 720 | 742 |
| After at least two interventions | 5 | 7 | 4 | 8 | 9 | 6 |
| After questions on unseen services | 102 | 113 | 123 | 198 | 192 | 212 |
| Incorrect read | 118 | 121 | 119 | 180 | 167 | 188 |
| Unmatched request | 965 | 908 | 1,112 | 1,464 | 1,092 | 1,522 |
| Stop | 652 | 689 | 444 | 1,310 | 1,695 | 1,222 |
| Reached first read among prior 136 / 242 complete | 76 | 79 | 83 | 153 | 155 | 159 |

The silent baseline gets 320 development and 527 test calls, all immediate. The long-path criterion fails. Of 769 development and 1,254 test paths needing at least two interventions, Coordinates versus Exact changes the count by −3 [−8, 2] and −3 [−8, 1]. On test, 736 of the 742 question-dependent successes use just one intervention. Gains over Previous after questions are +60 [43, 77] development and +22 [8, 36] test. Test wrong reads change by +8 [−4, 20] over Previous and +21 [10, 33] over Exact. Compared with Exact, Coordinates asks an unmatched question 430 [388, 474] more times.

On 5,000 isolated social messages, the fixed actor proposes 14 reads. Previous adds 2,058 requests, Exact adds 49 and Coordinates adds 95. Among the 4,874 messages without a literal match in the weak training stops, total exposures are 2,030, 63 and 102 respectively. The practical condition against Previous passes for Coordinates, with more unmatched requests and no evidence for greater depth. Exact keeps 720 successes while reducing incorrect reads by 13 [3, 23] and unmatched questions by 372 [325, 421] on test. Development incorrect reads rise by 3 [−2, 8]. Neither model is promoted.

## Where does the path break?

Two exploratory diagnostics follow the fixed comparison. Neither changes its score.

[First divergence](divergence.json) restricts attention to the 274 test paths with at least two plain requests, no other interventions before the first call, and a correct first read given every recorded reply. This upper bound still ignores whether the request menu contains all needed actions. Coordinates matched the recorded opening in seven. In 102 it asked for the union of all required questions at once, in three for a later question, in 59 for another subset and in 32 for fields beyond the remainder. It selected a different service in 45 and stopped in 26. When supplied the recorded first request and actual reply, it matched the second question in 184. This latter diagnostic gives it information it normally failed to elicit.

[Combined requests](combined.json) considers every long path of plain questions independently of prior read success. We used the pre-existing [simulator independence check](../independent_requests/README.md), which used simulator annotations to verify disjoint whole replies. Only the host consults the published block widths. The questioner must ask for every field up to the first call in a single opening action. The fixed read actor then receives whole original messages combined once in recorded order and once in reverse, with circuit references kept separate. Credit requires the exact read under both orders. A real reply to the combined question is unknown.

| Additional single-question completions | Previous | Exact | Coordinates |
|---|---:|---:|---:|
| Development, both orders | 80 | 73 | 94 |
| Test, asked for all fields / 656 plain paths | 219 | 181 | 245 |
| Test, supported grouping / 520 eligible paths | 186 | 153 | 205 |
| Test, correct in both orders | 83 | 61 | 86 |
| Test, correct in only one order | 7 | 5 | 8 |
| Test, wrong read in either order | 17 | 16 | 20 |

Of the 102 openings above, 92 satisfy the simulator rule and 74 reach the correct read twice. Across all long paths, Coordinates adds 25 [16, 35] such completions versus Exact, and only 3 [−5, 11] versus Previous on test. Development changes versus Previous by 14 [7, 22]. This explains part of the strict mismatch and gives no evidence of longer navigation. All intervals resample paired dialogues 10,000 times and exclude training variation and uncertainty from prior inspection of the panels.

The first diagnostic run lacked cached readings for some normalized combinations. We used the same rVSS release to read all additional alternate surfaces, including both response orders. The 280 development and 258 test decisions already available were unchanged. The tables use the complete run.

## Reproduction

Use the [read actor setup](../alternative_paths/README.md#verification), sibling dataset checkout and repository root. Verify target structure and recompute both comparisons from the published CSVs.

~~~bash
source experiments/earned_replies/env.sh
python "$Y/training_targets.py" --verify
python "$Y/score_replies.py" --verify
python "$Y/combined_replies.py" --verify
~~~

For a full rebuild, keep the external SGD archive, earlier questioner, upstream readers and models. The latter two diagnostics use the fixed models after replay. A new machine can produce different fit hashes. Dataset publication rejects a differing version at the same path.

~~~bash
source experiments/earned_replies/env.sh
python "$Y/trace_access.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$Y/prepare_replies.py"
python "$Y/training_targets.py"
env -u CUDA_VISIBLE_DEVICES python "$Y/fit_questions.py"
python "$Y/replay_replies.py"
python "$Y/score_replies.py"
python "$Y/first_divergence.py"
python "$Y/combined_replies.py"
~~~

The full suite passed 367 tests. The fixture check reproduced all 990 readings.
