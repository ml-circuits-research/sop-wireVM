# Dialogue experiments · 14–16 December 2026

## [Current plan](PLAN.md) · toolVSS

[Role-based action selection](experiments/diagram_dialogue/wording-report.md). The two approved fits completed 60 and 63 out of 128 held-out dialogues. The confidence interval includes zero. No training follow-up. [Request and action confusion table](experiments/diagram_dialogue/operation-confusions.csv).

[Diagram dialogue](experiments/diagram_dialogue/README.md). Independent evaluation of complete drawings after training from successful execution. The original 20 examples yield 89/96, the larger set yields 96/96 and hiding lookup results drops that to 28/96. An additional 1,124 WebMeet requests in reconstructed dialogues exposed poor transfer, with 351 successes. The final action was available in all cases. A diagnostic with the correct operation supplied yielded 1,101 successes. Paused for review. [Results](experiments/diagram_dialogue/results.json) · [Diagnostic](experiments/diagram_dialogue/transfer-diagnostic.json)

[Verified read actions](experiments/verified_actions/README.md). Scoring alternative actions by observed effects reduced repeated questions. Evidence for more resolved requests across unseen services remains inconclusive. Earlier results using receipts from other sessions were invalidated and recomputed. The extra contract feature model regressed on services absent from development. [Earlier service example protocol](experiments/tool_examples/protocol.md). Service experiments are closed. Further work on learning new tools moves to the [diagram editor](PLAN.md).

[Service dialogues](experiments/service_dialogues/README.md). The client requested a carrier and a fare on an unseen service. On complete requests, toolVSS delivered 15 of 96 in standard wording and 61 of 96 in varied wording. A correct option was already available on 78 and 81. Completion alone missed redundant questions. [Deferred syntax comparison, adapted to diagrams](experiments/service_dialogues/syntax.md).

[Question training and limits of replay](experiments/question_budget/README.md). More passes improved training imitation, with no corresponding improvement in test completion. Most of the test conversations require a write unavailable to the read-only policy.

[Question sources](experiments/question_sources/README.md). Matching values with the requests they follow improves exact revised arguments from 59.9% to 65.5% of 357 simulations when the evaluator supplies the questions. Those requests can reveal which fields were answered. Autonomous first read success is 9.5% versus 10.1%, an inconclusive change. On 4,201 original dialogues, correct first reads move from 30.0% for the parent to 29.8% and wrong reads from 4.45% to 4.17%. Keep the existing policy and demo.

[Partial answers](experiments/partial_answers/README.md). When the same joint question receives different parts of the answer, the learned update gets every required follow-up right on 92 of 357 test contexts. The fixed actor completes the exact first read in all orders in 30 versus 35 for a simple rule and zero for the previous policy. Explicit changes in field evidence add +2 [−5, 9] over current evidence alone. The extension loses eight successes on the original histories. Deferring to every prior nonempty choice preserves them but adds 30 unmatched questions. Keep the simulator. No promotion.

[Questions before the first read](experiments/earned_replies/README.md). Of 242 completed test paths, 173 followed at least one unasked plain request before the first call. Requiring an exact question for each reply, the field objective reaches 742 correct first reads after questions versus 720 for the earlier questioner. It gets 6 versus 8 on the 1,254 longer paths. The matched whole-question control gets 720 and 9, with 167 wrong reads versus 188 for field credit. The strict test fails to demonstrate greater depth. The separate disjoint-response simulation adds 86 single-request completions versus 83 for the earlier questioner, a difference of +3 [−5, 11]. No promotion.

[Conditional operation decisions](experiments/alternative_paths/README.md). A method can be correct even when its proposed arguments fail. Predicting them separately with additional evidence improved completion over the fixed selector. A second argument assignment had no demonstrated advantage. The optional [compressed read-only package](models/toolVSS/conditional-reads.npz) averages the three primary fits. It completed 136 versus 105 development paths and 242 versus 191 test paths. First wrong reads fell from 721 to 602 on test. Omissions rose from 3,289 to 3,357. The general candidate and demo remain unchanged.

