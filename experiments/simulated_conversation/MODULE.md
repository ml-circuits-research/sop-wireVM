# SimulatedConversation pilot

We tested whether a simulated human and an external tool policy could reach a private goal in a shared SOP world.
`edition.json` reports attempts, verified sessions, reader errors, cost and diversity.
Keep raw records separate. The owner authorized reviewed, replayable examples for training on 18 December 2026. Exclude these sessions from development and test.

## Scope

The human knows the desired result and sees the conversation. The assistant gets the current request, public state, SOP tool contracts and feedback from the current transaction. This pilot freezes `history=false` and `protocol=single-sop-wire`. Each assistant decision is plain text containing one SOP wire or `STOP`. Provider function calling is disabled. Tools and rVSS from soplang-nlu produce all state transitions and syntax. No owner conversations or credentials are included.

All retained sessions reached their specific objective after replay in the common JavaScript executor. A successful final state can include failed requests or inappropriate intermediate actions. Inspect the turns before drawing conclusions about conversational quality.

## Files

Every CSV shard uses UTF-8, a header and up to 999 data records. Decode each cell after CSV parsing by replacing `%0D` with carriage return, `%0A` with newline and finally `%25` with percent. An empty cost is unknown. Indices start at zero.

| Table | Contents |
|---|---|
| `manifest.csv` | Relative paths, row counts and SHA-256 of the uncompressed bytes, schema and menu. |
| `catalog/` | Ordered, immutable public declarations shared by all contexts. Join the SOP column with one newline between wires and hash its UTF-8 bytes to verify `edition.json` → `stamps.catalog`. |
| `sessions/` | One verified session per row with its models, time, history setting and estimated cost. |
| `prompts/` | Exact role instructions, provider, upstream, model and instruction digest. |
| `objectives/` | Private goals for audit only. Each row gives a node property, directed edge, initial fact with possible correction and recall requirement, or a library answer with its original source. Never feed this table to the assistant. |
| `turns/` | Saved SOP world before and after the request, natural language, syntax, public circuit, committed program, response, errors, positions and prompt digests. Rejected requests leave the world unchanged. |
| `steps/` | Each decision with the accepted prefix, exact proposed text (`raw`), executed SOP call (`action`), observations (`result`), any error, STOP flag, transaction status, prompt digest and usage estimate. |
| `contexts/` | One snapshot pair per decision, including rejections and STOP. `public_before` and `public_after` hold visible dynamic SOP wires. `world_before` and `world_after` hold the saved SOP session. |

Join the two decision tables by `session`, `turn` and `step`. The machine's public circuit at a decision is the shared catalogue plus `contexts.public_before`. That circuit includes request wires, typed observations and the accepted prefix. The external policy receives its text projection and, after a refusal, the error feedback. The prompt digest is SHA-256 of the UTF-8 JSON array of the system and request strings. The private objective, proposal, later observations and saved checkpoints are outside the policy input.

## Transaction boundaries

* For a successful call the public context grows by the executed call and returned wires. An error or STOP leaves those visible wires unchanged. The `raw` column preserves malformed attempts too. A rejection has no executed action.
* `after_rejection` identifies a decision immediately following an error. `turns.repaired` means the transaction recovered and committed. Neither label guarantees semantic quality.
* `transaction` is `open` at intermediate steps and ends with `commit` or `rollback`. The saved parent remains unchanged until commit. Successful STOP publishes the executor’s actual new snapshot. On rollback even previously accepted calls have no durable effect. Their status is `rolled-back`, while refused decisions remain `rejected`.
* A reader failure has a turn record and no policy decision. A rejected turn has an empty committed program. Only verified sessions enter these tables.

## Measurements

Session length counts user requests, including failed turns. Per-session cost divides estimated USD across all attempts by verified sessions, counting each distinct cached exchange once per role and session. Unknown prices and an empty denominator give a null value. Raw totals count every decision. These are proxy usage estimates, not an invoice.

Diversity uses committed requests in verified sessions. It counts distinct case-folded nominal heads, the subset with an exact WordNet noun sense, and ordered sequences of operation types without argument values or STOP. A noun sense is a lexical proxy. Compare both the complete typed training corpus and an equal-size seeded sample without replacement. Development and test are excluded.

For replay and generation see [the pilot implementation](https://github.com/ml-circuits-research/sop-wireVM/tree/main/experiments/simulated_conversation).
