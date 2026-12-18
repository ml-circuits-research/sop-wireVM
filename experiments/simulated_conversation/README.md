# SimulatedConversation

This pilot checks whether a simulated human and an external tool policy can achieve a private objective over several turns.
The offline tests use real rVSS, SQLite and the JS executor with deterministic simulated decisions.
The owner authorized reviewed simulations for training on 18 December 2026. Keep original modules separate. Only replayable, reviewed examples are eligible, exclusively for training.

## Boundaries

1. `goals.py` samples private, structured objectives from the active drawing and dialogue catalogs, the imported role inventory, and knowledge facts assigned to training. Five successive sessions cover a diagram, people, objects with a pet, personal memory with cited knowledge, and a mixed domain. The code provides goals only. All actual human utterances come from the human API role.
2. The human receives the brief without library answers, its own conversation and a remaining message count. The external assistant never sees the brief, success checks, expected answers or an oracle action. The assistant gets only this request, public state and the current transaction’s feedback. The pilot accepts no transcript option.
3. `world.mjs` runs soplang-nlu rVSS on CPU, validates syntax, and restores the SOP snapshot at each turn. The [plain SOP adapter](../api/single.mjs) receives text through pworker and proposes one `@tN tool.operation key=$id` wire per decision or `STOP`. Provider function calling is disabled. The common executor allows up to 12 operation attempts per request. A refusal can be repaired. A failed transaction changes no durable state.
4. `outcome.mjs` checks the declared graph, roles, active personal facts, corrections in distinct turns, reported knowledge of previous facts and cited library answers backed by the original records. It also rejects unresolved questions. It never chooses an operation. Reaching an objective alone does not demonstrate that every turn was appropriate.
5. Each attempt stores the exact proposed text and the public SOP context captured by the executor before and after the attempt. An accepted call appends its result to that transaction. Only a successful STOP commits the new world. Export replays every proposal, including malformed text and refusals. The frozen instructions, request digests, both public contexts, tool results, errors, response and next durable snapshot must match. The Python training reader independently recomputes retained syntax in a fresh temporary cache. The exporter round-trips the table cells and checks the uncompressed digests.

## Run from the sop-wireVM root

Use Node 22, the normal rVSS Python environment, the checked-out sibling soplang-nlu and sop-llm-dataset repositories, and the built SQLite library. Export also needs the prepared typed training arrays from [the common comparison](../compare/) under `$DR/compare/typed`. No GPU is needed.

```bash
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
D=experiments/simulated_conversation
P="$(realpath "$DR")/references-round/simulated-human-terra-sol"
node --test "$D/pilot.test.mjs"
```

Start the paid pilot only after the development comparison. Register a pworker job for both upstreams with the purpose `review:wirevm-simulation` and set `JOB` to its ID. Server keys are managed by pworker. The default assistant is `openai:openai-luna:gpt-6-luna` and the default human is `openai:openai-terra:gpt-6.1-terra`. Override either through `--assistant provider:upstream:model` or `--human provider:upstream:model`.

```bash
node "$D/run.mjs" --paid --root "$P" --job "$JOB" --seed pilot --sessions 5 --limit 12 --parallel 2 \
  --assistant openai:openai-sol:gpt-6.2-sol --human openai:openai-terra:gpt-6.1-terra --protocol sop-result
node "$D/export.mjs" --root "$P" --out ../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1
```

`--limit` caps user messages per session. Each transaction still has the normal tool limit. The run stops on a verified goal, a human ending the exchange, or the turn cap. The number of sessions can increase with the same configuration. Use a new root for any changed experiment. Never launch two processes on the same root.

The external directory stores the run manifest, private objectives, individual pworker exchanges, atomic turn records and verification reports. To continue an interrupted run, repeat its command with the same root. Completed turns replay locally, and matching provider requests use the cached replies. Transport failures interrupt the run and require a retry. No credentials, HTTP headers or raw provider logs belong in git.

Export is offline and accepts only replay-verified sessions. A changed existing edition requires a new destination. Function-calling runs from earlier code cannot be resumed as plain SOP runs. See the [module format and metric definitions](MODULE.md). Inspect `edition.json` and the saved turns together, including reader failures, rejected actions, corrections and rollback. Publish totals across all attempts, even when none succeed.

### Matched openings

The Sonnet pilot used `--protocol single-sop-wire`. To replay that historical run, keep the original protocol, assistant and human recorded in its manifest. New sessions use `sop-result`, which explains that an existing reply and a finding emitted together already complete a report. There is no automated argument repair.

For the paired Sol and Terra pilots the seed, goals, human and five initial human messages are identical. The only reused human cache entries have empty conversation histories and an identical request digest. Later turns react to each model's own actions. The per-run estimates include these five messages at their original price. This measures the cost of reproducing each run alone. Do not add the estimates to infer the bill.


### Varying the human only

For the actor comparison, the assistant is Sol in both runs. Use the same seed, goal order, limit, instructions and `sop-result` protocol. The earlier `simulated-sol` run used `--human anthropic:anthropic-haiku:claude-haiku-5-5`. The new run uses Terra. Keep independent caches for the two actors, including the opening turn. Check that the two `run.json` files have identical goals and identical configuration after removing only `config.human`. The users can choose different words, order or lengths. Compare role consistency and the outcome for each goal. A solved task cannot certify all its turns. See [the independent review procedure](REVIEW.md).

## More varied private objectives

Pass `--design varied` with a new root and seed. Each cycle of `variety.csv` attempts twenty different outcomes once. These rows deliberately cover ten conversational goals, six diagrams and four interleaved scenarios. This is a coverage probe, without estimates of real traffic. Each row specifies private state and separate recall obligations. The actor independently samples an instruction from `styles.txt`. There are no example user sentences or correct calls in either file. Names, roles and knowledge use training pools only. The assistant does not see the design, goal, style, remaining turns or transcript.

Board checks include edge direction, relative location, selection and active layout. To certify a rename, the node must have had the original label under the same ID at an earlier committed revision. Temporary nodes must be present in an earlier revision and absent at the end. The original pilot remains reproducible without the design flag. Completion by itself does not approve any target.

## Revised human interface

Use a new root and an explicit `--design recheck --seed pilot --sessions 5` for the same five objectives. Use `--design observed` for diverse goals or `--design board` for the [board edits](board.md). The original empty flag and `varied` are preserved only for exact replay. Each revised human receives alternating labeled messages and the currently visible board after the last commit. Internal exceptions, the undo stack, source identifiers and internal facts are absent from that view. The assistant sees only the original request interface.

On a second identical refusal within the same accepted prefix, the opt-in simulator stops and rolls back the whole turn. Original API clients retain their existing contract. Both generation and independent replay check this switch. Historical committed retries with repeated refusals can supply context only. A single rejected attempt cannot supply a training decision. A clean program after that refusal still needs independent review and fresh execution from its public prefix.

We reserve the matched sets for regression. Do not silently replace a missing provider or call repeated objectives distinct goals. Record attempts and cost per approved turn including failed sessions. The separate training and transfer editions must have disjoint objectives and different simulated users.
