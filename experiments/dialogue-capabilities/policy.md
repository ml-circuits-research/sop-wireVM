# Dialogue capability probes

Terra met 14 of 24 private goals. Verified controls succeeded on 17, including all 14.
One failed colour reset cleared the whole board. Three paired requests each delivered only one fact.
This targeted diagnostic supplies no training records, model selection or estimate of general accuracy.

## Protocol

[panel.mjs](panel.mjs) contains three probes in each of eight groups. Each starts from an empty world. Every English setup request is read by soplang-nlu and executed as a complete, verified transaction. Each probe runs twice from its own restored snapshot, once using explicit SOP control calls, once using a fresh Terra policy with the typed 66-operation menu. Only the current request and the public world are passed to the policy. No transcript, fixture, goal or expected result is in the policy input. The two first-decision input digests must match. Both paths use the same 12-attempt executor and stop on repeated refusal. Each decision tape is replayed independently, including rejections, observations, reply, rollback and Save/Open state.

[assess.mjs](assess.mjs) checks the following separately.

- **Effect** covers requested writes, prior facts, people, associations, outstanding clarifications, the diagram and unrelated changes. A read must preserve those data. Topic, mentions and the turn clock may change. An unchanged state after rollback can pass this check alone.
- **Evidence** requires committed typed observations for the expected finding, update, object, set or knowledge source. The comparison probe checks delivery of the correct name via a finding. It cannot establish the reasoning used to select the older person.
- **Visible reply** checks the single text delivered by the executor. Both values must appear for paired questions. A write needs acknowledgement and correct state. A factual citation must identify the supporting source. The diagram direction must be correct.
- **Pass** requires all three checks and a committed transaction. A successful control is a witness that the interface supports the request. A failed control on its own cannot prove impossibility.

[checks.mjs](checks.mjs) includes deliberately broken evidence, a wrong-person write, an unrelated canvas edit, a refused redundant edit followed by a successful repair and a counterfactual comparison of two histories. [executor.mjs](executor.mjs) provides only the transport and control decisions. All parsing, transitions, source gates and commits run in the common implementations.

## Failure labels

| Label | Evidence required |
| --- | --- |
| Tool gap | Required operation absent even with accessible data. |
| Contract | A required value or result cannot legally be passed to the next operation. |
| Missing world | The policy lacks a distinction needed for the task. |
| Incomplete response | The necessary facts were found internally but did not reach the user together. |
| Planner error | A legal control succeeds from exactly the same public input and Terra fails. |
| Other | Ambiguity or cause not isolated. |

The classification is reviewed per probe. A structural failure exposed by a control may coexist with an earlier planner error in the actual trace. Both should be described. No label is sent to a model.

## Reproduction

Run in the repository root with the installed rVSS reader, rebuilt knowledge packs and the same nlu checkout as the result stamps. The default invocation is offline.

```bash
source experiments/diagram_dialogue/env.sh
export CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 15 node experiments/dialogue-capabilities/run.mjs
```

For a fresh, explicitly authorized run use an external folder and a dedicated registered pworker job. The paid path is optional and incurs API costs. Reusing the same folder replays completed turns and consults the external cache for unfinished work. A changed manifest is refused.

```bash
export PWORKER_HOME=$(realpath ../.pworker-home)
cli=../external/Ploinky-Worker/bin/pworker.mjs
O=$(realpath "$DR")/references-round/dialogue-capabilities
mkdir -m 700 "$O" || exit 1
node "$cli" job register --purpose review:wirevm-simulation --upstream openai-terra \
  --name wirevm-dialogue-capabilities --total 24 > "$O/job.json"
JOB=$(python3 -c "import json;print(json.load(open('$O/job.json'))['id'])")
nice -n 15 node experiments/dialogue-capabilities/run.mjs --paid --job "$JOB" --root "$O"
nice -n 15 node experiments/dialogue-capabilities/run.mjs --replay --root "$O"
node "$cli" job progress "$JOB" --done 24 --failed 0
node "$cli" job finish "$JOB"
```

Only mark the job complete after all 24 traces reproduce. The external directory contains private run records. Only the aggregate report and reviewed findings belong in this repository.

## Observations on 18 December 2026

The controls reach 17 of the 24 private goals. For three paired questions both findings and their individual reports are present before commit. The executor returns only the last report. Two set queries compute a set with the correct count but cannot stop with that output. None of the 66 contracts accepts `frames.set`. The colour default has no addressable grey literal in that request or the public catalogue. Finally the earlier city survives in the stored journal, but Athens and Paris followed by the same move to Berlin give byte-identical initial policy inputs.

