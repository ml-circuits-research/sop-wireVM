[Specifications](../README.md) › DS37 · Conversation state and planning

# What a conversation needs to retain

> „imbunateste chatul dar stai mereu in first principles, gaseste metode de a masura progres real ,general, sa nu fii obsedat de mici detalii si cazuri.”

[UR-56](../UR.md#ur-56-dialogue-through-tools) · [FS-30](../FS.md#fs-30-dialogue-planning) · [DS36](DS36-dialogue.md) · [NFS-13](../NFS.md#nfs-13)

This is a design and evaluation contract. The shipped system does not implement this design. The [E79 audit](../../../experiments/e79_prior_statement/README.md) shows why a new conversation model is warranted. A selector is bounded by the set of results that can be constructed from its inputs. No increase in classifier accuracy can supply an argument that no executable plan can obtain.

## Objective and the three limits

A useful conversational assistant maintains an intelligible exchange, grounds what it says, and helps the user advance the active purpose. A social purpose may be simply to be heard. A useful social response can contain no question and need no factual lookup.

Let H be the actual interaction history, S(H) its internal state, P(S) the executable plans, and R(p,S) the possible verified replies of one plan. Write A(H) for the set of replies a competent interlocutor would accept. Many different answers can belong to A. Three separate issues follow.

1. **Information.** If two histories collapse to the same state but require mutually exclusive answers, a deterministic policy on that state must fail in at least one. Test by holding the current user turn fixed and changing an earlier relevant fact, role or instruction. Also change an irrelevant fact. Success requires sensitivity to the former and invariance to the latter.
2. **Construction.** A necessary condition for success is that at least one R(p,S) intersects A(H). For tasks with a checkable property, execute alternative plans on isolated branches. Count whether a supported solution exists, even if the policy misses it. Failure to find one in a bounded search is an unresolved case unless the relevant alternatives were exhausted or an invariant proves impossibility.
3. **Choice and interaction.** Conditional on a viable solution, can the learned policy select it and maintain coherence through subsequent turns? An acceptable answer also depends on timing, tone and the user's purpose. Judge whole conversations separately. No exact match against a single transcript answers that question.

These limits imply different interventions. Restore lost information, add ways to construct and verify a result, or improve learned choice. Measure the limits before tuning a component.

## A graph of evidence, open issues and possible plans

Keep the transcript as immutable, ordered SOP turns. A working graph G has separate nodes for the following objects.

| Object | Required provenance and relationships |
|---|---|
| Participant or object | Mention, referring turn, candidate identities, speaker perspective |
| Event or proposition | Predicate, labeled arguments, modifiers, polarity, modality, attribution, source clause and time |
| Conversational act | Author, addressee, observed turn, links to which assertion it confirms, questions, denies or revises |
| Open issue | Who wants what, constraints, missing information, linked event, status and earlier revision |
| Execution result | Actual tool, input references, evidence returned and the branch on which it was obtained |
| Reply | Selected communicative act, licensed content and verified output circuit |

Preserve unresolved alternatives. A reported assertion, a belief, an expectation and a confirmed event have different commitments. The reader's edges are observations. A derived event is a hypothesis with supporting edges. An answer to a question can fill one argument of that event. A correction revises an affected link. Irrelevant information and provenance survive. A topic switch may suspend an issue without erasing it. A reference to a speaker inside a quotation cannot silently change the owner of the session turn.

There is a useful information order. For a *fixed* evidence snapshot and finite set of candidate interpretations W, a partial interpretation denotes a subset of W. Order these by reverse inclusion. The least informative state is W. Combining independent constraints is intersection. Retaining either possibility is union. An empty intersection signals conflict. Do not select an arbitrary member to hide a contradiction. Retraction is a revision of the active evidence snapshot. It can reopen possibilities, so it cannot be handled by monotonic intersection alone. Keep the graph as the operational representation. Materializing every possible world would be wasteful. This order describes the semantics of alternatives, not a requirement to enumerate them.

## Construct replies by satisfying an issue

A tool consumes supported graph references and returns new typed results with provenance. Each result narrows or expands the available next actions. A neural policy may rank salience, alternative links and the next useful call. VSA similarity can propose an edge. An exact reference and compatible evidence must still support a factual assertion.

1. Extract several candidate updates for the new message. Preserve uncertainty about identity, role, scope and event attachment.
2. Find the active conversational purpose. For an explicit question determine its missing argument. For a correction find the revised assertion. For a disclosure identify its event and the interlocutor's constraints.
3. Work backwards from a possible contribution to the required evidence and forwards from available facts and tool results. Both directions meet at a typed, executable binding. Only a plan verified forward from the real state can act.
4. Compare plans that advance different purposes. A useful contribution might answer, correct, acknowledge, draw a supported implication, ask about a genuinely missing part or acknowledge uncertainty. Asking a question is not intrinsically better.
5. Form the outgoing content from supported arguments. Social wording can be conventional. A factual contribution must be traceable to original evidence or a real result. Use the existing reader and decodeNL verification boundary. Record the actual speech act and its consequence only when execution succeeds.

**Example.** A user says their sister is helping them learn piano, then reports moving their lesson to Sunday. The state should preserve the learner, helper, activity and revised date. A request about who helps should recover the sister. A question about when should consult the revised lesson. Moving another person's lesson must leave the first one alone. If the user just wants to share, an unsolicited report of all four facts is an awkward reply even with a correct graph. This is an illustration, not a benchmark or a response rule.

## Evaluation contract

Keep three distinct panels, frozen before selecting a candidate. Hold out entire conversations and groups of related scenarios. Preserve hashes, speaker order, actual tool traces and the reader version. Separate simulated, corpus-supplied, and model-produced histories. The learner never receives labels for future events.

* **Task and memory.** Use complete sessions across domains, including corrections, delayed references, refusals and multiple issues. Score success of the whole goal, entity and role correctness, supported claims, revision and recovery. Include impossible requests where the correct outcome is explicit uncertainty. Give no credit for abstaining on every task. Report answer coverage, unsupported answers, and performance by domain and conversation length.
* **Causal use of dialogue.** Pair interventions on the same dialogue. Swap a relevant fact, actor or time, remove the source, insert a distractor, and rephrase. Score the whole group only if all required changes and invariances hold. Track separately where the reader, graph, executable plans, learned selection and renderer lost the necessary evidence. Require a positive control for every instrumentation path.
* **Conversational quality.** Retain complete, blinded and independently ordered conversations. People assess sustained relevance, naturalness, responsiveness, repetition, contradictions and recovery. Record reasons for the first breakdown and an overall preference, including ties. A user following a fixed transcript may be answering a different question. Flag such divergence and include interactive trials in any release decision.

Report uncertainty by whole conversation. Keep the candidate and comparison histories independent. Report regressions and coverage before averages. Use exact solution properties where available. Lexical overlap, number of distinct strings, model loss and reference reaction classification are diagnostics. None demonstrates general conversational improvement. Avoid combining disparate measures into a hand-weighted scalar. Promote a change only on evidence of useful end-to-end progress with the relevant tradeoffs visible.
