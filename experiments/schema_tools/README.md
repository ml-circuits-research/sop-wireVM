# Schema operations on an editor session

This experiment checks whether an alternative interface can express the existing reference programs over one session graph.<br>
The native engine rolls back a failed batch but allows a change without reader evidence. The editor transaction preserves its evidence checks.<br>
Keep the experiment separate from the published menu and all training pending review.

## The boundary

Run `node --test tests/js/schema-tools.test.mjs` from the repository root with the editor Python environment and sibling soplang-nlu. The native probe loads only std.acts and w.person. A batch containing an invalid age rolls back. A bare name change with an arbitrary string succeeds, and both direct and inverse ask can read it back. The experiment therefore imports vocabulary and operates on the same browser editor graph used by the simulator. No second journal, turn handler or English reader is introduced.

The [extension](../../worlds/frames/boundary.json) may reuse eight specific types, including dialogue handles. It cannot import the drawing module. [Calls](../../schemas/tools/frames/ops.sop) have only reference arguments. [Result types](../../schemas/worlds/frames/profile.sop) and [data](../../worlds/frames/profile.sop) declare field, kind, direction and act handles. The baseline has 45 drawing operations and 15 dialogue operations. This interface keeps drawing and seven dialogue handlers, including clarification, reference resolution, owner and reporting. It adds ten selectable operations and one automatic observation. Its actual menu has 62 choices before argument checks.

* `frame-match` emits a pointer to a field and a pointer to a literal in the current reading. It runs once before any choice. The seeds are declared by hand, with some vocabulary from w.person. soplang-nlu supplies morphological alternatives. Each seed may also contribute one edge of synonyms from the imported k.words data. A match cannot add a fact. Unmarked predicates remain selectable.
* `frame-link` finds or provisionally allocates a typed child via one parent edge with a reader-backed role. A fresh kind requests another identity. `frame-find` checks identity lookup against the active inverse query. The present storage adapter supports one parent per child and one identity predicate. It does not merge people.
* `frame-set`, `frame-lookup` and `frame-confirm` consume subject and predicate pointers directly. Internally they use the editor address and ledger operations. An address created inside a call stays private. The existing report operation consumes findings. `frame-address` exposes an address for ask. `frame-update` and `frame-get` also consume the pending and clarification addresses produced by the editor.
* `frame-inverse` returns distinct entities and claim references for a field and value. `frame-related` follows one edge in either direction. Both return a typed set with the count of known matches. They are structured tool observations only. The editor still requires a response to finish a conversation turn. There are no reference examples for reporting these sets.

The [executor](frames.mjs) exposes wire and language inputs before seeing a target. Both wire encoders use the same constant table and dynamic match wires. The text view includes field names and labels, kinds, relations and the same match IDs, without templates or cue inventories. The executable contract, a substituted field from w.person, negative and corrected facts, late failure, unsupported acts and both query directions are covered by tests. A passing execution check shows representability. A policy has yet to choose actions.

The new set and link calls have four pointers. The existing wire network reserves three argument slots. Before fitting or exporting an alternative model the argument stride must come from its typed menu across dataset, network, checkpoint and browser. The experiment cannot be used with existing weights.
