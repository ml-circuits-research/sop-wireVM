# Selections and grouped edits

The drawing extension adds 20 typed operations to the existing menu of 66. Enabling the separate questions extension as well gives 95.
The executor tests exercise all 20 operations, including 14 arrows in a single revision and rollback of mixed drawing and dialogue edits.
The release menu and trained weights stay independent of this extension. Choosing these calls requires an expanded policy.

## Reproduce

Run the following from the repository root with the local SQLite build and the workspace soplang-nlu reader.

```sh
node --test experiments/bulk/provider.test.mjs experiments/questions/questions.test.mjs
node tools/editor-modules.mjs
python3 tools/check-collections.py
npm test
```

The fixtures use original English instructions and CPU rVSS readings. They provide an explicit program, replay the calls with the same argument masks and STOP position as the policy, verify the resulting graph and delivered reply and reopen the serialized session. This tests whether the tools can fulfill a request. A separate measurement in [expanded](../expanded/) tests whether a model chooses a useful program.

## Public contracts

[Operations](../../schemas/tools/extensions/bulk/ops.sop) use the active drawing module. The [world schema](../../schemas/worlds/editor/bulk/profile.sop) adds two constant types, an ordered list of current literals and a typed change report. The [profile data](../../worlds/editor/bulk/) declares ownership, allowed selection producers, effects and the seven constants. The loader checks these against the existing editor. No imported alternate drawing ontology or generator state is required.

Every name below has the prefix `tool.draw-`. Fields take typed wire IDs.

| Operation | Arguments | Effect |
| --- | --- | --- |
| `kind` | kind | Select nodes, edges, groups, or all objects. |
| `filter` | members, property, value | Restrict an existing selection to a matching property. |
| `near` | anchor, direction, kind | Select incident edges or neighbouring nodes. |
| `members` | group | Select the nodes belonging to a group. |
| `except` | members, target | Exclude one member. |
| `list` | first, last | Return the ordered reader-backed literals between two unambiguous endpoints, inclusive. |
| `named` | list | Resolve an explicit list of existing labels. |
| `nodes` | list | Add missing nodes and return the ordered selection, retaining existing nodes. |
| `bars` | list | Add successive label and amount pairs. Conflicting values require a separate explicit edit. |
| `arrows` | anchor, members, direction | Connect the anchor outwards, inwards or both ways, skipping itself and existing directed links. |
| `chain` | members | Connect successive nodes in an explicitly ordered selection. |
| `many-set` | members, property, value | Set one property. Labels require individual renames. |
| `many-copy`, `many-delete` | members | Duplicate selected nodes or propose deletion of selected objects. |
| `many-scale`, `many-move` | members, direction or position | Apply the corresponding node operation to each member. |
| `many-place` | members, relation, anchor | Place each selected node relative to the anchor. |
| `many-shift` | members, direction, distance | Shift by an explicit distance from this request. |
| `translate`, `resize-by` | target, x and y or width and height | Apply signed integer deltas to a node on both axes. |

The public IDs are `$draw.kind.node`, `$draw.kind.edge`, `$draw.kind.group`, `$draw.kind.object`, `$draw.direction.in`, `$draw.direction.out` and `$draw.direction.both`. Use the actual ID on each returned wire. For example, the following program works with the reading of “Create nodes Alder, Ash, Birch, Rowan, and Pine, then connect them in order.”

```sop
@t1 tool.draw-list first=$literal.Alder last=$literal.Pine
@t2 tool.draw-nodes list=$bulk.1.list
@t3 tool.draw-chain members=$bulk.2.selection
```

## Transaction and evidence

- [lists.mjs](lists.mjs) aligns exact `vm.value` evidence from nominal wires with the surface order of the current request. A gap can contain separators or a conjunction evidenced by the reader. No unsupported substring becomes a literal. Ambiguous endpoints, missing evidence and reversed ranges fail. Repeated endpoint spellings or labels fused by the reader may require separate calls.
- [actions.mjs](actions.mjs) validates every member against the live scene before applying the existing `edit` primitive. A chain requires explicit order from named nodes, an ordered pair or a selection derived from one. A kind query, group or automatically generated all-nodes set gives membership only. Multiple existing parallel edges survive unchanged. A selection must contain at least one valid member.
- [provider.mjs](provider.mjs) publishes one revision per changed grouped operation and verifies the complete final views against the original scene. A `draw.changes` wire identifies created, updated, removed and omitted objects or bars. A no-op returns a receipt without a new revision or undo entry. The native primitive currently reports a redundant operation by a specific error string. Only that exact rejection is treated as a no-op. An unfamiliar refusal aborts the transaction.
- [native.mjs](native.mjs) reuses the editor VM for native actions across a grouped edit. Selections crossing into a native operation are reconstructed with private pair/include calls and checked again. The final graph goes through the VM's normal preview, image verification and halt. The host sees one candidate world, one clock tick per speaker and at most one new undo frame. The public plan keeps its 12-call and 256-position limits. The work inside an operation still grows with the selection.
- A delete yields a private candidate with `consent.targets`, including any dependent edges or dissolved groups. The host must call [confirmModelReset](../compare/ui/reset-consent.mjs) before adoption. A refusal discards the entire proposal including prior dialogue writes. A successful executor return alone does not constitute approval.
