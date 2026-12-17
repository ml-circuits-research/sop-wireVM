# Schema operations on an editor session

This experiment checks whether an alternative interface can express the existing reference programs over one session graph.<br>
The native engine rolls back a failed batch but allows a change without reader evidence. The editor transaction preserves its evidence checks.<br>
Keep the experiment separate from the published menu and all training pending review.

## Combined candidate under review

[combined.mjs](combined.mjs) compiles 64 selectable calls with identities, or 66 with the [library host](library.mjs). The two new identity operations end the turn with a typed receipt. The two library calls can look up several domains in order, then read one field, follow one link or ask the inverse. Library results remain in the transaction, linked to their source records. A failed lookup or an unsupported field cannot make a personal claim. The baseline training launcher and the public demo still use their existing menus. Do not start a baseline job expecting this candidate.

The [input observer](../../browser/value-observations.mjs) runs before the first choice. Type and field pointers are exposed to all three representations. No decision can depend on the answer label during execution. The compact declaration table writes identical columns once per group. The formula `{suffix}` means the last segment of that row's identifier. The knowledge test expands all rows and checks the reconstructed table against the verbose original. The total token budgets remain fixed.

Run the [capability checks](../../tools/capabilities/) first, then `python experiments/schema_tools/run.py --types --workers 18 --out /tmp/markers.json`. The verbose comparison uses `--expanded` in place of `--types` and deliberately exits with a capacity error after reporting all counts. See the [owner report](../../PLAN.md) for both. Coverage counts each target address. Extra marks are deduplicated per request. Requests without an explicit address are counted separately. The counts describe the supplied targets and the evidence available before action selection.

## Original comparison

Run `node --test tests/js/schema-tools.test.mjs` from the repository root with the editor Python environment and sibling soplang-nlu. The native probe loads only std.acts and w.person. A batch containing an invalid age rolls back. A bare name change with an arbitrary string succeeds, and both direct and inverse ask can read it back. The experiment therefore imports vocabulary and operates on the same browser editor graph used by the simulator. No second journal, turn handler or English reader is introduced.

The [extension](../../worlds/frames/boundary.json) may reuse directly approved types, including dialogue handles. It cannot import the drawing module. [Calls](../../schemas/tools/frames/ops.sop) have only reference arguments. [Result types](../../schemas/worlds/frames/profile.sop) and [data](../../worlds/frames/profile.sop) declare field, kind, direction and act handles. The baseline has 45 drawing operations and 15 dialogue operations. This interface keeps drawing and seven dialogue handlers, including clarification, reference resolution, owner and reporting. It adds ten selectable operations and one automatic observation. Its actual menu has 62 choices before argument checks.

* `frame-match` emits a pointer to a field and a pointer to a literal in the current reading. It runs once before any choice. The seeds are declared by hand, with some vocabulary from w.person. soplang-nlu supplies morphological alternatives. Each seed may also contribute one edge of synonyms from the imported k.words data. A match cannot add a fact. Unmarked predicates remain selectable.
* `frame-link` finds or provisionally allocates a typed child via one parent edge with a reader-backed role. A fresh kind requests another identity. `frame-find` checks identity lookup against the active inverse query. The present storage adapter supports one parent per child and one identity predicate. It does not merge people.
* `frame-set`, `frame-lookup` and `frame-confirm` consume subject and predicate pointers directly. Internally they use the editor address and ledger operations. An address created inside a call stays private. The existing report operation consumes findings. `frame-address` exposes an address for ask. `frame-update` and `frame-get` also consume the pending and clarification addresses produced by the editor.
* `frame-inverse` returns distinct entities and claim references for a field and value. `frame-related` follows one edge in either direction. Both return a typed set with the count of known matches. They are structured tool observations only. The editor still requires a response to finish a conversation turn. There are no reference examples for reporting these sets.

The [executor](frames.mjs) exposes wire and language inputs before seeing a target. Both wire encoders use the same constant table and dynamic match wires. The text view includes field names and labels, kinds, relations and the same match IDs, without templates or cue inventories. The executable contract, a substituted field from w.person, negative and corrected facts, late failure, unsupported acts and both query directions are covered by tests. A passing execution check shows representability. A policy has yet to choose actions.

The new set and link calls have four pointers. The existing wire network reserves three argument slots. Before fitting or exporting an alternative model the argument stride must come from its typed menu across dataset, network, checkpoint and browser. The experiment cannot be used with existing weights.

## Translating the public edition

Run from the project Python environment with the [public editor data](../editor/circuits/) installed.

