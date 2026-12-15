# Does the task require a change of plan?

We checked whether the catalog test requires a bot to change its actions after seeing a result.<br>
Always looking up the answer succeeded in all 300 solvable single-item presentations, including those where the value was already visible.<br>
Retire this panel as evidence for learned planning. Keep it for checking whether the tools return correct, supported values.

[Known maps and predictive coordinates](geometry.md) · [Learning a map before seeing the destination](reconstruction.md)

With resets and active exploration, reconstructed maps supported optimal travel on all 64 pairs of finite mazes. Current observations, time and progress sufficed on 47 even with perfect maps. The method requested unavailable evidence on every passive log. These are results for deterministic dynamics. Learning the state and goals from language remains open.

## What we learned

If there is one restaurant and the user wants its address, looking it up works even when the address is on screen. The program can always inspect the selection, look up its address, say the answer and stop. Choosing the next operation uses no information from the returned values. The tools themselves still read and pass values. The [audit](catalog.py) actually executed those four operations through the VM. It loaded no learned policy. There were 100 base items with three presentations apiece. The 300 are not independent conversations.

| Same request in different conditions | Matched groups | Least information sufficient for the operations |
|---|---:|---|
| Field visible or hidden | 100 | No result needed |
| Reuse available or disabled on a visible field | 100 | No result needed |
| Field visible, hidden, or two candidate records | 100 | Current inspection result suffices |
| Field hidden and the only lookup removed | 100 | In each group one world cannot return the requested value |

The third row licenses a clarification on two records. The last row asks for the value and scores failure to obtain it. An honest refusal may still be the right conversation move. These are different goals. This is a structural check on the [E81 catalog conditions](../e81_navigation/README.md), scoped to the executable [catalog operations](../../wirevm/tools/route.py) plus speech and halt. It is not an audit of every possible chat strategy. See the [recorded results](catalog.json).

## What a valid comparison needs

The property we want from a dialogue state is that two histories can share the same representation only when the distinction is irrelevant to future decisions. A necessary test is a pair of situations in which the same request eventually needs different actions. Give the assistant the same initial history and tool contracts. Change an actual earlier return value. Later a tool returns the same observation in both histories. The assistant must use the earlier difference if it still affects the goal. Change an irrelevant fact as a separate control. If the necessary difference was never observable, the test itself is unfair.

[The checker](necessity.py) enumerates successful paths in finite deterministic execution trees. Each path specifies required decisions at public histories. A common policy exists exactly when one path per world can be chosen without conflicting decisions at any indistinguishable history. Necessity follows from following that policy in each world. For sufficiency, take the union of the compatible decisions and assign arbitrary actions off the selected paths. This checks all compatible choices, including paths other than the reference path. The checker is for evaluation only. Its path labels and hidden world identifiers never go to a learner.

The checker asks separately whether a policy can succeed using just the initial request, menus and past actions, then additionally the latest observation, then all results. It rejects incomplete trees. An adapter must enumerate every legal action and public argument under the same budget. It must hide private names and expose the same information the agent receives. The catalog adapter checks the one-binding-per-action assumption and fails on a longer contract. An archive of one person's successful actions cannot establish that other paths fail. A caller who omits a legal route can invalidate the conclusion.

## Falsifiable evaluation of the proposed map

1. **Set the outcome independently.** Start with whole conversations and replayable read-only services. Preserve speaker and order in SOP. Obtain the requested end conditions from independently verified task outcomes. Keep them private at inference. A complete answer needs every active goal, correct relationships, actual sources and a checked output through decodeNL. Accept different plans and wordings. Score a missing source separately from an impossible request.
2. **Verify the test before fitting.** Enumerate changes to available services, hidden results, relevant history and irrelevant history. Preserve menus where possible. Require groups where a joint solution exists and earlier evidence is necessary. Report all rejected groups and reasons. Hold out complete service families, combinations of actions and dialogue lineages. Freeze scenarios, verifier, costs and split before comparing policies. Existing [SGD call logs](../e37_planning/services.json) supply realistic language and observed paths but do not supply all counterfactual results. Use a read-only simulator with verified semantics for alternatives. Label simulated results explicitly.
3. **Separate memory from planning.** Remembering a clue could be sufficient for a reactive system. Compare a direct learned policy with full history, search through the same available actions, and a system that predicts possible consequences before acting. Give all the same observations, training dialogues, model capacity and action budget. Count simulator queries and computation too. The model predicts results from the observed history and a candidate action, updates after real observations, and estimates which remaining outcomes it can achieve. Concrete locations and evidence stay exact. VSA is optional.
4. **Make the prediction testable.** Score each model on the entire group of counterfactuals. A group passes only if all reachable goals are answered with evidence, unsupported claims are avoided and irrelevant changes preserve the valid answer. Report the fraction of passing groups, per-family results, unsupported claims, costs and paired uncertainty by original dialogue. Compare with predictions disconnected at decision time while preserving full history. If the predictive system cannot improve on the direct and search controls at equal resources, or the gain survives removing its predictions, the result does not support the proposed mechanism. If there are no informative groups, stop before fitting. Report uncertainty when the data cannot decide.
5. **Test the user benefit separately.** A gain on supported tasks must carry over to a blind comparison of whole conversations, including interruptions, unresolved requests and ordinary social exchanges. No catalog or memory score alone proves useful chat.

The general test in steps 1–5 remains open. The implemented checker tests a necessary condition. It neither proves foresight nor fixes chat.

## Reproduce

Use the Python environment from [setup](../../spark/README.md) and the retained [E41](../e41_route/README.md) snapshot. From the code repository root run

```sh
export PYTHONPATH=. CUDA_VISIBLE_DEVICES=''
python experiments/navigation/test_necessity.py
python experiments/navigation/catalog.py
```

The first command checks the decision procedure, including indistinguishable worlds, delayed evidence and menu leakage. The second prints the counts and verifies the snapshot fingerprint. Neither trains a model.
