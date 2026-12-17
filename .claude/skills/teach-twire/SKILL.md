---
name: teach-twire
description: Add or change a SOP wire, observation, relation or callable tool in WireVM. Check its contract, exercise the provider, obtain training examples by execution, train the relevant policies and test generalization in the actual application.
---

# Teaching a wire or tool

Start with the effect the user can observe. Read AGENTS.md, the consuming application, a neighboring contract and its tests. Determine whether the requested change needs a new type, a new operation or an additional example of an existing operation.

## 1. Scope

| Change | What to implement and teach |
| --- | --- |
| A new value or relation in an existing vocabulary | Extend the typed data and train bindings if necessary. Keep the operation reusable across values. |
| An observation, entity, relation or state wire | Declare fields and references. Identify its producer, consumers, provenance, lifetime and invalidation. Exercise it through its consumers. |
| An executable action | Declare its arguments and possible results. Implement the provider, refusal semantics and state transition. Teach selection and binding together. |
| A derived or composite operation | Show the simpler calls, where their inputs come from and which intermediate results are reusable. Test replacement of each available fact. |

Choose the smallest set of operations that composes across examples. Keep ontology entries and language variants as versioned data. State what the model chooses and what the runtime verifies. Look for conflicts with existing training examples before changing an action.

## 2. Contract and execution

* Declare the type in the owning SOP module. Use typed references and preserve repeated slots, speaker, source turn, scope, uncertainty and ordering where applicable. For a call, use a subtype of `tool.call`, reference slots and matching ordered `tool.param` declarations. For chat and drawing implement the action once in the portable JS provider, register the contract via the Python adapter and declare persisted state in the [state profile](../../../experiments/editor/world/). Keep other domain providers under `wirevm/tools`. Keep logic out of the generic VM and model.
* For the editor, add the operation to `worlds/editor/effects.sop` with its result types and allowed write scopes. Regenerate `node tools/effect-profile.mjs` and check it with `npm test`. Verify a bad result is refused before a later tool can read it.
* Load the real provider. Supply the relevant schema files and one or more types to the shared check. For example, run from the repository root

```sh
WIREVM_EDITOR_VERSION=2 python3 -m wirevm.teach contract schemas/tools/editor.sop schemas/worlds/editor/drawing.sop --plugin wirevm.tools.editor --type draw.view --type tool.draw-select
```

  This checks type declarations and registered parameters. Validate complete circuits through the owning SOP schema checker as well. A contract check cannot establish the quality of a policy.
* Run valid calls, unsupported requests, wrong or stale references and realistic compositions. Test missing data, multiple plausible targets, corrections, reversals, refusal without side effects and a previously supplied intermediate result. Test read and write permissions if applicable.
* For VM-backed transactions, `wirevm.teach.contracts.execute(vm, calls)` executes a demonstration in order, checking argument names and currently available references. Start with a fresh transaction. Commit only after the domain's completion and effect checks. Discard a failed transaction. For other runtimes use their execution adapter with the same guarantees.

## 3. Evidence and examples

Write the task's success conditions independently of the tool implementation. Record the public initial state and user text; obtain syntax from soplang-nlu. Preserve failure cases for diagnosis. Use demonstrations, simulation, search or source annotations to propose calls. Execute the actual tools. Derive parameters from input, declared knowledge, public state and earlier outputs. Hide goals, reference calls, future replies and unobserved state from the policy. Compare the resulting facts, answer and side effects with the independent goal. A correct outcome can come from multiple programs.

Make contrast examples with the same request and changed state, and the same state with changed request. Vary roles, phrasing, quantities and order. Include examples where the operation would be inappropriate. Keep families of near duplicates and whole conversations together across data splits. Identify inherited test material separately from fresh held-out material. Preserve semantically useful rows when a reader or runtime fails, with the failure and source recorded.

Use the project's dataset locations, manifests, licenses and Pworker conventions. Archive originals and run artifacts separately from processed teaching data. Use the same verified examples for policies under comparison. Persist source evidence, initial conditions, targets and checks. Derive intermediate observations in memory by executing the provider. Do not publish them as new training data. Include existing skills and mixed sequences in training and evaluation.

## 4. Choose the actual training path

* For stateful dialogue, drawings and their composition, follow [the editor workflow](../../../experiments/editor/README.md) and the latest experiment linked from [PLAN.md](../../../PLAN.md). Check public state, model inputs, per-step evidence, terminal effects, replay and schema validation. Run each policy with its own previous results. Verify the browser adapter when deploying.
* For another domain, inspect its provider and trainer. Reuse the shared contract and replay checks. If an adapter is missing, implement only what connects real examples, runtime and trainer. Document which stages run automatically and which need a domain-specific goal check.
* For the binary arithmetic benchmark alone, [the numeric example](../../../docs/specs/DS/DS29-teaching-a-twire.md) uses `python3 -m wirevm.teach arithmetic --help`. Its formulas, seeds, anti-shortcut checks and thresholds belong to that benchmark.

## 5. Verify and report

Run `python3 -m unittest discover -s tests -p 'test_*.py'` before and after changes, plus domain tests. Preserve the existing quality gates for the selected task. Compare old and new on the same frozen inputs with exact denominators, examples of errors, regressions and the actual command and results path. For multi-turn tasks report the first divergence, final outcome, unintended changes and recovery. Assess naturalness separately from task success. Publish compact models with compatible schemas, data fingerprints and deployment tests when a release is requested.
