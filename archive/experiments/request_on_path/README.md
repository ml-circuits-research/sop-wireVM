We tested whether the agent can decide when to answer, consult a service or wait using only the history it earned.<br>
The answer reader intercepted none of 43 premature proposals. Pricing incorrect reads raised completed test paths from 160 to 191 and cut first wrong proposals from 839 to 721.<br>
Keep the read-only selector for offline evaluation without system speech. It defers all transactions and loses heavily when recorded speech is visible.

# Can a request for information explain the premature proposals?

[Reviewer question](../../review-feedback.md) · [Predeclared intervention](protocol.md) · [Inputs and frozen predictions](frozen.json) · [Counts](results.json) · [Proposals](https://github.com/ml-circuits-research/sop-llm-dataset/tree/47d3a96addd3a3dbe315c216d72eb66422c19ef4/dataset/toolVSS) · [Confirmation diagnostic](confirmation.json)

The [combined actor](../observed_history/README.md#earlier-interpretation-with-observed-history) has to reach a result through a correct action of its own. At the next user message the [new projector](../request_effects/README.md) can read that result with empty disclosure constraints. It cannot see the recorded assistant utterance or its disclosed facts. Each half of the evaluation dialogues gets its own local profiles from the *opposite* half, including for the half originally used as support. No local demonstration comes from the dialogue being tested.

Use only steps reached before or at the first mismatch. For a proposed operation, if the immediately preceding earned result is nonempty, test whether a verified complete retrieval is possible for the projected fields. If so, replace the operation with the reply and stop grading. Also count the effect of withholding an operation whenever the projection is nonempty, even when no answer can be delivered. No alternative reply earns credit for an unobserved continuation.

| Intervention on combined actor | Development | Test |
|---|---:|---:|
| Complete paths before | 112/2,482 | 225/4,201 |
| Incorrect first proposals | 789 | 1,052 |
| Of these, transactional | 37 | 69 |
| Of these, no operation due | 26 | 43 |
| Of those premature proposals, any earlier nonempty result | 6 | 13 |
| Of those, immediately after a nonempty result | 0 | 0 |
| Of those prevented by the module | 0 | 0 |
| Complete paths preserved | 112 | 225 |
| Proposals intercepted on all paths by a verified reply | 1 | 4 |
| Correct replies among those | 0 | 2 |
| Unsolicited replies among those | 1 | 2 |
| Correct operations blocked by those replies | 0 | 1 |

On test three interceptions happened with no operation due. The subsequent trajectory is unknown. The remaining interception blocked a correct operation on an already incomplete path. With activation alone, seven proposals would be intercepted, including three correct calls. None of those interventions reach any of the 43 premature cases. The distinction is structural. A better projection on the last observation cannot fix a decision made without such an observation.

The [post-score check](confirmation.py) uses recorded confirmation annotations only for interpretation. All 23 correct test transaction proposals followed a recorded confirmation prompt. Among the 43 premature proposals, 20 also followed one. Among the 26 wrong transactions at an operation step, 25 followed one. Development counts are 52 of 52, 3 of 26 and 11 of 11 respectively. These are proposals, including correct intermediate steps of paths that failed later. Only 12 test and 7 development successes contain transactions. A recorded confirmation prompt cannot establish that a user agreed to the agent's own proposal. The hidden replay never displays a draft.

## When is a read worth attempting?

[Decision rule before scoring](risk.md) · [Sealed decisions](risk-frozen.json) · [Results](risk-results.json) · [Published decisions](https://github.com/ml-circuits-research/sop-llm-dataset/blob/c117a572582c97be58bd35962d890948b14a8758/dataset/toolVSS/DISCOURSE.md#costs-on-complete-dialogue-histories) · [Scope audit](scope.json) · [Packaged replay](policy.json)

Reuse the combined selector's [weights](../../models/toolVSS/read-policy.npz), its interpretations and the same menu. One variant simply defers all transactions. The other also compares the expected benefit of a read with waiting. For a top read with probability p and wait probability w, it requires 2p − 1 > w. No second choice replaces a blocked action. There is no new fit. This assumes the model's probabilities are useful and values a matched step as highly as a completed path. The actual comparison scores whole paths.

Only the user messages and the results of matching calls enter the hidden history. The next recorded user message arrives even after silence. A different user response to a different question is unobserved. Each policy stops at its first deviation. A missed required call counts as a failure.

| Set and policy | Paths complete | Multiple calls complete | Correct calls reached | First wrong read | First wrong transaction | First missed call |
|---|---:|---:|---:|---:|---:|---:|
| Dev, original | 77 | 19 | 1,254 | 716 | 0 | 1,689 |
| Dev, combined | 112 | 31 | 1,642 | 752 | 37 | 1,581 |
| Dev, defer transactions | 105 | 24 | 1,580 | 745 | 0 | 1,632 |
| Dev, also price reads | 105 | 21 | 1,492 | 593 | 0 | 1,784 |
| Test, original | 160 | 20 | 1,736 | 839 | 0 | 3,202 |
| Test, combined | 225 | 33 | 2,138 | 983 | 69 | 2,924 |
| Test, defer transactions | 213 | 32 | 2,115 | 982 | 0 | 3,006 |
| Test, also price reads | 191 | 28 | 1,906 | 721 | 0 | 3,289 |

There are 2,482 development and 4,201 test dialogues. Of these, 2,247 and 3,577 require multiple calls. Against the original selector, pricing reads gains 34 paths and loses six on development, +1.13 percentage points [0.64, 1.61]. On test it gains 40 and loses nine, +0.74 points [0.40, 1.07]. Taking one completed path as a unit and charging one for each incorrect read, the net changes are +151 [115, 188] and +149 [106, 192]. Intervals use 10,000 paired dialogue resamples on panels seen repeatedly. The research criterion also requires more completions and no more wrong transactions in both splits. Only the priced variant passes all three relative to the original. Transaction errors are zero by construction.

Relative to the combined selector the change in value is −7 + 159r + 37t on development and −34 + 262r + 69t on test, where r and t are the costs of a wrong read and transaction. Deferring alone preserves more successes on test than pricing reads. The cost of a wrong read must exceed 22/261 of a completion for the additional caution to pay off on test against simple deferral.

**What happened to the original 43?** The priced selector keeps 189 of the combined selector's 225 complete test dialogues, misses 36 and gains two. Of the 43 premature cases, 42 now end with an omission and one with a wrong read, possibly at an earlier turn. None become complete. On development, 100 of 112 survive and five are gained. All 26 premature cases end with omissions.

### Where the evaluation ceiling comes from

The [post-score audit](scope.py) groups by the recorded target operations. Nothing from this grouping is available at prediction. On the 880 test dialogues requiring only reads, the priced variant completes 191 (21.7%) against 160 (18.2%) originally. On development those counts are 105 and 77 of 568. The other 3,321 test paths require a transaction at some point. In 1,136 of them the first error is a missed transaction. In 1,578 it is a missed read and in 607 a wrong read. Merely permitting a transaction would leave those 2,185 read failures. No part of this audit changes the denominator of the main comparison.

With the original system speech supplied, complete paths fall from 326 to 106 on development and from 545 to 209 on test. On 5,000 isolated SODA messages, the original, combined, defer and priced variants propose 199, 176, 176 and 82 calls respectively. Keep the [read policy](../../wirevm/tools/read_policy.py) opt-in for histories with hidden speech. The default and demo stay unchanged.

### Replaying the released selector

The 29,507-parameter selector uses 113,629 compressed bytes. The [30 learned interpretations](../../models/toolVSS/shared-names.csv.gz) take 1,067 compressed bytes with their support counts. The training source and attribution are documented in [shared names](../shared_names/README.md). The two files are incremental artifacts. They require the existing parent policy, schema and rVSS reader. [Verification](verify_policy.py) loads both files and compares the full proposed operation and every argument, or the absence of a call, on 9,635 development, 14,528 test and 5,000 social steps. The archived next operation is consulted only after each decision. No system words, reference actions or future messages are used as decision inputs.

## Running the checks

The source and read-only setup are described in [request effects](../request_effects/README.md#reproduction). Use the archived [combined paths](../observed_history/README.md#earlier-interpretation-with-observed-history). All service results are from the pinned corpus. There are no real service operations.

~~~bash
source experiments/request_effects/env.sh
python experiments/request_on_path/earned.py
python experiments/request_on_path/count_paths.py
python experiments/request_on_path/confirmation.py
source experiments/observed_history/env.sh
python experiments/request_on_path/risk_replay.py
python experiments/request_on_path/score_risk.py
python experiments/request_on_path/score_risk.py --verify
python experiments/request_on_path/scope.py
python experiments/request_on_path/verify_policy.py
~~~
