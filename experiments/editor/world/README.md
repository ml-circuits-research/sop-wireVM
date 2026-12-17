# One world for conversation and drawing

We run the browser providers in Node during training and evaluation.<br>
A session is a graph of typed SOP wires, including entity relationships, pending questions and the current drawing.<br>
Persist the source examples and checkpoints. Recompute observations in RAM when fitting. See [the audit](../../../PLAN.md).

## API

[The state profile](../../../worlds/editor/state.sop) assigns each stored wire type to one write scope. A scope limits what a provider can replace. A typed reference determines identity. Matching labels or nearby text never merge two IDs. A view references an object and its revision, a claim references its subject and speaker, and an entity can reference its parent. New cross-domain links need explicit typed slots.

[The portable class](../../../browser/sop-world-instance.mjs) indexes IDs, types and incoming references. Snapshots are immutable. A provider reads with `get`, `one`, `select`, `related` or a bounded `connected` query. It returns a new graph with `patch(scope,{put,remove})` or `replace(scope,rows)`. A failed operation leaves the parent unchanged. The profile compiles the structural subset of core.type and core.slot used for storage. Validate application constraints and complete circuits separately with sopworld.

```js
import {SOPWorldInstance} from './browser/sop-world-instance.mjs'
import profile from './browser/state-profile.mjs'

const graph = SOPWorldInstance.fromSOP(profile, editor.saveWorld())
const facts = graph.select('state.claim')
const speaker = facts.length && graph.related(facts[0].id, 'speaker')[0]
const bytes = graph.toBuffer()
editor.loadWorld(SOPWorldInstance.fromBuffer(profile, bytes).toSOP())
```

[The editor adapter](../../../browser/editor-state.mjs) projects short-lived values for the tool implementation and commits its declared scope after each action. A multi-call request can use earlier observations. The user sees the commit only after finish and the relevant render checks. Failed requests leave the previous state available. A saved world contains the initial board, undo and redo frames, facts including corrections, the last edit summary, mentions, selection and questions. Treat it as personal data. Private frames and retired facts stay outside model inputs.

Pronouns use speaker and listener, compatible entity types, the current topic and most recent mentions. Tied candidates can require clarification. The WordNet hint distinguishes grammatical classes. It cannot change an established entity or override a declared role with the same pronoun set. Only actual tool calls create these bindings. A policy can still choose a wrong call or fail to record a fact.

## Python and Node

In the environment of `conversation_run.py references`, the Python adapter keeps one Node process per worker. Handles are local. Transfer UTF-8 SOP across processes. In Python, import the editor after setting the application flags.

```python
from pathlib import Path
from wirevm.tools.editor import Session

session = Session.open([('Client','blue'), ('Cache','grey')])
Path('example.sop').write_bytes(session.buffer())
restored = Session.load(Path('example.sop').read_bytes())
assert restored.dump() == session.dump()
```

Use `Session.open` for automatic placement or `Session.load` for a saved world. The old `Session.start(Canvas(...))` adapter represents fixtures with fixed positions and no automatic layout. Python records are projections. Modify persistent state only through the JS providers. Research benchmarks for unrelated tasks can still have their own Python providers.

## Supervision

Each new episode needs an initial SOP world (`initial_world` on its first record), current text, its versioned syntax reading, the reference program in SOP, ordering and split identifiers, and an independently defined expected outcome. A source can also specify intermediate requests used only to build context. Never copy a prior turn's text into the policy prompt. New data should describe an intended effect such as the edge endpoints or the requested font size. Store the source, provenance, reader version and manifest. No need to publish generated views, observations or SVG bytes.

The frozen reference edition still has its original columns. Its manifest and input CSVs are unchanged. The adapter imports its first board, applies each program in order and constructs the next public state, reading evidence and trace. Archived effect hashes and responses are regression checks. For a legacy hash mismatch, only automatic extents may be substituted in a disposable copy to verify the original hash. Explicit dimensions, requested properties and actual observations stay untouched. A failed effect check blocks fitting. Changes to SVG bytes alone are reported separately. A reader change requires refreshed syntax for affected requests.

Both wire policies share one in-memory encoding per invocation. The decision for each step sees only the executed prefix. The language policy receives the current request and public state in text and predicts its whole SOP program. It cannot see intermediate results during that generation. All policies execute their own proposed calls in evaluation, with an independent state for the expected result. A frozen demonstration replay tests the tools. It cannot measure policy accuracy.

## Reproduce

Use the [reference job launcher](../references/README.md#reproduction) and the source stream reconstructed from the dataset manifests. Run from the repository root. The last two jobs below fit new weights and are separate from the checks.

```sh
reference_job state/control
reference_job world/batches
reference_job world/inputs
reference_job runtime_check dev
reference_job runtime_check test
reference_job parity
reference_job world/contracts
reference_job wires
reference_job language
```

`world/batches` deliberately corrupts archived intermediate columns in memory and checks the assembled VSS and language batches. `world/inputs` exercises both encoders over train and development without fitting. `runtime_check` compares outputs and observations with the archive. `parity` needs a built demo and the reference checkpoints. The process writes small reports to the external work directory. No new wires.npz, bound.npy or gemma-data.npz files are used. After editing the [session schema](../../../schemas/tools/session.sop), run `node tools/state-profile.mjs` and `npm test`.


## Recorded checks

The [first run with role types](role-before.json) found 52 different end states. The [development](dev.json) and [test](test.json) audits after the grammar change report only differences in archived SVG hashes. The test was already inspected, so this measures regression and offers no fresh generalization estimate.

The [input audit](inputs.json) counts supervised examples after context-only requests. It ran before consolidating the identical FunctionGemma prompt formatter in JavaScript. The subsequent `world/batches` check passed with the shared formatter on 269 development requests from 256 sessions, 595 VSS decisions and 28,495 tokens including prompts. The [contract report](contracts.json) covers each callable tool with an actual request, schema-checked observations, and a state before and after. The three host actions to render, verify and halt are outside the model's menu.
