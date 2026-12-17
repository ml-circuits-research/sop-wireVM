# One world for conversation and drawing

We run the browser providers in Node during training and evaluation.<br>
A session is a graph of typed SOP wires, including entity relationships, pending questions and the current drawing.<br>
Persist the source examples and checkpoints. Recompute observations in RAM when fitting. See [current checks](../circuits/) and [the review](../../../PLAN.md).

[One pre-migration turn](comparison/single-person.md) shows the wires returned by the reader, stored in SOP, projected for the models and returned by each tool. Reproduce it with `conversation_run.py world world/field_replay` after the field audit.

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

## Module boundaries

The active editor declares [logical modules](../../../worlds/editor/modules.sop) using `core.module`. Each selected wire type has one owning module, named by an exact export. Ownership is independent of the filename. An operation can refer to its owner's types and direct imports from the shared set (VM, syntax, channel). Only the application host composes domain modules. Sharing a session does not grant a domain write access to another domain.

[The compiler](../../../tools/editor-modules.mjs) checks slot targets, base types, possible return types and [write scopes](../../../worlds/editor/state.sop). It narrows open reference slots to concrete target types in the generated profiles. The shared JavaScript executor checks reference targets on incoming circuits as well as operations, responses and state changes. Call outputs can refer to their own producing operation via the abstract `tool.call` type. Those links are also checked for producer identity.

All cross-domain exceptions have been removed. [Family registration](../../../worlds/editor/families.json) records the purpose and overlap check for each prefix. Keep calls in schemas/tools and [application types](../../../schemas/worlds/editor/) in schemas/worlds/editor. Every build is strict. Run `npm test` for invalid modules, an attempted cross-domain write, a value sourced from a drawing node and other negative cases.

These rules constrain the structure of selected editor circuits. They do not isolate arbitrary JavaScript code, limit the features visible to a model, or establish that a semantically appropriate property was chosen. The [review notes](../../../PLAN.md) distinguish the editor from the separate imported worlds.

## Output contracts

Each operation in [the editor](../../../worlds/editor/effects.sop) declares required results in order, optional results, repeatable types and permitted write scopes. A call that looks up a person, for example, returns a `dialog.subject`. Resolving a pronoun must also return a `dialog.binding`. A field lookup expects an entity and a predicate and returns a `dialog.address`. A downstream read cannot consume a drawing handle as its subject.

Run `node tools/effect-profile.mjs` with the sibling NLU source after changing a schema or a return declaration. The compiler checks coverage, result types and write scopes. The demo build and `npm test` check the generated profile against the SOP sources. The browser and simulator share [the validator](../../../browser/tool-contract.mjs). It checks each call and its completed result group before another model decision. Forward references within a syntax group are allowed. A reference to a future call fails. Immutable graph replacement checks the updated state, including surviving inbound links, before commit. The emitted role or label may still be semantically wrong. These contracts enforce structural compatibility only.

## What each policy can see

The durable graph stores IDs, typed links and values. A projection exposes the current board, selection, pending questions, active claims, topic, speaker and source turns. The executor resolves pronouns against the actual graph. The policy can still select the wrong tool. Earlier messages, their readings, retired claims and undo frames stay outside the policy input.

For toolVSS and wireVSS [shared JavaScript feature extraction](../../../browser/editor-wires.mjs) associates each live wire with pairs such as `type=draw.node`, `draw.node/label=api` and `property/colour=teal`. These include evidence from the present reading, paths, incoming roles and repeated slot indices. A reference can contribute the target type, distance to an earlier wire or evidence for its label. The address table keeps the exact ID. The vector is a lossy description of the candidate.

1. [Bind](../bind.py) the deterministic bipolar 1,024-component role and value vectors by elementwise multiplication. Add the products without thresholding. In parallel, sum the learned 80-component embeddings indexed by a hash of each whole pair. The 16,384 rows include padding. Hash collisions are possible.
2. Divide each sum by the square root of the pair count. Project both to width 192, add and apply layer normalization. Public constants have separate addresses and keys.
3. In [toolVSS](../policies.py), sum learned projections of all visible dynamic positions, divide by the square root of their count and combine with the current decision marker. Individual candidate keys remain available. In wireVSS, add positional embeddings and run five causal Transformer layers with three heads each. Read the current marker and contextualized candidate keys. The marker contains a choose signal, the number of previous calls on this request and the last operation.
4. Score 60 calls plus stop. Each chosen argument slot has a learned query vector. Use its dot products against the candidate keys with a mask for type and availability. At inference, return the ID at the winning address. Append the executed call, its observations and another marker before deciding again. The [current configuration](../../../worlds/editor/limits.json) allows 256 dynamic positions and 12 proposed calls. The host handles rendering, checking and halting.

