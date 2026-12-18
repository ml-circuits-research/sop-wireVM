# Multipart requests in committed sessions

This pilot combines statements, corrections, greetings, recall and drawing changes within one user request.
Every supervised request follows actual previous transactions and is checked on the typed menus with 66 and 95 operations.
These are verified reference programs. A separate matched training comparison will determine what the small policies learn.

## Reproduction

Use the installed rVSS reader in the sibling soplang-nlu checkout, the local SQLite build and the signed training and review modules in sop-llm-dataset.

```sh
source experiments/diagram_dialogue/env.sh
R="$(realpath "$DR")/references-round"
D=experiments/multipart
P="$R/expanded/multipart-training"
nice -n 15 node --test "$D/guard.test.mjs"
nice -n 15 python3 -B "$D/generate.py" "$P" --seed 731 --train-per-form 8 --eval-per-form 3
nice -n 15 python3 -B "$D/generate.py" "$P" --verify
nice -n 15 python3 -B "$D/preflight.py" "$P"
```

Generation requires a fresh directory. Verification reopens the signed rows, validates the saved syntax using soplang-nlu, reconstructs the declared semantic goals, and executes the saved programs unchanged on both menus. The CPU preflight then feeds each whole session through the native [training encoder](../compare/encode.mjs) and checks the ordered target calls, positions and STOP count without updating any weights.

## What is varied

- The [surface templates](forms.csv) define 18 families, with three phrasings per family for training and one each for development and test. [Context turns](contexts.csv) and [names, occupations, roles, places and labels](values.csv) have separate vocabularies by split. Exact utterances must be disjoint across splits, including context. Some requests such as questions about two names intentionally recur against different worlds within a split.
- Four training additions revisit actual approved first turns from `simulated-conversation-human-terra-actor-conversation-v1`. The generator checks the source and review manifests, the accepted vote and the exact public reading, calls, initial state and committed result for the [four selected sessions](continued.csv). After two additional committed turns about another subject and a drawing, the new target asks for both previously stored facts. The inherited row has zero training weight. These are extensions of simulated data and contain no owner conversation, evaluation probe or private simulator goal.
- All other contexts are short, fully specified scenarios. The [episode builder](episodes.mjs) knows the intended referents, property updates and required answers. The real executor binds each temporary subject and finding to an actual result. No code parses the user's text to assign a label. The syntax comes from CPU rVSS. With each step the policy sees the current state, current reading and previously published wires only.
- [The verifier](verify.mjs) checks the reopened graph for every old and new claim, including subject, property, value, speaker and source turn. It tests active values after correction, exact board changes, undo depth and unaffected objects. It calls the same [committedReplies](../compare/ui/committed-replies.mjs) as the browser, and validates every visible answer against its source, including report order and the declared greeting. A drawing comes last in a mixed program because this renderer appends the final drawing receipt. Its acknowledgement can be as terse as `arrow.`. The verifier checks the actual arrow endpoints in state. These checks do not grade fluency.
- The 95-operation runtime adds recent-topic metadata. We preserve those wires while replaying and compare all shared wires, effects and delivered lines against the 66-operation run. The [negative controls](guard.test.mjs) remove a report, switch its expected subject, omit a greeting, corrupt a fact or edit, or remove the final drawing receipt. All six corruptions must fail verification.

## Reuse in an A/B

Read `edition.json`, then verify `manifest.csv` and the SHA-256 of each uncompressed shard. The [preflight](preflight.py) exposes `groups(folder, edition, split)` for that purpose. Keep complete sessions together and retain the original order. Only `train` supplies updates. Use equal budgets in the two arms and record actual decision counts. Development templates are available for selection. Reserve test until the protocol is fixed. Every compressed CSV has at most 999 data lines plus its header.

Every episode starts empty. The 66-operation supplemental encoder expects `module="multipart"` (added by the group reader), `source`, `split`, `session`, `turn`, `example`, `text`, `syntax`, `calls` and `expected`. Every previous row is marked `context` for replay only. The final row is `target`. For 95 operations, feed the same rows through `expandedRequest` and rebuild the observations, including the extension's recent-topic wires. Never import serialized future markers or expected replies as inputs.

`expected` preserves the terminal native response for encoder compatibility. `delivered` and `sources` capture the full visible reply and provenance. Decode the latter two fields after CSV parsing by replacing `%0D`, `%0A` and then `%25` with carriage return, newline and percent respectively. `source_turns` lists the original speaker clock indices of the reported facts. Divide these indices by two to compare with zero-based request turns. Hashes use flattened SOP snapshots. Rejected episodes are isolated under `diagnostics/` if any fail.

## Measured pilot

The build took 88.6 seconds, re-execution of the archive 9.2 seconds and native encoding 3.0 seconds on CPU. Both verification runs used manifest SHA-256 `4a9d4ed62dfcc15b5c289715ccb00f52366c6d557e5bad08400457c84f6b9491`. The local artifact is `$R/expanded/multipart-training/`.

| Measure | Train | Dev | Test |
|---|---:|---:|---:|
| Supervised requests retained / offered | 436 / 436 | 53 / 54 | 54 / 54 |
| Context turns replayed with no loss | 1,068 | 130 | 132 |
| Distinct target texts, case folded | 337 | 46 | 45 |
| Target operation sequences excluding arguments | 14 | 13 | 13 |
| Fact or correction and question | 72 | 9 | 9 |
| Two questions, including the four continuations | 100 | 12 | 12 |
| Several facts and a question | 72 | 8 | 9 |
| Greeting, introduction and a question | 72 | 9 | 9 |
| Diagram change and recall | 120 | 15 | 15 |
| Visible parts delivered on target turns | 1,064 | 129 | 132 |
| Answers from prior claims | 560 | 68 | 69 |
| Two memory reports in the same request | 124 | 15 | 15 |
| At least one intervening turn since a recalled fact | 364 | 44 | 45 |
| Active fact and board before target | 124 | 15 | 15 |
| Corrections | 24 | 3 | 3 |
| Native supervised decisions including STOP | 2,160 | 261 | 267 |
| Of these, STOP decisions | 436 | 53 | 54 |

All 543 retained sessions passed independently on both menus, including 1,330 context-only turns. No eligibility decision depends on a small model. One synthetic development turn failed rVSS validation and is preserved with its preceding public world under `diagnostics/dev/` for regression work. It reads “My grandfather lives in Sofia and is a librarian by profession. Tell me their name please.”

At most four prior turns and 14 public session wires were visible, including previously committed roles. No case has ten prior turns or more than 100 public wires. The largest complete encoding used 82 positions on 66 operations and 86 on 95 operations. This is a controlled short-history comparison. Successful replay under supplied calls establishes data integrity. Learned performance remains unmeasured.
