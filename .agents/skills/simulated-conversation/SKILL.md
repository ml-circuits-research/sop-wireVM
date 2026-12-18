---
name: simulated-conversation
description: Produce and independently replay SimulatedConversation sessions for SOP WireVM using open dialogue or a hidden human goal, an external tool-using assistant through pworker, the soplang-nlu reader and the real JS executor. Use when creating, resuming, auditing or exporting simulated dialogue and diagram data. Keep the pilot isolated from training and test.
---

# SimulatedConversation

## Persistent training objective

Owner decision on 18 December. Count **supervised requests in real prior worlds**. The main long-context count is the intersection of at least ten earlier committed user turns and strictly more than 100 visible session wires BEFORE the current request. Report each marginal, the intersection fraction and unique sessions. Also count turns with both active facts and a board, actual recall across a detour, corrections, and multiple independent effects. Exclude catalogue, current syntax, current literals, current inference markers, undos on disk and future results from world size. Include previously committed session roles. Allow diverse unrelated prior worlds built by replaying independent commands. Track provenance, preserve meaning and split boundaries, and report these separately from natural histories. Never pad with repeated wires or feed hidden transcripts. Extend existing verified training sessions from their actual JS state and preserve lineage, previous turns as context only. Keep previous training targets and original splits intact. Measure coverage of every requested effect AND every delivered answer. A final success, long sequence, or many operations does not establish completeness. Owner chat examples are private tests only. See [SimulatedConversation](.agents/skills/simulated-conversation/SKILL.md) and [the plan](PLAN.md).

Report the density of long contexts among usable new turns as well as the counts over the existing corpus. Ten previous exchanges means the eleventh request can qualify. Count in the same public world the model actually reads, at the start of that request. A roll-back never advances the world clock. The 256-position policy budget still has to fit the whole request and all intermediate decisions. Preserve rejected turns and overflows separately. If you vary the teacher prompt, record its version and rerun the old tapes under their original policy.

A useful continuation can include several named entities and active facts, references, interrupted questions, corrections and a growing diagram, in varied order. Count what was committed. Evaluate multipart requests by independently specified user-visible changes, facts and answers. A transcript that contains multiple operations can still omit a question or overwrite an earlier answer. Retain examples of both failure modes for testing. Never reuse a held-out or owner-authored turn as a prompt or source for training.


Start in the sop-wireVM root. Read AGENTS.md, the current PLAN.md decision, [the runner](../../../experiments/simulated_conversation/README.md) and [the export contract](../../../experiments/simulated_conversation/MODULE.md). Confirm that the development comparison is complete before starting paid generation. Reuse an existing run when its inputs, actors and prompts match. A new edition needs a new output directory.

## Open dialogue for training

The owner approved a second protocol on 18 December. Use distinct SODA training conversations as seeds for an open exchange. The human sees their own prior turns, assistant replies and the public scene. The teacher receives the current request and public wires at each decision. It never receives a hidden answer. Archive the steps and replay them with the JS executor. Use [executor-only admission](../../../experiments/simulated_conversation/training.md) only for open and SODA training editions. Keep the reviewed comparison and independent transfer sessions separate. The completion and review requirements below apply to the earlier goal-based protocol.

## Check the experiment

- Keep the assistant on the real 66-operation typed menu with the normal 12-operation transaction limit. Give it only the current request, the public world and tool feedback. The assistant outputs one SOP tool wire per decision or STOP. No raw history is available to it.
- Let the simulated user see its private goal and speak freely. Keep the answer key and reference plans out of both model inputs. Take goals from the declarations and library. Include multiple turns, corrections and returns to earlier subjects. Never replace a failed response with a scripted answer.
- Use the real soplang-nlu reader. Preserve failed readings and record reasons. Never invent syntax, arguments or proof. Restore the serialized SOP world and replay through the same executor used in the browser.
- Run the offline tests below before sending real data. Use synthetic subjects only. Exclude owner conversations, personal data, keys and provider headers.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export PWORKER_HOME="$(realpath ../.pworker-home)"
D=experiments/simulated_conversation
P="$(realpath "$DR")/references-round/simulated-human-terra-sol"
WORKER=../external/Ploinky-Worker/bin/pworker.mjs
node --test "$D/pilot.test.mjs"
```

## Run and recover

Check the authorized budget, available upstreams and job status. For a new run, register exactly one PWorker job with purpose `review:wirevm-simulation` and the required upstreams. Save the job record under external-data. For example, for Terra as human and Sol as assistant, use the following commands after confirming the upstream IDs.

```bash
mkdir -p "$P"
if [ ! -e "$P/job.json" ]; then
  node "$WORKER" job register --purpose review:wirevm-simulation --name wirevm-simulation \
    --upstream openai-sol,openai-terra >"$P/job.json"
