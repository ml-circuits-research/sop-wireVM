We tested whether the learned request reader could prevent premature transactions on the full hidden-speech trajectories.<br>
None of the 43 premature test proposals immediately followed an earned result. All 225 successful paths stayed intact.<br>
Keep the request reader separate from decisions on whether to perform an operation.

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
~~~