```sh
PYTHONPATH=.:experiments/editor python experiments/schema_tools/run.py --out /tmp/paired.json --workers 16
diff -u experiments/schema_tools/pairs.json /tmp/paired.json
```

[Translation](translate.mjs) consumes supplied calls. It uses an address output to check the immediately following consumer before folding a pair. It serializes the new program and parses it back. Each side starts from its own freshly loaded session. No previous text or gold state is supplied. Both run to completion, with their own subsequent states. A difference in the full SOP snapshot, reply or SVG rejects the whole session. Two negative controls corrupt a literal and a reference. Both were caught.

The [record](pairs.json) pins 540,048 sessions. All 332,695 structured turns had equal effects. Another 159,293 social and 453,403 drawing turns retained their original handlers. The independent session streams also reproduced 40,425 context-only turns. The weak WebMeet labels in development and test remain excluded. No failed translation to inspect. Approximately 134 seconds with 16 workers on the local CPU. The digest hashes ordered per-batch SHA-256 values for rows of split, source, session, turn and translated program. Batches end at the first session boundary at or above 256 turns. There is no second materialized training corpus.

This measures an interface change compiled to shared operations. Equality is expected and gives no estimate of learned generalization, correctness of the old labels, or choice quality.

## Measurements before fitting

Run the following after the translation check. This uses the original FunctionGemma SentencePiece tokenizer without loading a language model.

```sh
PYTHONPATH=.:experiments/editor python experiments/schema_tools/run.py --measure --out /tmp/measurements.json --workers 16
diff -u experiments/schema_tools/measurements.json /tmp/measurements.json
node experiments/schema_tools/arguments.mjs >/tmp/arguments.json
diff -u experiments/schema_tools/arguments.json /tmp/arguments.json
```

The [report](measurements.json) gives totals for each split, its query, mutation and ask subsets and all explicit fields. Per argument, divide choices by arguments for the mean number of pointers with the declared type in the prefix. A missing counter means zero. The [evidence calculation](arguments.json) also removes 49 static vm.value constants from slots requiring a current literal. Those slots are [listed explicitly](../../worlds/frames/arguments.json) and checked against their schemas. Such constants cannot be accepted by the dialogue providers. This calculation describes the allowed inputs. It does not implement a neural mask or measure its accuracy.

| Structured turns | Train | Development | Test |
| --- | ---: | ---: | ---: |
| Current calls per request | 3.21 | 3.23 | 3.22 |
| Alternative calls per request | 2.22 | 2.24 | 2.25 |
| Current pointers per request | 5.92 | 5.93 | 5.90 |
| Alternative pointers per request | 6.19 | 6.20 | 6.18 |
| Queries with explicit field | 115,858 | 2,573 | 4,648 |
| Correct field among declared matches | 95.29% | 95.57% | 90.75% |
| Same, adding one WordNet hop | 95.91% | 96.11% | 91.09% |
| Correct field alone with declared matches | 82.60% | 84.18% | 78.23% |
| Correct field alone with WordNet | 61.54% | 61.76% | 50.60% |

The read and yes/no query subset excludes 270 inherited test addresses from pick and pending. All 15 fields remain available regardless of marking. A cue does not decide whether a request belongs to dialogue. In the test set, 2,679 of 14,959 drawing commands have a direct cue and 5,881 have at least one cue with WordNet. The counts for social replies are 990 and 1,408 of 2,030. The observations are correlated within sessions and many training presentations repeat text with a different board. These are census counts for this edition.

The [first serialization](previous-text.json) exceeded the configured input allowance on 13 training and 26 test turns. The text interface now groups the same constant declarations by type and ordered slot signature, keeping every ID and value. Repeating the entire replay and encoding check produced identical program hashes and match counts. The longest input fell from 1,739 to 1,582 tokens. The output maximum including the turn delimiter was 75. No overflows on 945,391 presentations with targets. The maximum wire sequence used 165 dynamic positions. Only the metadata formatting changed. There is no truncation, weight update, or model quality result.

The contract tests cover an added field and a negative control. The held-out concept, renamed schema, unseen schema and end-to-end dialogue tests require fitted policies. Keep the development and test roles frozen. If choosing features based on this report, treat these examples as diagnostics and reserve independent dialogues for a final claim.

The measured morphology module comes from soplang-nlu at `810969e4d26a8c3db808a106c205a2e903b79fe7`. SHA-256 of `strategies/z3/src/lattice/morph.mjs` is `a9cf418ceee512f06a3224065d12fa895aff84e8934fab7372e9c1dad3cf42d0`.