fi
JOB="$(python -c 'import json,sys;print(json.load(open(sys.argv[1]))["id"])' "$P/job.json")"
node "$WORKER" job show "$JOB"
node "$D/run.mjs" --paid --root "$P" --job "$JOB" --design recheck --seed pilot --sessions 5 --limit 12 --parallel 2 \
  --protocol sop-result --assistant openai:openai-sol:gpt-6.2-sol --human openai:openai-terra:gpt-6.1-terra
```

Use Terra as the simulated human for new runs. Use the actors and protocol in the run manifest for replay. When comparing two humans, keep the assistant and all five private goals identical and verify that only the human setting changed. Never copy openings between different actors. The historical pilot needs `--protocol single-sop-wire`. For a paired comparison use separate output directories, matching seeds, and only reuse human prompts with an empty history and matching request digest.

On interruption, inspect the last transaction and retry with the same arguments, job and directory. Leave the response cache intact. Run one writer per directory. Preserve every attempted session for local audit. Close the job with measured progress and failures when finished.

## Export

Run the offline export into a separate, versioned module in sop-llm-dataset. Check the destination before writing.

```bash
node "$D/export.mjs" --root "$P" --out ../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1
```

Verify the manifest hashes, model IDs, dates, exact prompts, maximum 1,000 lines per compressed CSV and separation from existing loaders. Only verified goals with identical replay may enter the module. Preserve each turn's before/after wires, syntax, actions, results, rejections and repairs. The owner authorized training on reviewed turns on 18 December 2026. Keep source modules separate. Require semantic review, independent replay from visible inputs, conflict and held-out checks before training. Report distinct sessions, utterances and programs per operation. Do not put any simulated training sessions into development or test.

Report attempted and retained sessions, lengths, cost per retained session including all attempts, distinct nouns and program shapes against a comparable sample, reader failures and representative errors. Report undefined cost per success if no session qualifies. Distinguish final task completion from the quality of individual turns. Record the command, edition, result and decision in PLAN.md. Commit just the reviewed files and keep raw traffic in external-data.


## Human-visible protocol

For new runs specify `--design recheck` for matched objectives, `--design observed` for varied training scenarios, or `--design board` for board edit outcomes. Never mix a new design with an earlier run directory. Provide the human with its own messages, delivered replies and visible diagram only. Replay each request including refusal termination. Use the [selection procedure](../../../experiments/simulated_conversation/training.md). Exclude duplicates and conflicting supervision. Reserve matched pilot goals for regression and keep evaluation humans and goals distinct from training.

For a held-out cohort use [transfer objectives](../../../experiments/simulated_conversation/transfer.md) with `--design transfer`. Declare the actors and number of attempts before generating. Use a different human model, fresh goals and independent categories on actual turns. Record acceptance per attempted turn, duplicates, conflicts and cost separately. Check interim review packets against final exported rows. Freeze with `--evaluation` and never pass those recipes to the trainer. Keep calibration repeats out of both training and transfer. A recovered answer to the next request does not repair an incomplete response in the current turn.

## Independent actors and next-wire supervision

For parallel simulations, register distinct jobs and seeds for agy and Devin. Check the configured
upstream IDs and actual models first. The `openai` transport names the pworker chat protocol,
including for the local CLI adapters. Preserve the actual model name and route in each edition.
Use the [cross-review procedure](../../../experiments/simulated_conversation/peer.md)
to have the other actor infer intent before inspecting the actual effects. No actor may grade
its own turns. A second opinion may be wrong. Review differences against the real public wires.

The observation for a decision is the request and public wires up to that step. A final objective
is useful for checking a complete session. It does not establish whether a particular call
or STOP was justified. Export missed objectives to a separate training-only review pool using
`--unfinished` as described in [training.md](../../../experiments/simulated_conversation/training.md).
Check the recorded omissions by replay. Never label an incorrect stop as a target. Do not turn
a local reviewer disagreement into a new requirement for a change in a different domain.
