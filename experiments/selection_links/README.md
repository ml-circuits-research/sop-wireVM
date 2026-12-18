# Linking one source to a selection

The pilot tests a single operation on a selection produced by the existing tools.
The verified program linked 56 destinations in two public calls and one STOP.
The 66-operation menu, training data, browser bundle and published policies are unchanged.

## Reproduce

From the repository root with the local library build and sibling soplang-nlu checkout installed, run

```sh
node --test experiments/selection_links/links.test.mjs
```

These are executor checks with prescribed programs. The tests obtain syntax for fresh English requests from the actual CPU rVSS reader. They check the state, delivered receipt, rendering, call limits and argument masks. They give no evidence about a model's ability to choose the program.

For “Link Harbor to every other node.” on a board beginning with Harbor, the first return is a `draw.selection` with one `member` per node, including Harbor.

```sop
@t1 tool.draw-all revision=$rev
@t2 tool.draw-link-selection from=$obj1 members=$d1
```

The second call can use a selection from `draw-pair` or `draw-include` as well. The model supplies the actual source handle and a previously published selection. The provider skips the source, preserves every existing parallel edge with its label and style, and creates only missing outgoing edges. A reverse edge alone still requires a new outgoing edge. A fully connected selection gets an unchanged receipt and no undo frame. The internal VM uses one read-only inspect in that case to complete the transaction.

## Results and limits

Each row below starts from an empty set of edges on the automatic row layout. The request and reader stay fixed. The native control calls `draw-all` first. The private budget in the last column is enabled explicitly via `{expand:true}`.

| Nodes | Missing arrows | Native 12-call budget including selection | Public positions through STOP | With expansion |
| ---: | ---: | --- | ---: | --- |
| 12 | 11 | succeeds | 76 | unnecessary |
| 13 | 12 | rolls back | 80 | succeeds |
| 14 | 13 | exceeds budget | 84 | succeeds |
| 55 | 54 | exceeds budget | 248 | succeeds |
| 57 | 56 | exceeds budget | 256 | succeeds |
| 58 | 57 | exceeds budget | exceeds 256 | rolls back |

The original menu can explicitly request 12 arrows if it skips selection. We verified that on 13 nodes. A thirteenth arrow fails. With the extra operation the public call count stays at two, plus STOP. The engine still executes one selection and one ordinary edit per missing edge. The isolated VM gets a private maximum of `public limit + max(0, number of nodes - 2)`, allowing up to eleven selectors and at most one arrow per other node. That allowance is disabled by default. Neither caller's limit is mutated. The unchanged working memory and position checks still apply. Different requests, layouts and saved world states can hit these limits earlier.

## Integration boundary

- `load.mjs` adds the declaration from `links.sop` to a local copy of the menu. It checks the drawing owner from `extension.sop`, the two ordered argument references, existing base types, result types and document write scope in `effects.sop`. The imported `w.diagram` and `w.drawing` cover objects and properties. The live `draw.node`, `draw.selection`, `draw.edge`, `draw.view` and `draw.result` already supply the needed types.
- `provider.mjs` is portable JavaScript. `linkSelection(runtime, loadLinks(runtime), session, reading, calls, options)` consumes a complete selection prefix ending in the link operation. Every target is checked against its actual causal prefix through the shared structural encoder. It delegates all edits, validation, SVG checks, history and commit to one editor transaction. The public observations include one final revision on change, every new edge and changed view, final focus when applicable, and a checked receipt referencing the links. Primitive receipts remain in the separate `execution` trace. The host's saved last-edit explanation still describes individual arrows.
- Nothing is registered globally. To ship, register the extension in the drawing module and effect profile, expose it at the shared step boundary with an explicit decision on private work limits, and reconcile the delivered receipt with the host's last-edit explanation. The pilot accepts a terminal operation after selection calls only. A later call consuming its outputs would require a native step hook. A new menu needs separate training targets and policy exports. The 66-operation weights have no logits for this extra action.
