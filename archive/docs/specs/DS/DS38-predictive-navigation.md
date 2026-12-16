[Specifications](../README.md) › DS38 · Predictive navigation

# A space of possible consequences

> „Trebuie sa facem o proiectare consistenta a textului, sa invatam poate cum se face, a discutiei anterioare (a contextului) si a intrebarii actuale, spre starea de labirint si destinatii/isirile din labirint ... pot fi mai multe ca pot fi mai mutle intrebari”

[UR-56](../UR.md#ur-56-dialogue-through-tools) · [FS-30](../FS.md#fs-30-dialogue-planning) · [DS37](DS37-conversation-state.md) · [NFS-13](../NFS.md#nfs-13)

A design hypothesis with separate tests of its parts. No claim that the demo implements it. The useful intuition from [Hawkins and colleagues](https://www.frontiersin.org/journals/neural-circuits/articles/10.3389/fncir.2018.00121/full) is a frame of reference in which an action changes location and predicts what can be observed there. The test here concerns software. It cannot decide how the brain works.

## Where is the conversation?

Take two histories. The strongest reason to represent them differently is that some future experiment can tell them apart. An experiment might bind a mention, look up a field, ask the user to choose, or try to verify an assertion. Write down the observable outcome, including refusals, costs and the effect on unsatisfied goals. A position is a vector of predictions, one per such test.

```
z_i(h) = P(observation in E_i | history h, execute experiment i)
```

This is the principle of [predictive representations of state](https://papers.nips.cc/paper_files/paper/2001/hash/1e4d36177d71bbb3558e43af9577d70e-Abstract.html). Tests may include contingencies. If two histories agree on **all** finite tests including success and costs, any finite policy has the same distribution of observable consequences in either history. This follows by summing over branches of the policy tree. Distinguishing them cannot help on that family of goals. A finite learned list of tests approximates this equivalence. An omitted distinction is a falsifiable prediction. Find a pair the projection confuses and a permitted operation whose outcomes differ. Extend the training signal for the whole family of distinctions. A transcript reveals only what happened on one path. Estimating the other branches needs interventions, replayable tools or assumptions about the missing data.

The immutable substrate remains ordered SOP Lang syntax circuits, speakers, revisions and actual tool results. A learned interpreter proposes links to evidence and a distribution over **sets** of goals. Distinguish three structures.

* A conjunction has several obligations. Answering only one leaves a measurable residual.
* An alternative has multiple acceptable solutions. Any supported one may finish the task.
* Uncertainty represents competing interpretations of the request. Fulfilling one at random can be wrong. Seek evidence when different interpretations call for incompatible actions.

For example, “Where is it and when does it close?” has two goals sharing a referent. A lookup may provide both fields. Two candidate places can agree on a closing time while differing in address. Only the address needs disambiguation in that case. The same calculation applies to any relation and any field. A correction changes the evidence snapshot, invalidating exactly those conclusions whose support has changed.

## What is distance?

A position carries an uncertain interpretation b, evidence and open goals G. Every legal action changes what can be obtained. For a known finite observation model a finite-horizon cost can be written as

```
D_0(b,G) = loss of stopping now
D_k(b,G) = min(D_0(b,G), min_a [cost(b,a) + E_o D_(k-1)(update(b,a,o), residual(G,a,o))])
```

A question has value when its possible answers change the best achievable continuation enough to justify the interruption. A direct answer can cost less. The cost is directional, depends on available tools and changes when the user changes purpose. It need not be Euclidean. Two procedures with identical inputs can move different distances. Interactions with uncertain users require a model of observations, as in [dialogue with partially observable state](https://www.microsoft.com/en-us/research/publication/pomdp-based-statistical-spoken-dialogue-systems-a-review/). We have no verified general cost for social success. On grounded tasks expose complete-set success, unsupported claims, calls and interruptions separately. On social exchanges compare whole conversations blind. Do not silently optimize for making a question disappear.

Search over **transitions**, keeping actual argument bindings. Explore pure tools on isolated forks. Plan hypothetical consequences of external changes without performing them. Commit only the selected authorized action. Recompute using the observed result. Reuse a prior conclusion only if its dependencies are still true. A terminal answer is a checked circuit with evidence. An unsuccessful bounded search does not prove impossibility.

### Exact finite model

[Predictive coordinates and verification](../../../experiments/navigation/geometry.md) give an exact special case of this proposal. For known finite transitions with unit costs and uncertain location, require arrival for every possible outcome. Track outstanding regions separately on each trajectory. [Navigation](../../../wirevm/tools/navigation.py) constructs reachable information states and solves their minimum guaranteed cost. [Coordinates](../../../wirevm/tools/predictive_coordinates.py) selects a basis of binary future tests under XOR and derives linear updates from actions and observations. Recomputing optimal actions requires only the resulting vectors, updates and stop predicate. This construction depends on the supplied map and goals. It does not estimate probabilities or learn the projection from language.

### Learning the dynamics before seeing the goal

[Active reconstruction](../../../experiments/navigation/reconstruction.md) learns categorical coordinates from the final observations of selected action sequences. A recorded contradiction refines the partition of access paths. The [explorer](../../../wirevm/tools/learn_map.py) can request a replay from a stable origin. It never observes a private position or a goal. Once frozen, the transition map can be combined with a separate progress state for each destination. A missing observation must stay unknown. A finite log with no discrepancy does not certify equivalence.

This addresses replayable deterministic operations. A human reply is a different source of uncertainty. Inferring a destination from syntax and transferring a state representation across unseen environments are still open.

### Projection from the recorded trajectory

[Learning changes of coordinates](../../../experiments/transport/README.md) tested one-hop evidence links onto new roles. The small end-to-end gain did not transfer reliably to new services. Even with the number of links supplied, a similarity learned on the schema descriptors frequently misranked the correct direction. A name can change while the effect stays invariant. Check invariance to renaming separately from sensitivity to changes in the consequences of actions.

[The trajectory projection](../../../experiments/discourse/geometry.md) treats each contract role as an axis with an explicit set of candidate bindings. Preserve the turn and provenance of every binding. Estimate the reachable set before ranking. The [test on recorded conversations](../../../experiments/discourse/README.md) found that longer history recovered additional bindings while hurting selection on the common support. Future representations should distinguish a relation that transports evidence between roles from an unconstrained reuse of equal values. The current projection uses symbolic links and learned tree scores, with no vector similarity requirement.

### Distinguishing a direction from a grounded movement

The [recorded movement study](../../../experiments/trajectory/README.md) separates deciding which local method to propose from proving the bindings of that method. The first projection consumes two VSA channels per utterance and a recurrent summary of the prior text. The second retains exact argument witnesses with origins. On natural pairs that hold the last user message and previous method fixed, full history helped distinguish different next directions. Matching the immediately preceding system text as well left just one pair in each population. An observed association with older context cannot establish which previous observation was necessary.

On the same chosen movements, changing the units in which calendar and clock arguments could be witnessed moved the exact test result by 22.37 points. A supplied reference year was necessary for interpreting dates without a year. Even a perfect selector is limited by the graph of available bindings. The combined projection still uses a supplied service frame, observes the recorded history after each decision and cannot select a destination outside the active service. No free-running planner is established.

## What should VSA do?

[Mention-level links](../../../experiments/effects/linked-results.md) attach each word to its own slot and incoming edges and learn a shared comparison against local coordinates. They improve complete destination selection on held-out schemas with local support. In 699 interventions, the desired coordinates stay fixed and an earlier value changes. Sensitivity comes from execution. Surface recovery is a separate loss. A typed result can preserve its own separators without granting the decoder access to a reference answer. These experiments leave open how to learn goals whose identity changes with earlier actions.

[Bounded clarification](../../../experiments/effects/branching.md) now links a predicted destination to a conditional plan over a supplied observation. A state may remain ambiguous about the row even after every requested projection is unique. A split must lead to certified leaves for every selectable option. This proof is relative to the proposed destination. It cannot certify that the projection captured the entire request. The observed omissions are an example of this distinction.

The current [toolVSS observation study](../../../experiments/effects/README.md) uses public descriptions and locally observed associations. Given a relation R and evidence V, the possible positions are the rows of R compatible with V. Each query selects a set G of coordinates. A read is determined only when every selected coordinate has a single, nonempty value across all possible positions. The selected coordinates and the recorded values must be evaluated separately. A unique projected value can still be wrong if V itself was misread.

The automatically observed change in spoken values is a noisy measurement of G. It can omit requested coordinates or add unsolicited ones. This distinction matters for learning a conjunction of destinations. The experiment starts after a result is supplied and has one fixed path for consulting it. Navigation among operations remains an independent question.

VSA can represent role, edge and participant together. Bind the label and value vectors, bundle the incident terms, retrieve a few candidate links. [Kleyko et al.](https://arxiv.org/abs/2111.06077) describe these operations and capacity limits. Preserve exact addresses, distinct alternatives, order and evidence alongside that sketch. A high cosine score cannot prove eligibility or predict cost without additional evidence. Distinguish three jobs experimentally.

| Question | Intervention | Outcome |
|---|---|---|
| Can we locate evidence in a conversation? | [E80](../../../experiments/e80_context_graph/protocol.md) compares current question, causal history, and extra syntax edges | F1 within conversation, location recovery, changes of value and actual quotation through tools |
| Can we find a path when given or taught an effect? | E81 explores the same executable graph with and without a goal | Correct grounded answer, unreachable goals and ambiguity within one effect |
| Can we find several destinations in an unfamiliar schema? | [E82](../../../experiments/e82_destinations/protocol.md) compares bound vectors and independent addresses with the same learned projection | Exact requested sets, grounded outcomes, changed availability and unseen services |

The [information audit and validation plan](../../../experiments/navigation/README.md) found that a fixed operation sequence passes every solvable single-record catalog presentation. These are component measurements. A decisive end-to-end test would couple a learned multi-goal projection to an executable branching environment. Hold the last question constant and independently change an earlier binding, the visible tools and their actual results. Also change irrelevant details. Hold out whole schemas and combinations of actions. Require satisfaction of all active goals with supported values, appropriate abstention when evidence disappears and preservation of unrelated goals across interruptions. Compare against equal-budget search and a model missing the history. A supplied goal, a retrieved sentence or a fluent fallback alone cannot pass this test.

## What remains unknown after a movement is proposed?

For each available contract, the coordinates are its roles. A candidate projects observed evidence onto each role or leaves it open. The residual relative to a recorded call is a set of missing, wrong and extra assignments, defined only when the chosen method matches. Before seeing the call we can estimate the probability of a correct complete step and separately estimate each residual coordinate conditional on the method. An unknown destination and an unknown coordinate require different responses.

[Evidence check](../../../experiments/obligations/README.md). Both ranking the whole step and finding the suspect coordinate improved on previously studied held-out dialogues. Losing complete trajectories when simply withholding doubtful steps rules out treating abstention as a solution. The next useful comparison must count recovered correct assignments and new errors, preserving exact links to earlier observations. Only after that can we test whether acquiring fresh evidence changes a trajectory.

[Choosing complete assignments](../../../experiments/operation_choice/README.md) measures a limit of the local search space. On 3,678 logged test operations, 602 required a different movement, 608 required changing an inherited assignment and 806 lacked a necessary addition. Of the 1,662 reachable exact assignments, 1,649 were selected before rejection. A model allowed only to append evidence cannot undo a binding. The next projection must make revision possible while retaining the source of each alternative. This ceiling says nothing about the cost of false activations.

[Revisable state](../../../experiments/revisable_state/README.md) retains multiple witnessed values on each role axis and an empty alternative. Holding scores and options fixed, releasing the constraint to inherit every preliminary binding improved exact test recovery by 1.50 percentage points. On operations where the recorded value actually changed since a previous call, 15 additional calls were exact. This distinguishes revision of a tentative interpretation from revision of a prior commitment. Causal sensitivity to corrections remains open.

[Paired histories](../../../experiments/paired_histories/README.md) test a particular symmetry of the position. Under a consistent renaming of an earlier symbol, an action should change only those coordinates that refer to that symbol. Of 400 dependent pairs with identical final exchanges, both whole calls were exact on 136 with machine observations and 34 with speech and method identities alone. On 1,782 unrelated renamings, 845 of 853 originally correct complete operations remained correct with full inputs. A renaming preserves relations. A correction can invalidate them and is a different test.

[Incomplete observations in training](../../../experiments/incomplete_memory/README.md) improved exact recovery on both sides of 400 dependent test pairs from 34 to 46 with machine values hidden. The full test set in that condition gained 33 correct proposals and 30 wrong ones. An intervention can improve an isolated ability without improving the net outcome. The availability of a witness, its selection and the decision to propose a complete operation have separate costs.

## Before the first action

[Anticipation](../../../experiments/first_operation/README.md) estimates the next observed destination over the entire public catalog, including the period before there is any service frame. Terminal supervision on these earlier positions improved destination recognition by 23.99 percentage points, with no measurable improvement to a complete first operation at the right time. An early prediction that has no effect on the next observation cannot by itself demonstrate planning.

An empty coordinate of the projection admits at least two explanations. The interlocutor may still need to supply the value, or the projection may have discarded its evidence. An operator that asks for the coordinate is useful only relative to an alternative, such as interpreting the evidence already present. Test whether the proposed action changes when the same evidence is moved into the prefix, and count unnecessary requests separately from newly acquired information. A recorded response after a particular question does not establish the effect of asking a different question.

[Predicting the next observed displacement](../../../experiments/next_disclosure/README.md) makes one conditional choice measurable. If the destination has multiple mandatory coordinates, which one will next receive a literal value from the user? Two histories at the same step can require distinct coordinates. On 247 such pairs with the correct destination and both decisions present, using the original assignments solved both sides 81 times. Exchanging them solved both sides nine times. This demonstrates sensitivity to the observed prefix. The target is a future observation under the recorded dialogue policy. It is not an estimate of the change in achievable outcomes caused by asking a particular question. That requires a comparison against waiting or interpreting the current evidence, and a cost for irrelevant interruptions.

## The goal and the map of enabled actions

A disabled operation makes a destination less reachable. Renormalizing the estimated intent over the remaining actions can also create an apparent change of goal. In [paired deletions](../../../experiments/question_value/README.md), 90 of 430 correct field nominations switched to another service question after removing the necessary service. Maintain a public representation of the original destination and project the action space separately. The [continuity experiment](../../../experiments/active_goal/README.md) enforces this invariant for a known catalog. The cost is visible when the original estimate is wrong. Its observed success at recognizing a matching history falls sharply when both the operation and the last exchange are controlled. A suspended task should retain evidence without forcing all subsequent messages to update its coordinates.

## Which uncertainty can an observation resolve?

[One additional choice](../../../experiments/one_clarification/README.md) tests the value of asking on the agent's own incomplete operation. Fix the role k and the offered set S. Three conditions must coincide for the answer to make the next operation exact. The operation and time must be appropriate, the requested value must belong to S, and the projection onto all roles other than k must already agree with the goal. No independence assumption makes the product of their marginal probabilities sufficient. Their conjunction can be checked from a demonstrated operation at training time. At decision time the future operation is hidden.

A cooperative simulated user made 247 choices from 889 interruptions, with 106 immediately correct operations. Strict test paths rose by 27, but 148 additional paths stopped on a wrong proposal. Supplying unrestricted canonical values increased both counts further. The gain from the observation competes with the risk of closing a partially wrong plan and with the cost of interrupting another path. A useful estimate of the position must distinguish these outcomes even when the visible set of unfilled fields is identical.

[Learning from paired continuations](../../../experiments/ask_or_wait/README.md) approximates four coordinates of the position before an interruption. These are immediate success, a path gained, a path lost and an added first wrong proposal. The learned score ranks immediate outcomes within a contract above the structural comparison on both recorded panels. Its estimated probabilities diverge from observed frequencies on test. This distinction matters for navigation. Ordering alternatives can succeed within a region even when the decision to move or wait depends on an absolute probability that fails to transfer between regions.

The intervention changes just one coordinate and leaves every other commitment in place. Even if the decision were perfect, this first menu would rescue at most 47 test paths. Of 4,201 dialogues, 2,858 require at least one different operation or decision about timing to follow the recorded path. A richer proposal should specify a joint alternative over time, method and assignments, and make clear which histories would distinguish the alternatives. Its test must count the first divergence, including cases where an apparent gain merely delays the failure.

## When is a different outgoing edge sufficient?

[Joint transition choice](../../../experiments/joint_transition/README.md) separates three sets for a prefix. The first contains the method nominations. The second contains one complete assignment for each method the interpreter can fill. The third allows all combinations of alternatives under the right roles. With waiting available, a recorded path is reachable exactly when every required transition belongs to the offered set at its recorded prefix. This criterion follows by induction with deterministic replay. It assumes access to the correct choice. It cannot evaluate other plausible paths.

The test ceilings are 797 of 4,201 trajectories for the second set and 1,326 for the third. The larger set ignores dependencies across roles. For 2,302 additional trajectories all required methods were nominated but some required information was unavailable under the corresponding role. Knowing which method to propose leaves two distinct questions. Does the visible history support a particular assignment? Which observation could supply what is missing? Combining the answers into a single score can teach the interpreter to withhold many wrong proposals while also withholding correct ones. A useful next representation would retain alternative assignments and the evidence on which they disagree, and evaluate how often a new observation distinguishes them without changing unrelated commitments.

## When does a shared observation change the path?

[Joint argument selection](../../../experiments/assignment_space/README.md) fixes the time and method of each proposed transition. The values still permitted for each role form the axes of a product space. A latent observation index can couple these axes by shifting the probabilities of values witnessed together. If changing that index affects only one role's distribution, the joint distribution still factorizes. A shift in the most likely value is a weaker diagnostic because probabilities may change without altering their ordering.

The measured dependence in this representation was small. Among 7,047 test proposals with alternatives on multiple axes, the median of the largest pairwise total variation distance from independence was 1.49e−9. Maximizing the whole assignment and maximizing its marginals disagreed once. Both yielded fewer complete paths than the original policy. Even a perfect choice at these fixed times and methods would finish at most 641 of 4,201 paths.

For a proposed transition, separate three questions. Was there an observable source for the required value? Did interpretation put that value under its intended role? Did the policy select it? A negative answer to the second question alone cannot justify asking the speaker for the value again. A test of representation should trace the first loss of a supported value and count the paths that actually reach that loss.

## Local frames and identifiability

A local observation can support several interpretations. Keep its origin, speaker, time and address, a type, a relation to a local reference and the resulting value when available. A canonical value is a projection for an operation. Preserve the relation and its provenance so that the operation can be recomputed when the reference changes. Shared entities or confirmed observations can connect two local frames. Equating two values in one frame alone does not justify identifying them across frames.

A small model can choose among typed transformations if their observable predictions differ. For two hypotheses f and g with f(r) = g(r) for every observed reference r, no amount of repeating those references can distinguish the hypotheses from these values alone. Useful observations include a new reference where the predictions differ, a type constraint supplied by a public contract or an answer to a question about the ambiguous relation. A taxonomy restricts compatible types, a frame supplies an origin, and a relation specifies which changes should preserve the intended operation. Treat all inferred links as revisable.

The [language experiment](../../../experiments/language_core/README.md) illustrates the limitation. A fixed offset and a weekday coincide at the training anchor. A seven-day change preserves that coincidence. Changing the weekday breaks it. The [early interpretation experiment](../../../experiments/shared_names/README.md) also shows that the timing of a representation matters. Changing a surface after binding cannot restore a value that was never offered.

A local policy needs to record its own intervention. The answer to an explicit question should update the requested role and its originating issue. An archived system question at the next step is unavailable until the policy itself has asked it. For a claim about navigation, a rollout must distinguish early arrival, missing information and an intervention that retrieves the missing observation. Keep recorded-prefix diagnostics separate from such a rollout.

### A useful observation and a useful action

In [local acquisition](../../../experiments/local_frames/README.md), the user is represented by a partial transition relation. The policy pays for the next observation by requesting a field. An available reply is evidence for a possible transition. Absence of that reply is ambiguous. The speaker could refuse, the dataset could be missing the branch or the extractor could have missed a disclosure. The experiment terminates in each case. Training a policy to abstain whenever no terminal can be reached therefore turns limitations of the simulator into behaviour. Among 8,105 target changes, 7,979 taught abstention.

A prediction error is a property of an observation under a model. The value of paying attention is a property of the **decision**. For a local position h, observation o and utility U, a fully specified decision model would compare the value of updating the decision with the value of continuing the old one.

```
a_old = argmax_a E[U(a) | h]
benefit(h,o) = max_a E[U(a) | h,o] - E[U(a_old) | h,o]
```

Assume the same actions remain feasible. An unlikely event can leave every action's ordering unchanged. A small shift near a decision boundary can reverse it. An estimated policy can also get worse after recalculation. [Matched observations](../../../experiments/local_frames/attention.md) test a restricted version by holding the available role questions fixed. The observed surprise signal alone did not identify a benefit. A future comparison needs real alternatives whose effects are observable, including evidence for when a candidate action is invalid. Keep missing transitions separate from verified refusals.

### Reference, presentation and acceptance

A set of alternatives returned by a tool, the subset presented by the agent, and the subset accepted by the user are three separate observations. Retain the actual presentation as part of the agent's own action. Reordering the unpresented alternatives should preserve an interpretation that has no dependence on order. A user can refer to a presented object and reject it. Require separate evidence for acceptance.

In the [result focus study](../../../experiments/result_focus/README.md), keeping all returned rows but hiding the system's utterances removes the only individual utterances identifying the right row literally in 1,258 of 1,636 links. Other evidence may still distinguish the rows. A replay that removes the original presentation while keeping the user's response measures robustness to missing observations. It cannot tell us how the user would have reacted to an agent's own presentation. Record which decisions were actually reached and whether a correct reference also led to the right next action.

### When is a reply available?

An observed transition in a dialogue is a triple of history, intervention and reply. The [intervention comparison](../../../experiments/matched_interventions/README.md) releases a recorded reply only after the agent chooses the matching structured request or confirmation. An observed reply can support a local transition. An alternative intervention that would require a new response remains outside observed support. If mismatches are considered failed actions during learning, the policy risks learning the demonstration's arbitrary ordering.

In a different environment, two independent measurements can be applied in either order if each remains enabled, the second observation is unchanged and both compositions reach the same relevant state. A set of requested fields alone cannot establish these properties of human speech. Distinguish a service that implements such a contract from a transcript in which the other ordering was never observed.


## Observation equivalence and the next movement

Two dialogues that start with the same observation, reader output, catalog and time origin are at the same public position for this agent. If their acceptable first actions are sets S_i, a single policy can match at most the largest number of sets containing any one action. For a randomized choice independent of the hidden record, the expected number is a weighted average of those counts. [Grouping actual openings](../../../experiments/indistinguishable_openings/README.md) makes some conflicts explicit. It is an optimistic bound because many messages occur only once.

[Estimating the evidence for the whole proposal](../../../experiments/proposal_evidence/README.md) after the agent had already chosen its questions left no opportunity for even a perfect ranking to recover more long test paths within that menu. [Giving credit to the set of supported next observations](../../../experiments/supported_questions/README.md) improved paths completed by grouping several independent questions. It did not establish a gain in navigation requiring multiple movements. To isolate adaptation, look for situations where two possible replies to the same public action require different subsequent decisions. Distinguish changing the operation or intervention from substituting a new value into an otherwise fixed call.
