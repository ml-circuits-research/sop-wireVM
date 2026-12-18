# SimulatedConversation pilot

We tested whether a simulated human and an external tool policy could reach a private goal in a shared SOP world.
`edition.json` reports attempts, verified sessions, reader errors, cost and diversity.
Keep this pilot outside training, development and test until the owner approves a separate use.

## Scope

The human knows the desired result and sees the conversation. The assistant gets the current request, the public state, function contracts and feedback from tool execution. The `history` flag records whether it also received prior visible messages. Tools and rVSS from soplang-nlu produce all state transitions and syntax. No owner conversations or credentials are included.

All retained sessions reached their specific objective after replay in the common JavaScript executor. A successful final state can include failed requests or inappropriate intermediate actions. Inspect the turns before drawing conclusions about conversational quality.

## Files

Every CSV shard uses UTF-8, a header and up to 999 data records. Decode each cell after CSV parsing by replacing `%0D` with carriage return, `%0A` with newline and finally `%25` with percent. An empty cost is unknown. Indices start at zero.

| Table | Contents |
|---|---|
| `manifest.csv` | Relative paths, row counts and SHA-256 of the uncompressed bytes, schema and menu. |
| `sessions/` | One verified session per row with its models, time, history setting and estimated cost. |
| `prompts/` | Exact role instructions, provider, upstream, model and instruction digest. |
| `objectives/` | Private goals for audit only. Each row gives a node property, directed edge, initial fact with possible correction and recall requirement, or a library answer with its original source. Never feed this table to the assistant. |
| `turns/` | Saved SOP world before and after the request, natural language, syntax, public circuit, committed program, response, errors, positions and prompt digests. Rejected requests leave the world unchanged. |
| `steps/` | Each decision, earlier published wires in this turn, attempted or accepted action, returned wires, failure reason, stop, prompt digest and estimated cost. |

Join on `session`, then `turn` and `step`. The public circuit for one decision consists of the versioned declarations, `turns.public_context` and `steps.prefix`. `steps.action`, `result`, `turns.after` and the private objective are unavailable when choosing that action. The prefix contains accepted tool calls and their results. Previous errors are available in the preceding step rows. The rejection column preserves the provider's sanitized function proposal when available. A rolled-back action does not commit any effect. A reader error has no policy step. All calls in a successful turn commit together.

## Measurements

Session length counts user requests, including failed turns. Per-session cost divides estimated USD across all attempts by verified sessions, counting each distinct cached exchange once per role and session. Unknown prices and an empty denominator give a null value. Raw totals count every decision. These are proxy usage estimates, not an invoice.

Diversity uses committed requests in verified sessions. It counts distinct case-folded nominal heads, the subset with an exact WordNet noun sense, and ordered sequences of operation types without argument values or STOP. A noun sense is a lexical proxy. Compare both the complete typed training corpus and an equal-size seeded sample without replacement. Development and test are excluded.

For replay and generation see [the pilot implementation](https://github.com/ml-circuits-research/sop-wireVM/tree/main/experiments/simulated_conversation).
