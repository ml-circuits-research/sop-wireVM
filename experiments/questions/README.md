# Open questions across drawing and dialogue

The executor replays eleven scripted cases with 34 user turns per profile, using real soplang-nlu readings.
Reference programs passed on the 75-operation and 95-operation profiles, including save and restore after each turn.
Keep this capability separate from model accuracy. A policy still needs to choose the right question, continuation and arguments.

## Contract

[Calls](../../schemas/tools/extensions/questions/ops.sop), [types](../../schemas/worlds/editor/questions/profile.sop), [effects](../../worlds/editor/questions/effects.sop) and [state scope](../../worlds/editor/questions/state.sop) belong to the questions module. The existing 66-operation menu and released model assets retain their contracts. The expanded runtime layers these nine operations above the original transaction and optionally the bulk operations.

| Operation | Role |
|---|---|
| `question-link` | Suspend an arrow with one fixed endpoint. Restrict the other endpoint to offered, live nodes. |
| `question-ask` | Ask for the missing value at a declared dialogue address. |
| `question-user` | Read and report a field requested by the user. Preserve an unknown value or ambiguous subject as an open user question. |
| `question-resume` | Supply a value from the current reader evidence for the explicit question. |
| `question-pick` | Select one offered argument of that question, then draw the arrow or read and report the selected person's field. |
| `question-cancel` | Close only that question. |
| `question-permission` | Record the target of a proposed deletion without performing it. |
| `question-confirm` | Prepare a removal for an earlier offer in a private approved transaction. The host must obtain approval for its precise target set before publishing the new session. |
| `session-selection` | Recall the previous selection and preserve its explicit-order flag. Bulk operations may consume it in the same transaction. |

The model supplies IDs and decides whether an utterance answers a question. The executor binds the question to its saved operation, author and turn. Bound argument rows hold the stable item ID, observed label, kind, slot and observation turn. The live VM checks input evidence and executes the resumed operation. It cannot consume a prior literal or a choice from a different offer. Closing a question emits a receipt. The open view excludes closed rows, while the saved graph retains them. Renaming or removing an offered item marks the original offer stale. Undo never silently reopens a stale offer.

The state contains one recent topic per domain and one most recent selection. A short answer can reach an older question even when the focus has changed. No operation parses the user's words or uses a hidden transcript. The host restores the graph using the expanded session profile and calls `questionState` to check question invariants. This also runs on direct board edits. A world with new types requires the expanded profile.

## Checks

Run in the project environment with the local reader, catalog and SQLite assets available.

```sh
node experiments/expanded/compile.mjs --check
node --test experiments/questions/questions.test.mjs
```

To repeat a comparison against exactly the same local syntax, use the cached readings made by the shared reader.

```sh
node experiments/expanded/read.mjs experiments/questions/cases.mjs "$R/expanded/questions.json"
QUESTIONS_READINGS="$R/expanded/questions.json" node --test experiments/questions/questions.test.mjs
```

The fixtures in `cases.mjs` define only texts, assertions and reference actions for replay. A policy run receives the current request and public world. The short checks in `verifyTurn` verify minimum visible effects. They are insufficient to exclude every possible unsolicited change. Separate tests cover evidence, ownership, tampering, approval, rollback, invalidation, selection order and undo.