[toolLLM](../gemma_data.py) receives [a text prompt](../../../browser/editor.mjs). The spelling hints list the exact IDs of copyable `vm.value` inputs. The active dialogue facts use the same serialized SOP wires as the two wire strategies. It emits SOP calls token by token before execution. A reference to a prior result must predict its ID. The executor resolves and validates the reference at the time of use. In the browser the 2,048-token budget reserves 384 positions for the program.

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

## Historical reproduction before the circuit migration

Use [the new procedure](../circuits/) for the current source. The remaining sections record the earlier experiments, data splits and settings. Their commands refer to the earlier checkout.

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

`world/batches` deliberately corrupts archived intermediate columns in memory and checks the assembled VSS and language batches. `world/inputs` exercises both encoders over train and development without fitting. `runtime_check` compares outputs and observations with the archive. `parity` needs a built demo and the reference checkpoints. The process writes small reports to the external work directory. No new wires.npz, bound.npy or gemma-data.npz files are used. After editing the [session schema](../../../schemas/worlds/editor/session.sop), run `node tools/state-profile.mjs` and `npm test`.


## Recorded checks

The [first run with role types](role-before.json) found 52 different end states. The [development](dev.json) and [test](test.json) audits after the grammar change report only differences in archived SVG hashes. The test was already inspected, so this measures regression and offers no fresh generalization estimate.

The [input audit](inputs.json) counts supervised examples after context-only requests. It ran before consolidating the identical FunctionGemma prompt formatter in JavaScript. The subsequent `world/batches` check passed with the shared formatter on 269 development requests from 256 sessions, 595 VSS decisions and 28,495 tokens including prompts. The [contract report](contracts.json) covers each callable tool with an actual request, schema-checked observations, and a state before and after. The three host actions to render, verify and halt are outside the model's menu.

## Historical paired training

The [manifest](dataset.json) pins the original supervised requests and a file of alternative initial boards. Keep all 730,491 original training requests. Present 165,398 of them a second time in 107,498 training sessions with another initial board, for 895,889 training presentations per pass. Each extra session contains only conversation calls. The loader verifies the original session ID and initial state hash, then executes the same programs with the same expected replies and checks that the new drawing is preserved throughout. It reads neither a new transcript nor saved tool outputs as policy inputs. No alternate episode enters the development or test set.

Each model selects its checkpoint by development loss on 20,670 requests. The two VSS models start from scratch and train for six passes. FunctionGemma starts from the pinned instruction checkpoint and updates 100,326,016 parameters for two passes with the tied vocabulary frozen. For toolLLM the JS prompt includes the spellings of current words in literal ID format. The list comes from the current text alone. A spelling does not constitute evidence. Only the executor can resolve an ID to a value supported by the reading.

The main test has 29,097 requests from 14,447 sessions. The models act on their own committed states. Evaluate the first tool and its family, argument binding, the executed effect, evidence for answers, and interference between domains separately. The independent 128 drawing dialogues require every step. Repeat the 388-session pronoun panel with four initial drawings. These are regression panels previously used for diagnosis. The training data, runtime and language prompt changed together, so differences from older scores cannot be attributed to a single cause.

To reproduce, first reconstruct the reference stream as described above. Then use the commands below from the repository root. Each submission prints a job ID. Wait for the relevant fit before evaluation or packaging. The browser checks need the local demo build. The two evaluation jobs write separate per-policy reports. Run the paired analysis after both.

```sh
N=experiments/editor
world_job() { bash "$N/paraphrases/submit.sh" "world-$1" "$N/conversation_run.py" world "${@:2}"; }
world_job wires-fit wire_fit both 6
world_job language-fit gemma_fit 2
world_job wires-eval evaluate-world toolVSS wireVSS
world_job wires-package package-world
world_job wires-parity parity
world_job wires-people typed
world_job contracts world/contracts
world_job language-eval evaluate-world toolLLM
world_job language-package gemma_export Q5_0
world_job explain-edits world/edit_audit toolVSS wireVSS toolLLM
world_job explain-fields world/field_audit training toolVSS wireVSS toolLLM
world_job isolate-field world/field_replay
world_job explain-roles references/role_audit
world_job wording world/wording wireVSS toolVSS toolLLM
world_job paired dialogue/measure paired
world_job install world/install
```

The optional wording comparison reuses [the previously frozen pairs](../revision/comparison/#reproduce) from `$DR/next/paired-wording.json.gz`, created with `paired_wording.py prepare` in the revision environment. One missing coordinate variant stays excluded from that comparison only. The main test retains its original request. The audit checks each session, held-out text, reading and target. It changes only the text and reading of each turn in the second run. The initial worlds are identical. Subsequent worlds depend on the executed calls. Report the visible effect only where an edit was requested. An unchanged current request can still follow a changed earlier request.

The edit audit groups failed visible changes by the earliest difference in tool order, then by arguments if the order matches. Exact programs that still fail are executed on the intended starting state. The property audit checks whether the value and its source were available before the question, whether the entity matched, and whether the requested field was read. Its separate person panel varies both the introduction and the final question. It cannot attribute differences to the question alone.