**Destructive recovery.** Hub starts red with an arrow to Leaf. Terra first tries to set its colour to the literal “default”. The executor rejects the value. Terra then calls `draw-reset` and commits. The current board drops from two nodes and one arrow to empty, with the prior state still present in Undo. The transport counts a repaired refusal in this case. The goal fails. The same initial board with an explicit “grey” value passes. One trace shows a possible failure, without estimating how often it occurs.

A useful safety check would compare the requested scope with the proposed effects, including after a refusal. Any design for confirmation should keep a local property edit distinct from replacing the whole canvas. This probe adds no such handling.

| Probe | Terra verdict | What happened |
| --- | --- | --- |
| another-person | Pass | Ben and his city are stored separately from Ada and hers. |
| which-person | Planner error | Terra tries “my friend” as a pronoun, queries a set and retries the rejected operation. A role lookup followed by a city read and report opens a valid clarification. |
| named-person | Pass | After a refused pronoun lookup Terra finds Ada by name and reports Rome. |
| plain-role | Pass | The primary tutor role identifies Leo after the initial pronoun lookup fails. |
| secondary-role | Pass | A secondary role on the same person yields Boston. |
| unknown-role | Pass | It acknowledges the missing name without committing a new uncle. |
| pick-name | Pass | Clarification survives the drawing interruption. Selecting Ada yields Rome. |
| exclude-name | Pass | Excluding Ada yields Paris with a claim reference. |
| pending-city | Pass | The city write clears the outstanding question and preserves the diagram. |
| already-grey | Planner error | A redundant edit is refused. Stopping then rolls back. Inspection would have confirmed grey and preserved the board. |
| explicit-grey | Pass | Hub turns grey and the other objects survive. |
| implicit-grey | Contract and planner error | The default cannot be passed to the colour setter. Terra then clears the whole board. |
| both-self | Incomplete response | Terra reports Sam and stops. The control reports Sam then Berlin and delivers only Berlin. |
| both-role | Incomplete response | Terra reports Leo and stops. The control reports Leo then Boston and delivers only Boston. |
| two-people | Incomplete response | Terra reports Rome and stops. The control reports Rome then Paris and delivers only Paris. |
| inverse | Contract | The inverse query finds one resident of Rome. STOP is refused and the entity cannot be passed to dialog-owner. |
| count | Contract | The role query returns two entries. STOP is refused and picking from a nonexistent clarification fails. |
| compare | Planner error | Both ages are read. It reports “32.” to “Who is older, Ada or Ben?” The control can read and report Ada's name after the two ages. |
| correction | Pass | The correction changes Ada's city to Madrid and preserves Ben's city. The acknowledgement refers to “your friend”, which is less specific than the stored update. |
| source | Pass | Paris is backed by the capital fact, and the reply gives the Natural Earth version. |
| previous-city | Missing world | Terra supplies Berlin. The earlier city was Athens, hidden after the correction. |
| inspect-node | Pass | The visible node description identifies Hub as red. |
| arrow-direction | Pass | The edge identifies Hub → Leaf. |
| count-nodes | Pass | The drawing counter gives 2 and excludes the edge. |

The paired cases show two distinct limitations. Terra obtains a single finding each time. The [single-wire instructions](../api/single.mjs) explicitly direct it to STOP after a reply. The independent control issues both reports. Only the last is delivered by the executor. A useful follow-up would pair a composite answer operation with a protocol under which the policy can finish collecting the requested facts before it reports. No inference here isolates the prompt's effect on selection.

The [result file](policy-results.json) contains only versions, usage, hashes and per-check indicators. On the recorded run all 24 traces matched on independent replay. Cost came to USD 0.145467 for 89 API decisions including stop and recovery. The 89 successful API exchanges correspond to 20 committed transactions and 14 satisfied requests. Only 4 of 8 commits following a refusal meet the user's goal. The pworker job finished successfully, which means every request was assessed even if its transaction failed.

| Group | Control reaches goal | Terra reaches goal |
| --- | ---: | ---: |
| Same-role people | 3/3 | 2/3 |
| Role references | 3/3 | 3/3 |
| Interrupted clarification | 3/3 | 3/3 |
| Defaults and no change | 2/3 | 1/3 |
| Paired answers | 0/3 | 0/3 |
| Inverse, count and comparison | 1/3 | 0/3 |
| Corrections and sources | 2/3 | 2/3 |
| Diagram inspection | 3/3 | 3/3 |
| Total | 17/24 | 14/24 |

Among the ten failures, three have a successful control, three are incomplete paired answers, three expose contract limitations (including one destructive recovery), and one depends on a hidden earlier value. No further case required the residual “tool gap” or “other” label. An inaccessible result and a missing consumer are classified under contract here. Selection errors and weak contracts may both contribute to one incident.