[Decision costs](experiments/decision_costs/README.md) · [One owner table](experiments/decision_costs/README.md#owner-comparison). Three additional probability floors on four fixed policies expose the cost of incorrect reads and transactions. At 60%, revised read-only reaches 211.3 complete test paths and 751.3 wrong reads, compared with 160 and 839 for the general reference. It loses multi-call paths on development. No operating point selected.

[Interpreting arguments relative to the last call](experiments/operation_changes/README.md). The larger candidate sets and new assignment scorer make 44.3 of 45.3 newly solved read-only test paths possible. The policy also loses 10 earlier successes. Complete paths rise from 191 to 226.3, wrong reads from 721 to 867.7. On development the increase in completions is inconclusive. The explicit coordinates improve exact availability by 43 calls on test against a matched scorer but have no clear effect on complete paths. Unrestricted proposals solve 299 versus 225 paths with 87 versus 69 wrong transaction proposals. Keep the earlier policy. No change to the demo.

[Anticipating the next decision](experiments/earned_operations/README.md). On the same recurrent model, teaching a forecast of the next available action reduced wrong proposals from 570.3 to 521.7 and complete paths from 211 to 195.7 on test. At fixed volume the reset model improved ranking by 195.3 exact reads over the old ranking. The gain did not survive transfer to an online cutoff learned on training only. Keep the previous policy and stop tuning this selector. No new chat release.

[Read-only decisions on whole paths](experiments/request_on_path/README.md#when-is-a-read-worth-attempting). With system speech hidden, the same selector can price an incorrect read against waiting. Versus the original, complete paths rise from 77 to 105 on development and 160 to 191 on test. First wrong proposals fall from 716 to 593 and 839 to 721. Transactions are always deferred. Among 3,321 test paths requiring them, 2,185 already fail at a read. With recorded speech, test completions fall from 545 to 209. Keep this option only for offline read-only histories without system words.

[Request reader on the full path](experiments/request_on_path/README.md). The new reader prevents zero of the combined actor's 43 premature transactional proposals. None immediately follows a nonempty result. It preserves all 225 completions, with four proposal interceptions elsewhere and one lost correct intermediate call. Keep separate.

[What fact was requested?](experiments/request_effects/README.md) Keeping the architecture fixed, we changed the automatic training targets to recognize equivalent values and distinguish disclosure from confirmation. On test, 1,135.0 → 1,222.8 verified completions, 221.2 → 149.4 wrong or partial replies, 281.4 → 89.0 unsolicited replies across five fits. Increased completion is concentrated on times and decimals. Keep the compact first fit as an opt-in result reader. The agent still receives the service and observation, with no convincing improvement when the requested goal changes.

[Do two observations matter?](experiments/conditional_navigation/README.md) In every one of 164 test groups a fixed question could succeed if redundant questions were free. Avoiding them required both observations. A 97-parameter selector trained on automatically evaluated choices matched the exact planner. Both solved 164 groups with the goal supplied and 114 from text. Only 2 of 19 crossed groups passed both goals from text. Keep the planner and focus on identifying what the user wants.

[Natural branches](experiments/indistinguishable_openings/README.md#does-a-different-reply-actually-demand-another-move). With the prior text and question fixed, 111 of 117 structurally different next actions on test differ in the fields of the same operation. Only six pairs require a different question or direction. The available paired evidence cannot establish adaptive planning.

[Learning from a set of supported questions](experiments/supported_questions/README.md). Across five paired fits, 103.2 to 117.8 of 1,254 historically long test paths succeed under both simulated reply orders. Of the 14.6 additional successes, 11.8 use a single intervention. No clear improvement with two or more interventions. The overall strict test score fell and social exposure increased. Keep offline.

[Evidence for a whole operation](experiments/proposal_evidence/README.md). From 16,142 autonomous training attempts, 4,356 eligible decisions were available. At equal proposal count the checker gained 2.2 exact first operations on test but lost 8.2 on development. Even perfect ranking could recover no extra test paths with two or more prior interventions. Reject the checker.

[Identical openings](experiments/indistinguishable_openings/README.md). In 1,254 long test dialogues, 181 historical first actions were absent from the menus, identical observations force at least 57 more misses and the actors matched 122.2 first steps. Allowing independent alternatives with the same actors gives 177 unavailable, 33 inevitable misses and 392.2 matches. This measures the effect of the evaluation rule only.

[Learning a reply's meaning from training calls](experiments/answer_interpretation/README.md). A [source audit](experiments/value_origin/README.md) found an alternate wording for 266 of 394 missing arguments on a supplied-question panel. A learned table and a 5,569-parameter comparator raised mean exact first operations from 687.6 to 746.4 of 3,013 test paths requiring at least one exchange. Wrong proposals across the full panel rose from 340.2 to 355.6. Every new strict error came from a prior stop. [Replaying those changes](experiments/answer_interpretation/stops.json) identified 73 distinct test conversations gaining an exact proposal after a stop and 22 gaining a wrong proposal. All revised values in the 73 successes occurred in training calls. Keep the experiment offline.

[Learning from independent question sequences](experiments/independent_requests/README.md). In five paired initializations, allowing the same conditional routes for both policies, mean successes on the 1,254 historically long test paths rose from 65 to 74.4. Eight of 9.4 additional successes used a single intervention. Longer real sequences show no clear gain. Exposure on social inputs increased. Keep the original policy.

[Combining earned replies for assignment](experiments/answer_frame/README.md). Reversing two or more independent exchanges changed argument assignments in 157 of 485 shared nominations in a forced test. Reinterpreting earned replies together during autonomous use left mean completions requiring multiple interventions at 16.8 and increased wrong proposals. Keep this change offline.

[Forecasting the remaining questions](experiments/remaining_questions/README.md). On 1,254 longer test paths, joint prediction of method and requested fields at the opening improved from 425 to 586. Both trained policies completed the same nine paths. Among the 586 correct forecasts, 85 paths had every recorded choice available and 11 of those matched the first action. Keep the original offline policy. Alternative questions need an independent way to observe their consequences.

[Linking a value to the question that elicited it](experiments/matched_interventions/replies.md). With identical candidate values and a fixed action policy, both learned controls completed 724 of 3,013 test paths with interventions. Explicit links raise longer route availability from 250 to 261 relative to the paired control but completions fall from nine to seven. Of 261 attainable longer routes, 240 diverge at the first action. Wrong proposals increase. Keep the research reference.

[Earlier interpretation with observed history](experiments/observed_history/README.md#earlier-interpretation-with-observed-history). Without system speech, combining the two changes completes 225 of 4,201 test dialogues compared with 160 retained, 189 with earlier interpretation and 191 after retraining. Of the 34 added to retraining alone, one requires several calls. Wrong proposals rise from 839 to 1,052 relative to the retained policy, including 69 transactional errors. This replay still supplies later user messages after silence. Keep the original policy.

[Matching the action that elicited each user reply](experiments/matched_interventions/README.md). Starting with only the first user message, explicit intervention memory improved exact paths to the first operation from 630 to 689 of 3,013 test episodes with prior questions or confirmations. Only 9 of 1,254 episodes needing at least two succeeded. Swapping two eligible questions reduced next-step agreement from 44 to 32 of 140. The test leaves alternative continuations unknown and measures no complete conversation. Keep offline.

[Training with the history available at replay](experiments/observed_history/README.md). On the hidden test, matched training raises completions from 160 to 191 of 4,201 and increases wrong proposals from 839 to 966. Of 63 wrong transactional proposals, 39 occur where no call is due and 24 where the right call is unavailable. Visible completions drop from 545 to 396. Keep the earlier research policy.

[Identifying the result in focus](experiments/result_focus/README.md). Without system speech all four policies completed the same 160 of 4,201 test paths. Ignoring list position improved recognition with user replies from 351 to 473 of 1,636 retrospective links. The resulting policy reached only 361 linked decisions. Even when it identified the correct row, only 6 of 125 next operations matched fully. Keep the previous policy.

[Combined evidence](experiments/combined_evidence/README.md). With system text hidden the retained policy finishes 160 test paths, early interpretation 189, and both vetoes on early interpretation 100. Errors reached fall from 839 to 289 for the combination. Even perfect selection among the offered operations can finish only 335 paths without system text. Keep the same research reference.

[Local observations and delayed credit](experiments/local_frames/README.md). First operations with all original follow-ups earned in order reached 1,195 using immediate credit and 1,038 using backward credit. These are simulated first operations. On 293 forced comparisons, recomputing only after a surprise did not improve the initial question ranking. No release.

[Dependence on language and system speech](experiments/language_core/README.md). Full, empty and learned inventories complete 545, 508 and 521 test paths. With system text hidden but matched service results retained, 153 of 545 survive and seven other paths complete. Only 18 of 281 multiple-call successes survive. An apparent temporal meaning learned from a single reference breaks under six of seven reference weekdays. See the [frame analysis](docs/specs/DS/DS38-predictive-navigation.md#local-frames-and-identifiability).

[Shared names before assignment](experiments/shared_names/README.md). Early reinterpretation gains 60 net complete paths but increases errors. Late interpretation changes no test decision. Keep the existing research policy.

[Evidence before assignment](experiments/evidence_paths/README.md). At the retained policy's first divergence 2,014 test calls lack at least one value under its role. In 505 all missing values occur in observed sources, sometimes after conversion. At these first divergences 795 of 2,435 values match compared with an expectation of 275 using other dialogues' values for the same method and role. Dropping the token support check still covers 505 calls. Test the projection from expression to canonical value upstream of action selection.

[Choosing argument combinations](experiments/assignment_space/README.md). Holding the selected operation and timing fixed leaves at most 96 recoverable paths beyond 545 of 4,201. One learned distribution over observation sources produced different separate and joint assignments once in 7,977 proposals. Both decisions completed 524 paths and increased first wrong proposals from 1,177 to 1,203. Reject both. [Paired results](experiments/assignment_space/results.json) · [Sequential replay](experiments/assignment_space/replay.json) · [Role dependence](experiments/assignment_space/variation.json).

[Choosing a complete transition](experiments/joint_transition/README.md). The learned scores-only selector improves strict test paths from 498 to 545 of 4,201. It also increases first wrong proposals from 1,049 to 1,177 and isolated social exposure from 50 to 199 of 5,000. Retain the compact head offline. Additional binding evidence reduces the two error counts to 642 and 12 but yields 495 complete paths. [Perfect selection](experiments/joint_transition/coverage.json) could complete 797 paths with one assignment per method and at most 1,326 using existing per-role alternatives. For 4,052 calls the right method appears without all needed values. [Paired results](experiments/joint_transition/results.json) · [Sequential check](experiments/joint_transition/replay.json).

[Learning whether to ask](experiments/ask_or_wait/README.md). Two continuations at 3,574 training opportunities yielded direct supervision for a small decision model. It gained 117 strict paths on development and six on test, while adding 24 and 19 first wrong proposals. Reject both learned variants. The history score orders productive questions ahead of unproductive ones in 77.69% of comparable test pairs. Its probabilities substantially overestimate success when transferred. A perfect decision at this first menu could gain only 47 test paths. [Scoring](experiments/ask_or_wait/results.json) · [Transfer](experiments/ask_or_wait/transfer.json) · [Distance from the recorded path](experiments/ask_or_wait/distance.json).

[One structured clarification](experiments/one_clarification/README.md). A simulated choice on a single missing mandatory role raises strict paths from 498 to 525 of 4,201 but increases first incorrect proposals from 1,049 to 1,197. Reject automatic interruption. In 552 of 889 questions the required option was unavailable. Of the 247 choices returned, 141 led immediately to a wrong call. The same tradeoff remains when omitted schema defaults are accepted. [Paired scores](experiments/one_clarification/results.json) · [Replayed defaults](experiments/one_clarification/defaults.json).

[Grounding finite public roles](experiments/contract_grounding/README.md). With the target role excluded from training votes, the broad relation rule raised complete paths from 492 to 513 on test and 272 to 305 on development, but increased wrong development proposals by 14. The retained conservative rule reached 498 and 275 while reducing errors on both panels. Reverting hotel additions removes all six test gains. The conservative rule added no values on unseen test field names. The broad rule found 130 correct of 180 such additions, with unresolved polarity and scope errors. [Counts](experiments/contract_grounding/results.json) · [Concentration](experiments/contract_grounding/concentration.json).

[History at a change of service](experiments/episode_boundary/README.md). Shortening only the destination history lost 27 complete test paths and 12 development paths. All three conditional local scores stayed fixed. Keep full history. The current grid lacks at least one value in its required role on 539 of 3,678 local calls under the recorded method. Supplying all arguments to correctly nominated local calls yields 566 complete paths in a diagnostic replay, compared with 859 when doing so at entry alone and 492 observed. Focus on argument evidence when entering a service. [Scores](experiments/episode_boundary/results.json) · [Reference-assisted limits](experiments/episode_boundary/limits.json)

[Grounding user expressions at service entry](experiments/grounded_entry/README.md). With frozen neural weights, calendar interpretation and observed phrase associations improved complete paths from 305 to 484 of 4,201 on test and 125 to 283 of 2,482 on development. Removing associations dependent on individual accompanying argument values produced 492 and 272 paths. Retain the filtered variant offline for fewer wrong proposals on both sets. Premature and transactional mistakes remain. Both speakers' text still comes from the recorded path.

[Argument sources and first disagreement](experiments/argument_sources/README.md). With the same learned parameters, evidence from answers, confirmations, explicit units and public defaults brought exact local operations from 1,773 to 2,114, errors from 1,229 to 1,095 and exact post-entry sequences from 640 to 817. Replaying from the first user message with results released only for matching proposals, 10 of the 341 gains survived. Complete call paths rose from 296 to 305 of 4,201 on test and stayed at 125 of 2,482 on development. Both speakers' messages remain recorded. Track the first disagreement alongside conditional accuracy and target entry evidence before scaling.

[Task membership](experiments/active_goal/README.md). A learned continuity test preferred the native history for 93.38% of exchanges across services, falling to 54.11% when the operation and last exchange were held fixed. SODA exposure fell from 461 to 3 of 5,000 at a cost of 31 recorded disclosure hits. Keep the goal separate from the available actions.

[Question relevance under service removal](experiments/question_value/README.md). At equal paired coverage, learned precision fell 3.53 points [−4.53, −2.55] relative to a product of confidence scores. Reject the learned estimator. The product still proposes a different service question when the necessary service disappears in 90 of its 430 live hits.

[Anticipating the next explicit user disclosure](experiments/next_disclosure/README.md). Conditioning the ranking of mandatory fields on the actual prefix raised test hits from 836 to 1,004 of 1,894 and reduced repeated coordinates from 172 to 49. Swapping decisions across 247 matched pairs dropped joint success from 81 to 9. A forced question would reach 72.48% of isolated SODA messages. Keep the ranking separate from permission to ask.

[Locating a destination before the first operation](experiments/first_operation/README.md). Anticipating the next logged method on earlier turns raised pre-entry accuracy by 23.99 points [22.09, 25.84]. First operations with no premature proposal changed from 1,039 to 1,026 of 4,201. Retain the destination estimator for research. Missing evidence limited 1,856 of 3,027 correctly timed method choices.

[Learning with incomplete observations](experiments/incomplete_memory/README.md). Hiding earlier machine values during half of training improved speech-only dependent pairs from 34 to 46 of 400, at the cost of 30 more incorrect proposals overall for 33 more exact proposals. With full observations the test lost three exact operations and gained 14 errors. Retain the previous model.

[Paired histories](experiments/paired_histories/README.md). With the last exchange held fixed and an earlier name changed, both calls were exact on 136 of 400 test pairs using earlier machine values and 34 without. Under the latter condition the relevant names were available on 246 pairs yet selected on only 54.

[Revisable dialogue state](experiments/revisable_state/README.md). Letting the same network revise inherited values raised exact test operations from 1,718 to 1,773, while wrong proposals fell from 1,341 to 1,229. On whole trajectories with recorded prefixes the increase from 624 to 640 has an interval touching zero. Preserve the [research weights](models/toolVSS/revisable-state.zip) and keep the demo unchanged.

[Choosing which observations to use](experiments/operation_choice/README.md). Holding the scorer fixed, optional access to edits added 31 correct and 14 incorrect test operations. Against the previous checked system, errors grew by 35 for the same gain in correct calls. The exact operation was among the candidates for only 1,662 of 3,678 test calls. Keep the demo unchanged.

[Quoting new arguments from earlier text](experiments/text_witnesses/README.md). All 50,623 recorded training calls taught a source pointer. It recovered 74 of 166 available novel values on test. Automatic insertion gained 52 exact proposals and lost 60, with 90 additional wrong proposals overall. Keep it offline.

[Reusing evidence under new field names](experiments/role_transfer/README.md). An additional 138 correct assignments yielded 53 exact local operations on test. Wrong proposals also rose by 48 without the evidence check. With the check, test gained 42 exact operations and development gained one. Open text remains unresolved.

[Does the model know what it is missing?](experiments/obligations/README.md) Equal-coverage ranking improves from 990 to 1,266 exact proposals out of 1,435. Refusing all doubtful moves loses 88 exact trajectories. Keep the check offline. The [source audit](experiments/trajectory/reader-results.md#what-the-syntax-reader-may-be-losing) separates missing circuits from unsupported fields.

[Reader cost and transfer](experiments/trajectory/reader-results.md). On the same 3,084 surfaces spaCy-direct ran 8.15 times as fast as rVSS. All 46 correct brainVSS calls were also correct with spaCy on the small panel. On the complete populations training with spaCy and predicting with rVSS changed exact local recovery by −0.22 and +0.79 points. The latter came with more wrong proposals. Use spaCy for offline preparation and test the intended reader before deployment.

[Movement and argument grounding](experiments/trajectory/README.md). Training on 125,643 recorded next decisions without act labels improved paired movement recognition with older text. Grounding dates and clocks in a supplied frame improved exact test proposals from 19.91% to 42.28% with the same movement decisions. Only about 52% of emitted local proposals agree exactly with the record. Keep the [experimental ZIP](models/toolVSS/trajectory.zip) offline. The principal loss remains evidence outside the candidate set.

[Attributing disclosure to the right observation](experiments/effects/provenance-results.md) cut unsolicited deliveries in each of five paired fits on both populations. The average complete response count stayed close to the earlier model. The first archived fit lost 9 and 28 complete replies respectively. Keep this as an experimental supervision rule.

[Local mention links and quoted results](experiments/effects/linked-results.md). Ten GPU fits on 49,531 automatically labeled turns improved the complete requested set on schemas absent from fitting. At the first initialization, preserving the exact separators of retrieved values helped delivery on 555 of 699 paired position changes versus 292 with independent punctuation prediction. It also allowed more unsupported selections to reach the user. Retain as an opt-in tool result session.

[Source selection](experiments/doors/README.md). A single referential link failed the response and retraction criteria. [Retraining the original timeline-aware selector on the revised labels](experiments/e72_support/evidence-labels.json) improved complete primary pairs by 10 points, lost 16 earlier sessions, and left ordinary SODA replays unchanged. No general chat promotion.

[Conditional clarification](experiments/effects/branching.md) exercises every public choice through the same verified consultation. With a simulated cooperative chooser, the two populations gained 12 and 18 exact deliveries alongside 14 and 19 incomplete or wrong ones and 6 and 13 unsolicited menus. The second observation alone recovered 3 and 5. Keep this out of chat and stop adding depth.

[Restricted Boolean teaching signal](experiments/effects/README.md#current-result-across-initializations) from the uploaded [labyrinthVSS kit](side-experiments/labyrinthVSS.zip). Five paired initializations gave +3.95 and +1.82 percentage points in complete verified delivery across the same two populations. Most gains were on familiar schemas. The [archived comparison and simulator](experiments/effects/boolean.md) were checked separately. Keep the label change as an optional toolVSS method. No separate strategy is registered.

[Echo supervision](experiments/effects/README.md#does-a-repeated-reference-to-a-field-improve-the-teaching-signal) changed only the automatic training targets. It taught the model to select 126 of 224 requested Boolean fields, previously zero. On 1,007 requests correct deliveries stayed at 468, wrong answers rose from 98 to 167, and unsolicited replies rose from 156 to 308 on 2,890 other turns. Retain combined.

[Increasing the width of the toolVSS projection](experiments/effects/README.md#does-increased-capacity-help) from 329,633 to 2,826,625 parameters with the same automatic targets and updates did not improve verified replies. Correct deliveries fell from 468 to 459 of 1,007 requests and unwanted deliveries rose from 156 to 252 of 2,890 turns. Retain the smaller variant.

[Learning destinations from observable changes](experiments/effects/README.md) keeps the toolVSS name. Training on transcripts and logged effects reproduced the weights and 10,426 predictions after stripping dialogue annotations. On 1,007 reserved requests, local evidence alongside public descriptions changed complete values from 615 to 622 and correct verified responses from 465 to 468. The primary difference remains inconclusive. Wrong deliveries fell from 121 to 98, with more abstentions and worse recovery of multiple goals. The earlier supervised comparison remains separate. [Automatic protocol](experiments/effects/automatic.md) · [Local packs](models/toolVSS) · [Measurement of the teaching signal](experiments/effects/signal.json).

[Transporting an observed value to a different role](experiments/transport/README.md) kept the proposal policy unchanged. The learned relation added 17 exact operations in 7,666 on a reserved split, none on new services. It added three in 13,239 on the prior test split. Even with the number of missing links supplied, ordering failed on most unseen services. No promotion. [Paired estimates](experiments/transport/dev.json) · [Transfer diagnostic](experiments/transport/test-rank.json).

[From a trajectory to a proposed operation](experiments/discourse/README.md) uses all 42,297 recorded user turns of the SGD test split. Exact method and argument recovery rose from 5,543 to 6,571 out of 13,239 calls with the full prefix. False proposals rose from 411 to 644. Of 6,668 misses, 4,327 were unavailable in the projected space. Keep the local dialogue candidate unchanged. [Reproduction](experiments/discourse/method.md) · [Measurements](experiments/discourse/results.json).

[Can we infer a map before seeing the destination?](experiments/navigation/reconstruction.md) Active replay plus four recorded walks recovered the observable dynamics of all 128 hidden maps. Every passive run needed missing evidence. A fixed path met the optimal deadline on 2/64 pairs. Time, current signal and progress sufficed on 47. Navigation with the reconstructed maps succeeded on all 64. These deterministic finite systems require at most one extra bit to remember the branch given a precomputed policy for each pair. The destination was supplied.

[Geometry of the finite navigation problem](experiments/navigation/geometry.md) derives binary predictive coordinates and recovers the full set of optimal moves from them. This is a verified known-map construction, with no language training.

[Does the test require a change of plan?](experiments/navigation/README.md) A fixed sequence succeeds on all 300 solvable single-item catalog presentations without a learned policy. Exclude these results from claims about navigation. The new offline checker can reject a panel before training.

[E83 · Multiple goals in one turn](experiments/e83_composition/README.md) composed verified memory operations under the same E81 projection. Both answers and references were right under all orderings in 332/400 controlled scenarios. A single-result policy could not meet that criterion. Reasoning stayed at 455/912. The local CLI includes a correction failure.

[E82 · Destination sets](experiments/e82_destinations/protocol.md) tests projection to sets of requested fields followed by exact evaluation over previously returned service records. [E81 · Navigation](experiments/e81_navigation/README.md) separated a learned effect from the probability of a path. The learned effect improved a controlled memory test and hurt the selected social cases. [E80 · Dialogue memory](experiments/e80_context_graph/protocol.md) tests access to evidence and [chronology](experiments/e80_context_graph/intervention.json). [DS38](docs/specs/DS/DS38-predictive-navigation.md) gives the common hypothesis.

[E79 · What can the bot say?](experiments/e79_prior_statement/README.md) offers a structural explanation for the limited effect of classifier work. On the two conversation cohorts, both the review and research versions returned fixed material on every turn. Forcing the available memory and inference tools separately found no dynamic value or proof in these ordinary sessions. The history classifier improved conditional reaction agreement by 0.49 points. See [DS37](docs/specs/DS/DS37-conversation-state.md) for the architecture and the distinction between representation, construction, choice and user experience.

[E78 · What survives a clarification?](experiments/e78_answers/README.md) found that none of 22 fixed question and reply pairs changed output across different initial user messages. Of 503 possible transcript continuations, 12 followed the exact bot question. [Complete cases](experiments/e78_answers/aligned.csv) · [Results](experiments/e78_answers/probes.csv) · [38,374 training windows](experiments/e78_answers/tables.json).

[E77 · Answering the bot’s own clarification](experiments/e77_open_turn/README.md) executed the complete user request, choice, correction and second field. E73 completed 0/200 sessions, explicit state with learned selection 61/200 and a diagnostic excluding impossible operations 200/200. The extra E76 cue caused false selections. On natural SGD messages the learned scorer recovered 500/802 choices, as did simply accepting a uniquely supported mention. [Transcripts](experiments/e77_open_turn/examples.csv) · [Audit](experiments/e77_open_turn/audit.json). This is a read-only catalog task.

[E76 · Interpreting a short reply](experiments/e76_open_move/README.md) raised user-act set accuracy from 82.36% to 94.61% when the corpus supplied the previous system act types. The same network with lexical features and state scored 94.80%. Test explicit pending questions and binding from the bot's own actions next. This is an interpretation result. [Examples](experiments/e76_open_move/examples.csv) · [Protocol](experiments/e76_open_move/protocol.md) · [Controls](experiments/e76_open_move/secondary.json).

[E75 · Evidence for persona facts](experiments/e75_persona/README.md) reduced unrelated persona answers from 81 to 3 of 5,251 on CLINC, at the cost of 20 of 121 correct persona calls. It changed 49/5,000 fresh SODA replies. Keep it experimental. [Actual text](experiments/e75_persona/soda-changes.csv) · [Counts](experiments/e75_persona/intents.json).

[E74 · Cited reactions](experiments/e74_topics/README.md) trained on 214,156 SODA examples and changed 1/2,000 isolated replies and 0/200 turns in new dialogues. A hypothetical reflection repeats a self-insult as an assertion about the user. Keep thresholds fixed and stop. [Delivery](experiments/e74_topics/delivered.json) · [Diagnostics](experiments/e74_topics/diagnostic.csv).

[E73 · Grounded attributes](experiments/e73_grounding/README.md) improved strict simulated triples from 65 to 630 of 768. In 96 source omissions toolVSS volunteered its own name. Scanning all 25 archived SODA test modules found no request this narrow identity tool could answer from that speaker's assertions. [Sources](experiments/e73_grounding/natural-claims.csv) · [Examples](experiments/e73_grounding/examples.csv).

[E72 · Selecting a source](experiments/e72_support/README.md) improved paired simulated recall and withholding from 80 to 928 of 1,280, with 208 unsupported returns and a wrong name in all 40 age questions. No change in 200 SODA replies. Keep the optional scorer separate and require stronger evidence before answering. [Examples](experiments/e72_support/examples.csv) · [Protocol](experiments/e72_support/protocol.md).

[E71 · brainVSS evidence matching](experiments/e71_brain_similarity/README.md) tested five retrieval methods without an external language encoder. Direct message-star ranking kept 91 of 192 exact-field matches before rejection. The matching nominal subtrees were identical in all 192 in a label-assisted inspection. No alternative beat the existing intent policy or the original E54 hit count on unseen wording. The common memory cutoff rejected all single valid sources in the three bound variants. Keep both candidates unchanged. [Twenty differences](experiments/e71_brain_similarity/examples.md) · [Reproduction](experiments/e71_brain_similarity/reproduce.md).

[E70 · frozen MiniLM for retrieval only](experiments/e70_semantics/README.md) improved both-owner recall from 96 to 183 of 768 new sessions. E60 gained 13 targets and triggered 18 extra false activations. Nearest events gained 1,600 literal top-five hits overall, but lost 24 on 1,308 unseen heads. The [matched source-removal check](experiments/e70_semantics/README.md#memory-when-the-fact-is-missing) exposed 384 unsupported memory citations in 1,536 questions with vector lookup versus zero with exact lookup. No policy was retrained or promoted.

[Current plan](PLAN.md) · [Latest local candidate](experiments/e66_reactions/README.md) · [20 blind conversations](experiments/e66_reactions/review-20.md)

[E67 and E68](experiments/e68_roles/README.md) tested follow-up questions. Neither structural variant retained half the original questions. [Review 20 changed replies](experiments/e68_roles/pooled/new-questions.md). E66 lets the classifier choose among reactions of the same sign. It retains the E63 controls and still misses conversational context. [E54](experiments/e54_expect/README.md) stopped at stage 5. The gain on literal consequences did not carry over to the next reply. [20 failures](experiments/e54_expect/stage5-examples.md). The [initial dialogue plan](experiments/e50_dialogue/README.md) and [E49 evidence checks](experiments/e49_controls/README.md) remain available.



Free generation stopped after [E36](experiments/e36_lexical/README.md) at
36 modules. The public demo stays on E29. The [first joint local strategy](experiments/e42_toolvss/README.md)
uses the same Python session interface as wireVSS. It learns which legal
operation to execute, sees its result and can choose again. The packaged
decodeNL is the unchanged E29 Python decoder.

| Run | Question | Finding |
|---|---|---|
| [E38](experiments/e38_dialogue/README.md) | Can the model keep the two participants apart? | Both correct in 72/100 short simulated sessions. |
| [E39 and E40](experiments/e39_options/README.md) | Can it choose among 26 SODA replies? | Only three options used in the original mix. Balancing diversified choices at a cost in exact matches. |
| [E41](experiments/e41_route/README.md) | Does the available evidence change the action? | All three simulated states correct for 100/100 restaurant records after forced inspection. |
| [E42](experiments/e42_toolvss/evaluation.json) | Does the joint model still work when inspection is optional? | 100/100 restaurant triples. Both owners correct in 72/100 ordinary memory sessions and 9/100 with unfamiliar question forms. |

The [v1 training set](dataset/toolVSS/v1/manifest.csv) has 14,845 executed
turns. A turn can include several calls. This count measures neither unique
dialogues nor conversational quality. The local model still repeated “Why?”
for a greeting, thanks and a farewell. [Reproduction and limitations](experiments/e42_toolvss/README.md).

### Reasoning during toolVSS data preparation

[E43](experiments/e43_inference/README.md) adds a compact WordNet companion
and typed inference over rVSS output. The controlled forward and reverse
classification check passed in 99/100 pairs with the graph, 0/100 without.
The [proof](experiments/e43_inference/proof.json) connects an ownership
statement to a mammal via five taxonomy links.

[E44](experiments/e44_discovery/README.md) uses deduction before seeing
reference answers. Multi-edge proofs added 92 supported ConceptNet rows
(31 distinct relations) to 48 direct matches. Separately, the VM replayed
1,000 synthetic examples in 500 pairs with swapped facts. They share one
call pattern and test the operation only. The E42 model and public demo
are unchanged. The next evaluation must require choosing among competing
actions, including cases with missing or conflicting evidence.

[E45](experiments/e45_meaning/README.md) checks whether a paraphrase or a
short answer means the same thing in context. Raw VSA cosine preferred
role reversals to passives on average. Normalizing roles recovered all
1,000 passive variants. Checking the question and proof also accepted all
1,000 correct fragments and rejected 4,000 controlled near misses. These
are transformations of the 500 E44 pairs with just three verbs.

[E46](experiments/e46_proofs/README.md) uses the same pairs to compare
blind discovery, correct hints and misleading hints. The reference can
only prioritize a branch. Every trace replays on fresh facts without a
hint. None of the 1,000 false hints changed the certified answer. Changing
the question shortened the proof from five operations to three. A global
uniqueness check blocked 1,000 otherwise valid but ambiguous proposals.
The [archive](dataset/toolVSS/proofs-v1/manifest.csv) adds annotations to
existing examples. It contributes no new independent dialogue sessions.
The next test should measure how often unrelated real prompts admit a
justified solution and how often the model selects it without guidance.

### Learned calls and their limits

[E47](experiments/e47_soda/README.md) found zero complete E46 routes in
6,929,113 SODA transitions under the strict grammar. That grammar accepts
only a tiny fraction of the archived input shapes.

[E48](experiments/e48_reasoning/README.md) trains toolVSS on the
[v2 mixture](dataset/toolVSS/v2/manifest.csv). Its 14,757 examples
include reasoning, social responses, noun follow-ups, memory and catalog
queries. The same weights picked the intended group on 35/40 controlled
tone prompts, falling to 0/40 with cue information masked. Direct emotion
observations covered only 161/5,427 GoEmotions test comments. The original
reasoning evaluation scored 455/912. The local checkpoint is experimental.

[E49](experiments/e49_controls/README.md) tests whether output depends on
the tool result. Swapping the hidden catalog field changed the answer
correctly in 99/100 trials. Removing the two class facts caused withholding
on 240/240 prompts. Storing unanswered user turns fixed 18 lost-context
cases. For five additional single-sense classes both variants passed in
94/97 multi-turn pairs. The ambiguous-species results remain separate.
Read the [actual call trace](experiments/e49_controls/session.json).

## Earlier free dialogue experiments

The main question is whether a visitor would want to keep talking to the chatbot.
The comparison covers three generators. No tools, retrieval, external text embeddings or
handwritten answer selection run inside them. A local judge only sees generated dialogue.
Training and test data, model weights, jobs and results have separate records below.

## Review guide

**[The E29 test release is live](https://ml-circuits-research.github.io/nlu-demo/?v=281656d).**
[GitHub Pages build 281656d](https://github.com/ml-circuits-research/nlu-demo/commit/281656d78351ac9b415664d3a9abadb8f0860a1e)
served the expected archive fingerprints and passed the Chromium session test at
07:43 CET. All six predictors completed eight passes at 06:19 CET. The [experimental browser
release](models/e29/release.json) contains wireVSS 12, pointVSA 12 and circuitVSS 6.
They were selected for comparable size before training. Use wireVSS first.
Coherent, nonrepetitive small talk remains unresolved. See the [measured
results](#measured-results) for completed panels, the [30 anonymous A/B pairs](experiments/e29_facts/blind-30.csv)
for human review and the [generator](experiments/e29_facts/blind.py) for sampling.
Use A, B, tie or neither per row. No score enters training.

### Results relevant to the demo

* E29 ran from 23:01 to 06:19 on one GB10. Each model had 109,216 updates.
  wireVSS 12 improved on SODA development from 2.629 to 2.586 action perplexity
  and from 89.28% to 91.96% correct-history preference. In the same comparison,
  pointVSA 12 went from 79.28% to 75.88% and circuitVSS 6 from 73.61% to 69.90%.
  The reference answer is supplied in this task. Model-dependent copy choices
  and vocabulary coverage can affect its score. A correct history is easier to
  recognize than an appropriate answer is to generate.
* All six training losses declined. The two direct point objectives lost
  held-out cosine by pass 8. This is consistent with overfitting or a change
  in the training distribution. The data do not establish a capacity ceiling.
  Depth alone does not yield a consistent benefit.
* The first three science choice tests (ARC-Easy, ARC-Challenge, OpenBookQA)
  are close to the uniform baseline. Do not infer broad factual understanding.
  An unknown candidate label here concerns a held-out answer. The zero-unknown
  check covers E29 training only.
* [Browser parity](models/e29/parity.json) matched 45/45 outputs in text and
  serialized SOP including one empty pointVSA prediction. The final Chromium
  test exercised all three modes, spelling, both readers, ratings, reset, mobile
  width and transcript export. Node also exercised all six model/reader combinations.
  Input guards can make browser results differ from raw Python free generation.
* In the [reader comparison](experiments/e29_facts/readers.json) on 131 social
  turns, rVSS and brainVSS agreed on 118 readings after resolving local wire IDs to
  relative offsets. They gave 110 identical nonempty replies. With the same full
  sequence of readings, 100/100 agreed. Comparing stored spaCy readings against
  rVSS gave 99 equal readings and 83 identical nonempty replies. These are
  agreement measures. A small difference early can affect subsequent history.
* In the radio studio session all three readers extracted “My hands are shaking.”
  The inappropriate approval came from predicted clauses already containing
  “great” and “glad”. The realized reply was “That's great! I'm glad you like it.”
  The same second sentence occurred in all four answers. See the [trace](experiments/e29_facts/studio.json).
  An appropriate reaction is a prediction issue in this case. decodeNL realized
  the predicted words. Other failures need their own diagnosis.

### Ten-turn review of the released models

The local anonymous evaluator chose wireVSS over the other two candidates in
all 20 scenarios. It marked a first clear conversational breakdown on turn 1 in
12 wireVSS sessions, on turn 2 in six and on turn 3 in two. None of the 60
dialogues across the released models reached the end without a breakdown.
The turn-six surface constraint passed in 12/20, 11/20 and 8/20 conversations for
wireVSS, pointVSA and circuitVSS respectively. A brief irrelevant answer can
satisfy a length limit. Treat these judgments as one model's assessment. The
visitor and judge use the same local LLM in independent contexts. The same first
prompt is followed by adaptive messages. Ranking rationales sometimes overstate
the better of three poor options.

For example, on the first pottery-class message, wireVSS assumed distress and
asked about an exhausting week. The visitor corrected that reading, mentioned a
collapsed bowl and later expressed enthusiasm. The bot then introduced unrelated
names. See the local transcript in external-data/wirevm/e30/anonymous.csv,
the per-scenario grades and the [scoring protocol](experiments/e30_review/README.md).
The direct wire model remains the default to make testing possible. The
conversational quality objective remains open.

The other three depth variants have also finished the same 20 scenarios each.
Across all six models the first breakdown was marked at turn one 93 times,
turn two 24 times, turn three twice and turn four once. The 120 dialogues
share 20 scenarios. These are dependent judgments and a single evaluator
can be sensitive to presentation order.

### Does E29 track who a name belongs to?

A local trace of the published reader and predictor reproduced a six-turn
failure reported by a visitor. Both name assignments were present in separate
readings. The same source position supplied a name for two different owners.
On the last turn all five previous exchanges were still present (72 of 88
positions used before generation). The predictor copied a name from the prior
correction. Correcting a typo gave the same six replies. The private transcript
is excluded from this repository and from training.

A separate [role check](experiments/e36_lexical/roles.mjs) uses eight new name
pairs, both assignments and both statement orders, with a fresh session for
each possessive question. On [64 generated replies](experiments/e36_lexical/roles.json)
the expected name alone among the two candidates appeared for 5/32 visitor
questions and 19/32 assistant questions. Only one of 32 paired contexts passed
both string checks. Even that pair failed a reading of the actual sentences.
The bot claimed the visitor's name for itself and then described a radio station.
Manual inspection found no context where both answers correctly assigned the
roles. This exploratory panel followed a reported failure. Do not infer a
population error rate, or a general limit on VSA, from it.

### Can session tools resolve the name example?

The [E37 audit](experiments/e37_planning/README.md) checked every legal
context lookup followed by a halt on a retrieved wire. On 64 questions
both names were reachable. After four newer statements about other names,
neither was reachable with the default four-statement limit. Raising that
limit to six recovered both in all 64 cases. This is an upper bound for
two calls. The planner must still choose the right owner and reference.
The [E37](experiments/e37_planning/summary.json) precursor to toolVSS answered both questions
in 4/32 and 2/32 paired contexts across seeds. The alternative managed 0/32 in both.
The output was a selected literal. E38 adds explicit turn attribution and
tests execution through the final sentence.

### Can a conversation reveal the underlying tool calls?

The [SGD audit](experiments/e37_planning/README.md#discovering-candidate-calls-from-replies)
examined 164,982 assistant turns including 50,623 annotated service calls.
Proposals used text and records from disjoint dialogues. Annotation checks
retained 1,671 initial required-only queries matching all supplied arguments
and an output field, plus 499 later references to the same record.
These are evidence pointers. No end-to-end SOP plan was validated on SGD.
The 27.4 seconds measured the offline audit and evidence export only.

### What changed in actual chat?

In the 512 SODA sessions, moving from pre-curriculum wireVSS 6 to E29 wireVSS 12
reduced full-answer repetition from 12.60% to 3.22% on 1,024 follow-ups. The ten most
common answers fell from 46.68% to 11.85% of all nonempty replies. But repetition of
at least one earlier sentence rose from 14.94% to 17.97%. The paired 95% session
bootstrap intervals for these two repetition changes are [−11.52, −7.23] and
[+0.20, +5.86] percentage points respectively. New-detail overlap fell from
2.34% to 0.89% on 896 eligible turns. Short-answer recall fell from 92/100 to
73/100. The old tone templates recognized zero of the final wire12 replies,
so zero counted conflicts there provides no evidence of appropriate emotion.
These contrasts combine changes in inventory, data, training duration and depth.

The 13 choice tests are complete. On HellaSwag, wireVSS 12 scored 24.88% versus
25.00% uniform and 29.51% for local GPT-2 small. One or more answer choices needed
an unavailable field action on 7,954 of 10,004 scored items. On the remaining
2,050, wireVSS 12 scored 28.20% and GPT-2 small 33.76%. The covered subset may be
easier. On BoolQ, 62.30% for wireVSS 12 is essentially the 62.27% majority answer.
These results offer little evidence of broad semantic generalization.

### Does wireVSS use previous messages?

[E35](experiments/e35_coherence/README.md) held the final user message fixed.
With equal-length earlier exchanges and identical target actions, wireVSS 12
preferred the true history in 73.50% of 932 comparisons (95% interval 70.49–76.29%).
Its free replies shared a specific term with the current message 46 times in
1,536 turns, compared with 9 after shuffling and 284 in reference replies.
Replaying generated wires reproduced 143/143 inspected rare literal choices
before decodeNL. In 77 the winning literal had less than 1% of the lexical
probability mass. Only 1/131 E29 rVSS social replies reproduced an entire old
E18 practice formula. This leaves lexical learning as a testable hypothesis.

### Morning follow-up · E36

The [exact E26 protocol](experiments/e36_lexical/wire12-8-prior.json) on a separate
test split holds the last message fixed. E29 wireVSS 12 prefers the earlier
exchange in 1,970/2,633 original pairs (74.82%) and 2,180/2,918 with expanded
coverage (74.71%). The E29 development swap also replaced the current message.

The [matched lexical experiment](experiments/e36_lexical/README.md) ended
at 36 modules on 15 December. Both arms started from wire12-8. After 19,551
updates the control and learned codes recovered 17 and 28 details out of 896.
With the final message fixed, earlier-history preference was 79.04% and 79.40%.
Both paired intervals include zero. The two-order blind review favored
the control 41 to 21, with 53 judgments changing across orders. No more
free-generation training is planned. The public E29 demo stays frozen.

A separate [pointVSA test](experiments/e36_lexical/point-candidates.json) found
the supplied literal among 10 alternatives in 2,191/7,142 slots, compared
with 1,940/7,142 at rank one. The test supplies reference history and slot
addresses. It does not determine the plausibility of other complete responses.

### First E36 readout · three modules

At 1,632 matched updates on 21,715 dialogues and 1,975,506 wires,
[training loss](experiments/e36_lexical/training-01.json) averaged 1.02238
for fixed and 0.87733 for B16. Lower training loss did not translate into
a clear chat gain. The [paired comparisons](experiments/e36_lexical/paired-01.json)
found 27 vs 26 new details out of 896 and 74.57% vs 74.44% earlier-exchange
preference on the E26 subset. Both paired intervals include zero.
[Fixed](experiments/e36_lexical/fixed-01-quality.json) and
[B16](experiments/e36_lexical/learned-01-quality.json) scored only 15 and 22
out of 100 on exact short recall. The starting model scored 73. This early
drop on both arms merits tracking through the dialogue-only pass.

The [first blind presentation](experiments/e36_lexical/judgment-01.json)
gave fixed 52 wins and B16 45, with 11 ties and 23 rejected pairs.
The judge favored position A in 79 decisions, position B in 18. With the
[order reversed](experiments/e36_lexical/judgment-01-reverse.json), model wins
were 51 and 44. [Order-stable scoring](experiments/e36_lexical/judgment-01-stable.json)
kept 23 fixed wins, 18 B16 wins, 11 ties and 11 rejections. The other 68
changed verdict. The paired net preference interval runs from −16.67 to +10.30
percentage points. We added the order check before stage 12. A switch now
also requires a stable positive preference. [30 masked pairs for independent
review](experiments/e36_lexical/blind-01.csv) are available. No votes affect training.

### Where is information lost?

An [earlier round-trip control](experiments/e19_circuits/README.md) recovered
255/262 fully representable reference replies at 8,192 dimensions and 262/262
at 16,384. There were 354 replies in total. All seven within-inventory errors at
8,192 involved more than 40 wires. Increased dimension did not improve masked
chat scores in that experiment. These are earlier models with a different inventory.

For a unit target and a single unit prediction, minimizing expected cosine
distance favors the normalized conditional mean when the mean is nonzero.
If several plausible replies have incompatible structures, their mean direction
can unbind into a mixture of fragments. This is a hypothesis about the observed
failures. A weak context representation or limited model capacity could also
produce generic or incoherent answers. The reference-point control bypasses the
predictor and therefore cannot validate a particular explanation for its errors.

### Next decisions

Prioritize failures that change meaning and persist across turns. The next
controlled comparison should separate more distinct dialogue histories from
more repetitions of the same histories. Keep the three generators, data split
and evaluation prompts fixed. Check whether a model actually needs the history
by pairing two plausible contexts that share almost all the same words.
Compare a single direction against several weighted reply directions at a
matched parameter count. Score unrestricted generation, including empty replies,
and test whether the learned weights actually select distinct modes. Avoid
crediting an oracle selection made using the reference answer.
Treat reversible byte codes as a separate training experiment. Recovering
a supplied literal does not solve predicting which literal belongs in a reply.

### Questions raised during review

| Question | What the implementation or experiment establishes | Remaining uncertainty |
|---|---|---|
| How much data does each model see? | The base inventory has 1,094,661 examples, including 1,059,502 SODA conversations. The common next stage has 255,317 knowledge examples and 181,540 dialogue, instruction and verbal-play items. | Repetition increases exposure. The number of selected facts stays fixed across eight passes. |
| Why did a vocabulary limit appear? | [E11](experiments/e11_scale/README.md) used 24,576 literal strings from 16 training domains. E29 initially added 28,663. [E31](experiments/e31_breadth/README.md) expands the list to 98,654 using the actual target slots. | A hash can create a vector for arbitrary input. The reverse operation needs a candidate. A new complete wire can be decoded, but a literal absent from both the candidates and usable input cannot be spelled from scratch. |
| Is the model too small? | The matched depth comparison adds six initially identity residual blocks. Within each family we control the batch order, data, updates and loss. | A training plateau alone cannot distinguish capacity, optimization, representation loss or unsuitable data. Check held-out choices, generation and interactive review together. There is one seed per run. |
| Is it really predicting VSA points? | wireVSS produces schema fields sequentially with a GRU. pointVSA predicts a complete 2,048-component wire. circuitVSS predicts one 8,192-component turn including sentence boundaries. The first two use a 384-component literal channel. | A larger bundle may lose information. Compare [unbinding](wirevm/reply.py) separately from prediction. None of the three needs a dictionary of complete responses. |
| What happens to repeated keys and references? | [Fields](wirevm/fields.py) binds key, type, declared domain and slot index. References use relative wire offsets. Each circuit has a local namespace. [ReplyFields](wirevm/reply.py) binds global wire position and sentence boundaries. | A distinguishable encoding does not guarantee exact recovery from a noisy prediction. A pronoun in a different sentence has no explicit link to its antecedent. |
| Does a long article stay in memory? | In the [Earth audit](experiments/e31_breadth/article.json), all 180 segments were read, yielding 1,896 wires and 1,723 local references. Reversing the first two segments changed the turn vector (cosine 0.23488). One input would take 2,079 positions. Only the last 12 full segments fit in 160 positions. | These are representation checks. E29 teaches the first 12 words of this 2,836-word article. circuitVSS accepts at most 127 prior turn points. A long turn can itself be lossy. |
| Can the bot cite an article? | In facts-science-v1/219-follow, the item ID joins the answer to [Earth, page 219](https://simple.wikipedia.org/wiki/Earth). In separate sentences the same local ID n2 denotes Earth and then it. E31 records immutable shard, row, paragraph range and digest. | The predictor never receives source IDs. A matching phrase cannot prove which article caused an answer. A future tool would need to verify each claim against a passage and carry its reference through [VM provenance](wirevm/vm.py). |
| Why generic answers and loops? | Exact repeats, repeated sentences, question streaks, detail retention, common-answer concentration and first conversational breakdown are separate observations. End-of-sentence and end-of-turn are trained decisions for the wire models. circuitVSS infers length and boundaries. | Fluent text can be irrelevant. Review the input reading, generated wires and decoded text before attributing any error to decodeNL. No hardcoded chat reply or repetition rule was added. |
| How do we test a small world model? | [E32](experiments/e32_context/README.md) varies evidence position, request length and phrasing. [E33](experiments/e33_bench/README.md) adds public science, passage, reference and continuation tests. | Lexical matches are a proxy. Coherent paraphrases, correct relationships and robustness to irrelevant context matter. These tests cannot establish general understanding. |

### What changed after the initial plan

* The 24 E25 diagnostics are a **subset**. They apply to both social and SODA panels.
  Memory and polarity, article recall, request coverage, public tasks and the interactive
  review are separate families. They share all six final E29 models. Inapplicable
  measurements stay blank. We do not count repeated measurements as new skills.
* E30 now includes the complementary depths in a second anonymous group and a
  direct 6 vs 12 comparison within each family. The original three-way comparison
  stays intact. This extension was specified before E29 optimization and before
  inspecting any E29 output. The same local model simulates visitors and reviews
  separate, anonymized transcripts. No scores feed back into model training.
* E31–E33 were added during E28 after questions about scale, citations, larger
  sources and GPT evaluation. They were absent from the initial plan. All E29
  variants remain fixed. Public benchmark texts, evidence documents, cache files,
  training logs and raw generations remain under external-data.
* Compare matched cases within a panel. Read coverage, baseline and uncertainty
  alongside accuracy. Avoid interpreting a change on 12 articles or 20 scenarios
  as decisive. No release or winner is selected by averaging unrelated metrics.

### Correction to the data plan, before optimization

The original E29 proposal contained 185,191 examples. An extra test of 136,552
different articles versus 34,138 repeated four times was prepared and **cancelled
before training**. All 143,480 selected E31 articles now enter the common run.
No article was discarded to balance that comparison. We recovered all 5,674
answers affected by the fixed inventory and all seven failed readings. The
[initial selection](experiments/e31_breadth/select_wiki.py) still favors short
definitions with familiar predicate words. The experiment does not cover every
article or the full text of the selected pages.

### What one pass actually contains

An example consists of an input history and **one final target reply**. A pass
visits each example once. Additional passes reuse them. The [text inventory](experiments/e31_breadth/final/inventory.json)
counts exact target text after joining sentences with one space. A different
spelling or punctuation can count as a different answer. Repeated target
sentences can be entirely appropriate for different questions.

| Training group | Examples | Distinct target texts | With earlier exchanges |
|---|---:|---:|---:|
| Knowledge | 255,317 | 171,084 | 19,350 |
| Conversation and other tasks | 181,540 | 165,634 | 105,033 |

The [67-module manifest](experiments/e31_breadth/final/sources.json) and
[added-source selection](experiments/e31_breadth/final/selection.json) describe the stream
after filtering. Conversation includes 62,741 SODA examples sampled from nine shards,
54,749 Simple Everyday examples, 6,508 other everyday dialogues, 28,848 instruction
examples, 1,046 SmolTalk items, 10,903 joke prompts (9,577 distinct punchlines),
732 riddles and 16,013 memory and value exercises. These sources include synthetic
and reused examples. Shuffling cannot eliminate their biases. Up to seven exchanges
survived the input budget. The same batches go to every arm.

The earlier 17,288 examples with only 25 answers were in social-practice. E28
included this practice. E29 removes that module, paired-social, paired-polarity
and practice-continuity from the last stage. The initial 328,671 and intermediate
332,587 counts were preparation snapshots. Neither trained an E29 model.
Pretraining and continued learning overlap in source material, so their example
counts cannot be added to count unique data.

### Can a different hash recover an unseen value?

[Encoder.atom](wirevm/model.py) seeds a deterministic bipolar vector from
the first 64 bits of a SHA-256 digest of its label. A new spelling can always
be encoded. A different random seed does not provide an inverse mapping to
its characters. [Unbinding](wirevm/compose.py) compares a query against
candidate atoms. The decoder can add strings from the current context.
[wireVSS](wirevm/assistant.py) can copy up to eight string fields per input
wire. UNKNOWN is a fallback training label when an output symbol is absent
after applying the copy rule. pointVSA and circuitVSS still encode the actual
strings in their target vectors. All three depend on available literals at
generation. [Verification](experiments/e31_breadth/final/verified.json)
checked all 13,652 batches and 4,900,436 target wires with zero unknown labels.
This does not repair E28's earlier missing targets.

[E34](experiments/e34_reversible/README.md) tested a reversible code with a length,
byte positions and checksum on 2,048 out-of-inventory literals up to 13 UTF-8 bytes.
All intact points decoded exactly. Given the correct field structure, subtracting its
estimated contribution recovered 2,004 at dimension 2,048 and 2,048 at 8,192.
With simulated isotropic errors matching earlier pointVSA angles the counts fell to
1,112 and 1,709. This is a representation test. A new code changes learned coordinates
and needs its own training. It is separate from E29 and the demo.

## Run ledger

| Run | Design and volume | Observations so far | Evidence |
|---|---|---|---|
| E26 | Change the earlier exchange, keep current request and labels fixed | Real history reached 60.53% on four-way context choice and 79/131 plausible replies. E18 scored 47.95% and 96/131. | [Protocol and results](experiments/e26_history/README.md) |
| E27 | Five topic modules, 13,965 conversations | Pass four matched both outcomes for 65/80 familiar frames and 3/80 reworded situations with rVSS. A strict frame match leaves other plausible replies unclassified. | [Breakdown](experiments/e27_topics/meaning.csv) |
| E28 | 153 modules, 1,094,661 examples, 99,397,898 logical wires per pass | wireVSS and pointVSA completed pretraining and adaptation on matched positions. circuitVSS completed both passes and adaptation. | [Run plan](experiments/e28_scale/README.md) |
| E29 | Wikipedia, ConceptNet and conversational rehearsal. All three architectures at 6 and 12 layers | 436,857 examples per pass after E28. | [Simple English counts](experiments/e29_facts/counts.json) |
| E30 | Twenty interactive scenarios per model, ten visitor and ten bot turns per session | Pending the final artifacts. | [Local evaluator](experiments/e30_review/local.py) |
| E31 | Wikipedia, dialogues, instructions and verbal play folded into E29 | 143,480 distinct pages with source positions. | [Audit and correction](experiments/e31_breadth/README.md) |
| E32 | 12 articles, 192 requests, 348 questions | All 108 texts passed rVSS. Response scoring follows training. | [Panel](experiments/e32_context/panel.json) |
| E33 | Fourteen public splits, 24,630 cases | Local GPT-2 small reference complete. VSA results pending. | [Protocol](experiments/e33_bench/README.md) |

In E28 the circuitVSS checkpoint at 8,631 updates matches E19 byte for byte.
The second pass reuses all 99,397,898 wires. It is excluded from the one-pass
comparison. The three predictors use the same source inventory. circuitVSS
has a different supervision unit, handles system messages as context and had
a different final conversation practice in E19. This limits direct attribution to architecture. The E29 depth comparison matches examples within
each architecture. searchVSS was stopped on request at 28 shards and 709,029
pairs. It does not participate in the comparison or conversation review.

## Observations before the six-model comparison

* Repeating pretraining for circuitVSS changed SODA syntax by −1.95 percentage
  points. The paired 95% interval spans −4.69 to +0.72 points. None of the six
  reported differences across the two panels clearly separates the checkpoints.
* The frozen GPT-2 reference scored 31.34% on the local plain-prefix LAMBADA
  check and 2.15% after appending a next-word instruction. Task formatting
  alone changes the score substantially. Keep both readings visible.
* The [vocabulary audit](experiments/e31_breadth/coverage.json) separates a
  missing output string from a missing reading. Neither diagnosis implies a
  failure of vector capacity.

## Learning during continued training

[Development curves](experiments/e29_facts/trajectory.py) track the same SODA calibration histories at passes 1, 4 and 8. This diagnostic was added during pass 1 before any E29 checkpoints were available. The final test remains fixed at pass 8.

## Fixed questions for the morning

1. Do longer conversations stay coherent, keep track of who did what and adjust to corrections?
2. Does increasing the depth of each predictor improve free generation on the same source turns?
3. Does factual training raise specificity without making ordinary social replies more awkward?
4. Which failures originate in the reader, predicted circuits or decodeNL? Save user text, reader output, predicted wires and decoded sentences separately for diagnosis.

## Criteria

Keep the [24 automated diagnostics](experiments/e25_point/quality.py) separate from judgments.
They include repetition, topic words, diversity, question patterns, output length and syntax.
Use the same 512 SODA sessions with three replies each, 131 social turns, 100 memory cases
and 112 polarity cases. Report missing coverage explicitly. A reply can reuse the right
noun and still reverse the meaning. Exact wire reconstruction is a diagnostic.

| Question | Protocol |
|---|---|
| Does the reply make sense? Is it specific? | Score the two dimensions separately, following [Meena](https://arxiv.org/abs/2001.09977). An acceptable generic response can score well on sense. |
| Does the conversation hold together? | Assess continuity and flow across the full dialogue, inspired by [FED](https://aclanthology.org/2020.sigdial-1.28/). |
| Is there a contradiction? | Track earlier statements and later corrections as in [DECODE](https://aclanthology.org/2021.acl-long.134/). |
| Does the bot follow a checkable request? | Check explicit constraints separately from content following [IFEval](https://arxiv.org/abs/2311.07911). |
| Does the source support the claim? | Compare an individual claim with its article where evidence is available. Following [FActScore](https://aclanthology.org/2023.emnlp-main.741/), separate support from coverage. An absent claim is no evidence of accuracy. |
| Which conversation would a visitor continue? | Compare anonymous dialogues using the same scenarios, inspired by [ACUTE-Eval](https://arxiv.org/abs/1909.03087). |

These are local adaptations. No official benchmark score is claimed. One local model acting
in fresh contexts as visitor and reviewer can share biases across roles. Keep the full transcripts,
the first clear break and the explanation. Human review remains useful for disputed examples.

## Ideas to discuss, held out of the overnight plan

* Measure entity binding independently of lexical overlap. In E27 a neighbor returned a dog and the bot was glad the visitor found the neighbor.
* Check whether a high rate of obligatory subject mentions in practice makes the model insert a noun when a simple acknowledgment would suffice.
* Examine why better conditional scores can coexist with worse free dialogue. Count how often an early error persists into the next turn.
* Check whether poor recall is associated with losing the relevant turn to the context window.
* Compare manually judged and local-judge failures before using subjective scores for a release decision.

Live job logs are in the sibling directory external-data/wirevm/e28, e29 and e30.
No training grades, review dialogue or judge output enter optimization. The experimental demo loads only the selected architecture and reader.

## Pre-registered depth comparison

The matrix below is fixed before the E29 optimizer starts. All three predictors
use the corresponding single-pass pretraining and adapted checkpoint. The
6-layer and 12-layer versions of each predictor see the same target and batch.
The added residual projections start at zero. On a CPU preflight with real
intermediate weights, all three pairs produced identical tested hidden states
or reply points immediately after expansion. [Preflight](experiments/e29_facts/preflight.py)
checks functional identity on test inputs, without comparing trained scores.

| Generator | 6 layers | 12 layers | Primary long-chat arm |
|---|---:|---:|---:|
| wireVSS | 12,900,672 | 23,547,456 | 12 |
| pointVSA | 12,431,744 | 23,078,528 | 12 |
| circuitVSS | 27,380,224 | 46,294,528 | 6 |

The primary arms are the closest available parameter sizes. All six go through
the 24 automated diagnostics, memory and tone tests, plus a 360-question
fact panel. The original local review covered three primary arms. The extension above covers the other three.
Depth is tested during continued learning. There is no 12-layer run from scratch
on the full pretraining corpus. The causal backbones, output losses, number of
turns retained and original training histories differ across architectures.
Their loss values cannot be ranked against each other.

| Added curriculum | Examples | Logical wires | Final reply wires |
|---|---:|---:|---:|
| Simple English Wikipedia | 58,050 | 790,488 | 395,496 |
| English Wikipedia | 47,994 | 641,559 | 380,118 |
| ConceptNet | 5,793 | 53,828 | 24,837 |
| Conversation and other tasks | 181,540 | 8,242,188 | 3,047,808 |
| Additional English Wikipedia | 143,480 | 1,707,445 | 1,052,177 |
| Total per pass | 436,857 | 11,435,508 | 4,900,436 |

[Combined preparation](experiments/e31_breadth/combined.py) includes the restored
Wikipedia rows. [Final mixing](experiments/e31_breadth/mix.py) reuses verified
vectors and preserves the ordering of existing labels. Whole old exchanges
are dropped when needed to meet the 88-position input budget. The inventory
grows from 24,576 to 98,654. All added strings come from training targets.
The [memory check](experiments/e29_facts/memory_check.py) compares memory-mapped
vectors and chunked field loss against the original implementation.

The plan for each arm includes eight passes, 109,216 updates, 91,484,064 logical wire exposures
and 39,203,488 target wire exposures. The batch size is 32 with a final partial
batch. AdamW has learning rate 0.00012, weight decay 0.04, dropout 0.05 and
gradient clipping at 1. Training archives are saved after passes 1, 4 and 8.
An optimizer state is saved after every pass. Only the last pass goes to the
main comparison. No model is selected using the test grades.

## Local evaluator calibration

A deliberately flawed ten-turn example had the neighbor returning a lost dog,
followed by an eight-turn loop. The judge identified the first entity error on turn
two but described the loop as seven verbatim answers. Exact repetition counts
use code. This one example only validates the interface and illustrates a limitation.

<!-- measured-results -->

## Measured results

This section is generated by [report.py](experiments/e29_facts/report.py) from [recorded results](experiments/e29_facts/results.json). Missing rows are pending.

E28 paired pretraining completed 39/39 stages with 1,094,661 examples, 99,397,898 logical wires and 47,755,265 target wires per model. Last saved stage including adaptation was focused.

### Training loss by pass

Within each column, lower is better on the training objective. No validation scores enter this table. Minutes cover the joint optimization loop for all six arms.

| Pass | Minutes | wire6 | wire12 | point6 | point12 | circuit6 | circuit12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 54.0 | 1.26856 | 1.26204 | 0.2166 | 0.21509 | 0.42011 | 0.41963 |
| 2 | 53.4 | 1.14707 | 1.13654 | 0.20027 | 0.19801 | 0.41074 | 0.41033 |
| 3 | 52.7 | 1.09673 | 1.08304 | 0.19325 | 0.19026 | 0.40698 | 0.40659 |
| 4 | 52.6 | 1.06247 | 1.04546 | 0.18829 | 0.1848 | 0.40402 | 0.40352 |
| 5 | 55.6 | 1.0351 | 1.01463 | 0.18446 | 0.18051 | 0.40137 | 0.40072 |
| 6 | 55.5 | 1.0124 | 0.98854 | 0.18125 | 0.17685 | 0.39875 | 0.39788 |
| 7 | 55.8 | 0.99259 | 0.96513 | 0.1785 | 0.17375 | 0.39591 | 0.39496 |
| 8 | 55.1 | 0.9754 | 0.9437 | 0.17616 | 0.17098 | 0.39313 | 0.39186 |

### Context and prediction on SODA development dialogues

Each answer is scored with its own history and with a shifted history. A tie contributes half. We exclude sessions with missing output labels in either context. Chance preference is 50%. Perplexity counts wireVSS field actions including copy costs. Point cosine and reply cosine use different targets. Compare rows within one architecture.

| Pass | Model | Sessions | True history % | Action perplexity | Cosine |
| --- | --- | --- | --- | --- | --- |
| 1 | wire6 | 970 | 89.18 | 2.639 | — |
| 1 | wire12 | 970 | 89.28 | 2.629 | — |
| 1 | point6 | 970 | 80.72 | — | 0.7652 |
| 1 | point12 | 970 | 79.28 | — | 0.7655 |
| 1 | circuit6 | 970 | 73.61 | — | 0.4172 |
| 1 | circuit12 | 970 | 73.30 | — | 0.4177 |
| 4 | wire6 | 970 | 90.31 | 2.626 | — |
| 4 | wire12 | 970 | 89.69 | 2.602 | — |
| 4 | point6 | 970 | 77.22 | — | 0.7633 |
| 4 | point12 | 970 | 76.91 | — | 0.7643 |
| 4 | circuit6 | 970 | 72.78 | — | 0.413 |
| 4 | circuit12 | 970 | 72.16 | — | 0.4137 |
| 8 | wire6 | 970 | 90.52 | 2.619 | — |
| 8 | wire12 | 970 | 91.96 | 2.586 | — |
| 8 | point6 | 970 | 75.67 | — | 0.7575 |
| 8 | point12 | 970 | 75.88 | — | 0.7594 |
| 8 | circuit6 | 970 | 69.90 | — | 0.4011 |
| 8 | circuit12 | 970 | 67.73 | — | 0.4051 |

### Confidence on literal values

Calibrate the smallest cutoff reaching 90% exact precision, with the real prior wires and slot address supplied. Precision and coverage below are measured on 256 separate SODA dialogues. A low coverage limits the usefulness of a high precision cutoff. No cutoff is used in chat.

| Checkpoint | Cutoff | Test fields | Accepted | Precision % | Coverage % |
| --- | --- | --- | --- | --- | --- |
| point6-1 | 0.335 | 7142 | 883 | 89.24 | 12.36 |
| point12-1 | 0.325 | 7142 | 981 | 88.58 | 13.74 |
| point6-4 | 0.33 | 7142 | 948 | 89.24 | 13.27 |
| point12-4 | 0.34 | 7142 | 935 | 89.41 | 13.09 |
| point6-8 | 0.325 | 7142 | 973 | 88.08 | 13.62 |
| point12-8 | 0.35 | 7142 | 814 | 88.33 | 11.40 |

### Free generation

wire, point and circuit1 are the pre-curriculum controls. circuit2 separately repeats pretraining. A suffix of -8 indicates the final curriculum pass. The number before it is depth. The reference row uses corpus replies. Percentages are rounded.

On SODA, syntax checks decoded text and circuits together. Repeat counts a previously used full reply on 1,024 follow-ups. Detail counts a newly introduced rare input word in the answer on 896 eligible turns. It only measures word reuse. Top ten is a share of nonempty answers.

| SODA, n=1,536 | Syntax % | Repeat % | Sentence repeat % | Detail % | Question % | Top ten % | Empty % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| reference | — | 0.00 | 0.98 | 19.64 | 33.79 | 2.93 | 0.00 |
| wire | 99.94 | 12.60 | 14.94 | 2.34 | 27.80 | 46.68 | 0.00 |
| point | 80.21 | 6.93 | 9.47 | 1.00 | 10.48 | 45.24 | 14.52 |
| circuit1 | 32.55 | 0.88 | 4.10 | 0.11 | 27.67 | 12.73 | 1.30 |
| circuit2 | 30.60 | 1.07 | 5.08 | 0.45 | 29.10 | 12.43 | 1.56 |
| wire12-8 | 98.63 | 3.22 | 17.97 | 0.89 | 19.60 | 11.85 | 0.00 |
| point12-8 | 72.79 | 0.68 | 11.43 | 0.11 | 11.00 | 7.56 | 8.72 |

Social has 131 turns and 92 follow-ups. Recall requires the expected short answer. Only recognized replies count toward tone coverage. Conflicts are counted within coverage.

| Model | Social syntax % | Repeat % | Consecutive questions % | Recall /100 | Tone covered /112 | Tone conflicts |
| --- | --- | --- | --- | --- | --- | --- |
| wire | 100.00 | 1.09 | 4.35 | 92 | 93 | 0 |
| point | 90.84 | 9.78 | 0.00 | 0 | 83 | 1 |
| circuit1 | 47.33 | 0.00 | 21.74 | 0 | 0 | 0 |
| circuit2 | 41.22 | 0.00 | 15.22 | 0 | 0 | 0 |
| wire12-8 | 98.47 | 1.09 | 14.13 | 73 | 0 | 0 |
| point12-8 | 72.52 | 1.09 | 6.52 | 0 | 0 | 0 |

### Free generation over time

The [social check](experiments/e29_facts/social_curve.py) was added after pass 4. It scores 131 social turns within the original scripts. Non-social turns remain in the model history. Detail measures rare word reuse. Repetition alone cannot establish coherence.

| Model-pass | Syntax % | Empty % | Repeat % | Sentence repeat % | Detail % | Top ten % |
| --- | --- | --- | --- | --- | --- | --- |
| wire6-1 | 100.00 | 0.00 | 2.17 | 14.13 | 0.00 | 17.56 |
| wire6-4 | 100.00 | 0.00 | 3.26 | 13.04 | 0.00 | 22.14 |
| wire12-1 | 100.00 | 0.00 | 2.17 | 20.65 | 0.00 | 21.37 |
| wire12-4 | 99.24 | 0.00 | 4.35 | 15.22 | 0.00 | 19.85 |
| wire12-8 | 98.47 | 0.00 | 1.09 | 20.65 | 1.14 | 11.45 |
| point6-1 | 71.76 | 19.08 | 11.96 | 15.22 | 1.14 | 55.66 |
| point6-4 | 70.99 | 18.32 | 0.00 | 4.35 | 0.00 | 22.43 |
| point12-1 | 70.99 | 22.90 | 5.44 | 9.78 | 1.14 | 44.55 |
| point12-4 | 68.70 | 19.85 | 3.26 | 6.52 | 0.00 | 25.71 |
| point12-8 | 72.52 | 12.98 | 1.09 | 6.52 | 1.14 | 16.67 |
| circuit6-1 | 38.17 | 3.05 | 21.74 | 36.96 | 0.00 | 62.20 |
| circuit6-4 | 27.48 | 0.00 | 3.26 | 10.87 | 0.00 | 21.37 |
| circuit12-1 | 32.82 | 4.58 | 14.13 | 33.70 | 0.00 | 53.60 |
| circuit12-4 | 24.43 | 3.82 | 1.09 | 7.61 | 1.14 | 26.19 |

### Knowledge probes

Strict normalized answer matches out of 180 per split. A reworded request concerns a training article. Held articles were excluded from the added curriculum. Other answers are ungraded for meaning.

| Model | Reworded | Held | Empty across 360 |
| --- | --- | --- | --- |
| wire | 0 | 0 | 0 |
| point | 0 | 0 | 0 |
| circuit1 | 0 | 0 | 0 |

### Anonymous local review

One local judge scored 20 adaptive dialogues per model on a 1–5 scale. There were 0 tied choices. An instruction pass checks the surface constraint only. No break means no clear failure identified by this judge.

| Model | sense | specificity | continuity | consistency | flow | engagement | Wins /20 | No break /20 | Instruction /20 | Unread /200 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wire12 | 1.1 | 1 | 1.05 | 1.1 | 1.05 | 1.05 | 20 | 0 | 12 | 0 |
| point12 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 11 | 1 |
| circuit6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 8 | 1 |

### E28 output vocabulary audit

Of 47,755,265 supervised wires, 887,571 (1.86%) contained an unknown action in the wireVSS labels. At least one occurred in 506,406 of 1,094,661 examples. Of 905,935 missing labels, 899,839 were literal strings and 6,096 were relative references. These examples remained in pretraining. The point losses use the original vectors. See the [label audit](experiments/e28_scale/coverage.py).

### Paired effects on conversation

Percentage point differences and 95% descriptive intervals from [5,000 paired session resamples](experiments/e28_scale/paired_intervals.py). These intervals describe test sample noise for fixed checkpoints. They omit uncertainty across training seeds.

| Contrast | Panel | Syntax | Repeated reply | Consecutive questions | Repeated sentence |
| --- | --- | --- | --- | --- | --- |
| circuit2 minus circuit1 | soda | -1.95 [-4.69, +0.72] | +0.20 [-0.49, +0.98] | -1.46 [-3.71, +0.88] | +0.98 [-0.59, +2.54] |
| circuit2 minus circuit1 | social | -6.11 [-18.98, +6.04] | +0.00 [+0.00, +0.00] | -6.52 [-19.00, +6.06] | -1.09 [-6.17, +3.53] |
| wire12-8 minus wire | soda | -1.30 [-2.02, -0.59] | -9.38 [-11.52, -7.23] | -0.98 [-3.61, +1.66] | +3.03 [+0.20, +5.86] |
| wire12-8 minus wire | social | -1.53 [-4.07, +0.00] | +0.00 [-3.30, +3.06] | +9.78 [+0.00, +20.19] | +14.13 [+4.49, +24.30] |
| point12-8 minus point | soda | -7.42 [-10.35, -4.36] | -6.25 [-7.91, -4.69] | +2.34 [+0.98, +3.81] | +1.95 [-0.49, +4.49] |
| point12-8 minus point | social | -18.32 [-29.51, -7.56] | -8.70 [-15.91, -2.27] | +6.52 [+1.20, +12.33] | -4.35 [-12.64, +4.35] |

### Complementary review group

Three-way choices include 0 ties. Compare paired depths below.

| Model | sense | specificity | continuity | consistency | flow | engagement | Wins /20 | No break /20 | Instruction /20 | Unread /200 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wire6 | 1.05 | 1 | 1 | 1.05 | 1.05 | 1 | 20 | 0 | 9 | 0 |
| point6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 10 | 0 |
| circuit12 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 16 | 0 |

| Family | 6 preferred | 12 preferred | Tie |
| --- | --- | --- | --- |
| wire | 6 | 10 | 4 |
| point | 4 | 10 | 6 |
| circuit | 2 | 5 | 13 |

### E32 source and request robustness

The first column counts questions where both formulations contain an answer clue. Subsequent columns use the anonymous local judge. Full means all requested parts are supported. Each group of 12 uses the same articles. Extra counts replies with an additional unsupported claim.

| Model | Both clues /36 | Closed /36 | One /36 | Two /12 | Three /12 | Reverse /12 | 9 first /12 | 9 last /12 | 18 first /12 | 18 last /12 | Wrong /348 | Extra /192 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wire12 | 5 | — | — | — | — | — | — | — | — | — | — |
| point12 | 0 | — | — | — | — | — | — | — | — | — | — |

### E33 public tasks

Frozen [GPT-2 small reference](experiments/e33_bench/gpt2_reference.py). The full split and matched subset are distinct. GPT-2 uses its native text window. LAMBADA checks exact greedy subtoken prefix for GPT-2. Our [method](experiments/e33_bench/README.md) differs from published protocols.

| Task | Full n | Full % | Matched n | Matched % |
| --- | --- | --- | --- | --- |
| ARC-Easy | 2376 | 38.36 | 2376 | 38.36 |
| ARC-Challenge | 1172 | 23.58 | 1172 | 23.58 |
| OpenBookQA | 500 | 26.75 | 500 | 26.75 |
| HellaSwag | 10042 | 29.48 | 10004 | 29.51 |
| BoolQ | 3270 | 46.42 | 3263 | 46.34 |
| WinoGrande | 1267 | 50.43 | 1267 | 50.43 |
| LAMBADA | 5153 | 2.15 | 5147 | 2.16 |
| LAMBADA-plain | 5153 | 31.34 | 5147 | 31.34 |
| analogical_similarity | 64 | 17.19 | 64 | 17.19 |
| english_proverbs | 12 | 41.67 | 12 | 41.67 |
| irony_identification | 19 | 42.11 | 19 | 42.11 |
| metaphor_understanding | 46 | 54.35 | 46 | 54.35 |
| logical_deduction | 300 | 19.33 | 300 | 19.33 |
| riddle_sense | 16 | 6.25 | 16 | 6.25 |
| BrainTeaser-WP | 393 | 17.43 | 393 | 17.43 |

| Task | Scored | Unknown | Cut | Uniform % | Majority % | wire6 | wire12 | point6 | point12 | circuit6 | circuit12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ARC-Easy | 2376 | 535 | 0 | 25.02 | 26.64 | 25.34 | 25.55 | 25.08 | 25.88 | 24.49 | 25.72 |
| ARC-Challenge | 1172 | 258 | 0 | 25.02 | 26.54 | 24.57 | 24.91 | 24.40 | 23.29 | 25.34 | 24.66 |
| OpenBookQA | 500 | 122 | 0 | 25.00 | 27.60 | 23.60 | 24.60 | 23.80 | 20.20 | 24.00 | 24.40 |
| HellaSwag | 10004 | 7954 | 0 | 25.00 | 25.75 | 24.44 | 24.88 | 25.16 | 24.33 | 24.15 | 24.95 |
| BoolQ | 3263 | 0 | 94 | 50.00 | 62.27 | 62.27 | 62.30 | 62.27 | 62.18 | 61.63 | 61.35 |
| WinoGrande | 1267 | 6 | 0 | 50.00 | 50.43 | 49.88 | 49.80 | 50.12 | 48.54 | 50.91 | 51.46 |
| analogical_similarity | 64 | 0 | 64 | 14.29 | 18.75 | 15.62 | 15.62 | 17.19 | 17.19 | 14.06 | 17.19 |
| english_proverbs | 12 | 0 | 0 | 24.58 | 33.33 | 50.00 | 33.33 | 41.67 | 16.67 | 8.33 | 8.33 |
| irony_identification | 19 | 0 | 0 | 50.00 | 57.89 | 57.89 | 57.89 | 57.89 | 57.89 | 57.89 | 57.89 |
| metaphor_understanding | 46 | 1 | 1 | 25.00 | 100.00 | 34.78 | 41.30 | 39.13 | 30.43 | 32.61 | 32.61 |
| logical_deduction | 300 | 66 | 0 | 20.00 | 21.33 | 21.00 | 21.33 | 18.67 | 22.67 | 21.33 | 20.33 |
| riddle_sense | 16 | 0 | 0 | 20.00 | 25.00 | 25.00 | 37.50 | 25.00 | 25.00 | 37.50 | 25.00 |
| BrainTeaser-WP | 393 | 147 | 0 | 25.00 | 35.37 | 29.01 | 27.99 | 18.83 | 21.88 | 21.12 | 21.12 |

Paired accuracy differences in percentage points for 12 minus 6 layers, with descriptive 95% intervals.

| Task | wireVSS | pointVSA | circuitVSS |
| --- | --- | --- | --- |
| ARC-Easy | +0.21 [-0.97, +1.35] | +0.80 [-1.18, +2.69] | +1.22 [-0.21, +2.53] |
| ARC-Challenge | +0.34 [-1.37, +1.96] | -1.11 [-3.75, +1.54] | -0.68 [-2.56, +1.11] |
| OpenBookQA | +1.00 [-1.80, +3.60] | -3.60 [-7.60, +0.20] | +0.40 [-2.40, +3.20] |
| HellaSwag | +0.44 [+0.02, +0.87] | -0.83 [-1.61, -0.09] | +0.80 [+0.05, +1.55] |
| BoolQ | +0.03 [+0.00, +0.09] | -0.09 [-0.21, +0.00] | -0.28 [-1.04, +0.49] |
| WinoGrande | -0.08 [-1.97, +1.89] | -1.58 [-4.97, +1.58] | +0.55 [-1.18, +2.37] |
| analogical_similarity | +0.00 [-14.06, +14.06] | +0.00 [-6.25, +6.25] | +3.12 [-7.81, +14.06] |
| english_proverbs | -16.67 [-41.67, +0.00] | -25.00 [-58.33, +8.33] | +0.00 [+0.00, +0.00] |
| irony_identification | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| metaphor_understanding | +6.52 [-4.35, +17.39] | -8.70 [-21.74, +4.35] | +0.00 [-6.52, +6.52] |
| logical_deduction | +0.33 [-2.67, +3.33] | +4.00 [-1.67, +9.67] | -1.00 [-3.00, +1.00] |
| riddle_sense | +12.50 [+0.00, +31.25] | +0.00 [-25.00, +25.00] | -12.50 [-31.25, +0.00] |
| BrainTeaser-WP | -1.02 [-4.58, +2.54] | +3.05 [-0.51, +6.87] | +0.00 [-3.05, +2.80] |

Unknown counts items with an unavailable wireVSS action in at least one choice. Cut counts shortened prompts. Uniform guesses uniformly over choices. Majority always guesses the most frequent gold index, which can be misleading on small or ordered splits.

Post-hoc coverage check using only items without missing actions. This changes the population and cannot isolate a causal vocabulary effect.

| Task | Fully covered | Uniform % | GPT-2 % | wire6 | wire12 | point6 | point12 | circuit6 | circuit12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ARC-Easy | 1841 | 25.02 | 39.67 | 25.86 | 26.18 | 25.31 | 25.37 | 24.88 | 25.58 |
| ARC-Challenge | 914 | 25.03 | 23.67 | 25.71 | 26.04 | 24.40 | 23.09 | 26.48 | 25.60 |
| OpenBookQA | 378 | 25.00 | 26.12 | 22.22 | 24.60 | 24.34 | 20.37 | 23.54 | 25.13 |
| HellaSwag | 2050 | 25.00 | 33.76 | 27.56 | 28.20 | 25.37 | 24.49 | 24.44 | 24.39 |
| WinoGrande | 1261 | 50.00 | 50.36 | 49.80 | 49.72 | 50.04 | 48.53 | 50.91 | 51.47 |
| metaphor_understanding | 45 | 25.00 | 55.56 | 35.56 | 42.22 | 40.00 | 28.89 | 33.33 | 33.33 |
| logical_deduction | 234 | 20.25 | 20.51 | 23.50 | 22.65 | 18.80 | 22.65 | 21.79 | 20.09 |
| BrainTeaser-WP | 246 | 25.00 | 22.15 | 23.58 | 21.54 | 17.48 | 17.07 | 20.73 | 19.51 |

## [E51](experiments/e51_moves) and [E52](experiments/e52_audit) · toolVSS review

The exploratory family classifier only measures labels. On E42 held wording, 9/100 sessions passed normally, 74 with prescribed writes and 80 with all calls prescribed. A perfect projected fact plus prescribed calls reached 100. The index control is separate.

Historical plan after review — pause further deduction and proof work. Finish event questions, reflection, non-question acknowledgement, persona facts, greetings, farewells, requests and two-part replies. Guarantee a checked fallback. Measure sentence coverage and unexplained structures. Cap supervision per route, target roughly one third questions and freeze the checks and 20 dialogues before fitting. Keep the original ZIP and browser demo available for comparison.

## [E53 status and E54 protocol](https://github.com/ml-circuits-research/sop-wireVM/blob/4ce0bb30bac38c7bc9c0b9b90aae28a8cbb65c4e/E53.status.md)

E53 fixed-form coverage is 721,480/16,402,019 SODA sentences, including 1,842 event questions. No new policy was trained. E54 tests whether SODA event expectations provide usable content before further fitting. The first failed gate stops the experiment.

## [E54](https://github.com/ml-circuits-research/sop-wireVM/blob/4ce0bb30bac38c7bc9c0b9b90aae28a8cbb65c4e/E53.status.md) · event keys stopped at the second gate

The [link check](experiments/e54_expect/stage1.json) recovered 1,153,294 usable triples for 1,158,374 archived conversations. [Event keys](experiments/e54_expect/stage2.json) passed 1,000/1,000 E45 pairs, but covered 2,344,688/3,064,273 sentences (76.52%, 80% required). The 84.19% declarative subset is diagnostic only. The owner later authorized [resumption](experiments/e54_expect/resumption.md). [Commands, review notes and decisions](https://github.com/ml-circuits-research/sop-wireVM/blob/4ce0bb30bac38c7bc9c0b9b90aae28a8cbb65c4e/E53.status.md) · [20 frequent misses](experiments/e54_expect/no-key.csv).

## [E55](experiments/e55_session) · consulting source turns independently of a previous social choice

Forced consultation recovered both owners with evidence in 500/500 E38 diagnostic sessions. All 24 source and conflict controls passed. This tests a new session operation, separate from the stopped E54 experiment. Learned selection remains to be measured.

## [E56](experiments/e56_policy) · mixed dialogue with a count-based routing policy

E56 selected source consultation on 1,000/1,000 controlled memory queries. On 160 mixed turns, empty answers fell from 24 to zero. Tone after contrast remained 1/6 and repeated responses rose from 1 to 7. Hold the demo. [Blind pair review](experiments/e56_policy/review-20.md).

## [E57](experiments/e57_affect) · final clause and tone

A calibrated word count model and final-clause scope raised correct tone from 6/64 to 40/64 on a controlled test, or 12/32 versus 0/32 for both directions. In the 20 visible dialogue scripts only 3/6 contrasts passed. Eleven scoped cases still triggered a polar reaction. The E56 test suite passed 118 checks. [Reproducible supplement](experiments/e57_affect/affect.npz).

## [E58](experiments/e58_replies) · refusal and repetition

A session constraint decreased exact duplicate responses on the 20 development scripts from 7 to 1, with fewer questions. A 500-session SODA replay showed little change, 10 repeats to 8 and 66 distinct responses in 1,992 turns for both variants. The failed catalog operation now returns uncertainty. It still fails the task.

## [E59](experiments/e59_grounding) · content transfer from a single typed nominal

Three SODA patterns triggered on 1,327 of 1,264,254 adjacent test pairs. A syntactically valid shared noun can still carry a false premise. Keep these forms out of the conversation policy. [E58 local review with 20 blind pairs](experiments/e58_replies/review-20.md).

## [E60](experiments/e60_intents) · intent labels for existing tools

The selected action was correct on 194/225 held direct requests and greetings against 88/225 for E58. Activations on unrelated requests increased by 0.34 points. Memory and catalog results held. [Local ZIP](models/toolVSS-e60.zip). The separate conversational scripts still scored 3/6 on contrast tone.

## [E61](experiments/e61_tone) · lexical estimates and a strict reaction gate

E60 made 112 upbeat responses to negative comments and four errors in the other direction. Requiring explicit evidence reduced the 116 opposite reactions to three, but sacrificed 442 matching signs. Both variants failed the frozen criterion. Retain E60.

## [E62](experiments/e62_context) · evidence across the current turn

E62 reduced opposite reactions from 116 to 42 and increased matching signs from 509 to 814. Mixed script contrasts reached 5/6 and questions 36/160. The SODA replay lost variety (63 to 51 utterances), and the intent detector misread assistance by a third person as thanks. [Compare 20 scripts against E60](experiments/e62_context/review-20.md).

## [E63](experiments/e63_support) · evidence for the selected action

The eight monitored actions fired on 39/5,251 unrelated prompts, down from 140. Correct decisions fell from 193 to 186 out of 225. Only 43 of 101 removed responses became expressions of uncertainty. On the new [20 longer conversations](experiments/e63_support/review-20.md), E63 repeated itself more than E60. Keep E63 as a local candidate with two reproducible alternatives.

## [E64](experiments/e64_questions) · follow-up questions from the speaker’s event

The question tool used 813 source observations and retained 19 forms. It could propose a verified question on just 183 of 1,264,254 adjacent turns, with four new noun bindings. It changed zero of the 1,992 answers in the primary replay, below the required ten. Keep E63 for review. The [eight original probes](experiments/e64_questions/review-probes.csv) still reveal a greeting that is allowed but missed.

## [E65](experiments/e65_choice) · fitting action scores jointly

On 10,434 SODA prompts with an identifiable reference family, E65 matched 3,131 against E63's 2,680. Repeated use of the same action in adjacent turns fell from 517 to 178, while exact repeats within a session rose from 12 to 14. The comparison fails the predeclared repetition limit. A [trace](experiments/e65_choice/trace.csv) shows that the tone priority suppresses highly ranked alternatives.

## [E66](experiments/e66_reactions) · learned choice within the observed tone

The E63 action scores selected the reference reaction in 555/4,081 cases after replacing the priority of a single default with the best compatible score, up from 235. Repeats remained at 12 on the 500-conversation replay. Use E66 on E63 as the local review candidate. [Read 20 further rVSS conversations in blind order](experiments/e66_reactions/review-20.md).

## [E67](experiments/e67_events/README.md) · follow-ups from three consecutive turns

We fitted 154 questions on 10,723 distinct source turns in SODA. In 500 replayed conversations the new proposal changed 16 replies directly. An offer to walk someone to a car elicited a question about shopping for one. Keep the candidate experimental despite passing the numerical replay criteria.

## [E68](experiments/e68_roles/README.md) · role-preserving follow-ups

We compared support per cue with support pooled across cues for the same question and argument structure. The pooled run also corrected the topic check. Of 12,148 isolated E67 selections, the variants retained 5,882 and 5,713 identical questions. Both miss the 50% stability criterion. Unseen literal matches dropped from 472 to 400 and 403. Each changed only one of 200 turns on the long replay relative to E66. Keep E66 on E63 locally.
