[Specifications](../README.md) › DS26 What blocks an iteration

# What would block an implementation iteration, and what to do about each

> **DS26.** Analysis.
> **Requirements:** [UR-39](../UR.md#ur-39-what-would-prevent-an-iteration-of-implementation), [UR-10](../UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](../UR.md#ur-14-validate-small-design-for-large), [UR-08](../UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark), [UR-42](../UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices) · **Functions:** [FS-22](../FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) · **Qualities:** [NFS-14](../NFS.md#nfs-14-reuse-what-exists-complement-the-llms)

## Abstract: the request, in the owner's words

> "What would prevent an iteration of implementation?" ([UR-39](../UR.md#ur-39-what-would-prevent-an-iteration-of-implementation))

This page: an honest list of what stands between the present prototype and a first real iteration (the gates
G1 to G3 on real text, then G4 with a real KB), most blocking first, with the action that removes each
blocker. Written 2026-12-13, after reading sop-knowledge-worlds, goal-to-tool and the SOP Lang library.

## Blockers, most blocking first

| # | Blocker | Why it blocks | Action | Size |
| --- | --- | --- | --- | --- |
| 1 | **soplang-nlu's trained readers do not run outside one machine.** 103 files under `strategies/` hold the absolute path `/home/salboaie/work/sopworlds/soplang-nlu/`; the models are outside git (`SOP_NLU_LOCAL_DATA`). **Partly lifted, 2026-12-13:** the library's `spacy-direct` strategy needs no trained model and runs here; every circuit now comes from it | the readers the library was built around (brainVSS, rVSS, combVSS) are still unmeasured; with `spacy-direct`, G1 falls 1.6 points short on GSM8K (93.4% of problems have every digit operand, 95% needed) | make the imports relative in soplang-nlu; publish the models as a release asset with digests; here, lift numbers from wherever a circuit holds them | small in code, mostly in another repository |
| 2 | **The KB of this repository is not connected to the knowledge that exists.** It reads its own small SQLite only | G4 (recall at k) cannot be measured on real knowledge; tool.kb-find has only toy or imported-number KBs | the adapter over the RDF compact store and lazy loading of knowledge worlds ([Knowledge](DS25-knowledge.md#6-what-has-to-be-built-to-connect)); the importers, the store's reader and the world catalog are now in this repository ([Brought over](DS27-from-goal-to-tool.md)) | small to medium |
| 3 | **Reading rules exist for one sentence shape.** Engines, events and summaries all need facts in their vocabulary, from syntax circuits | the engine path (E4) and the narrative proposals do not reach real text | a rule set grown from annotated data (CLUTRR, ProofWriter, MATRES), each rule tested on positives and counterexamples; meaning lifted by small steps where rules leave a choice ([Meaning in memory](DS28-meaning.md)); the semantic-goal layer's roles as a second source | medium, ongoing: this is the formalisation barrier |
| 4 | **No neural student.** M0 knows only the words of its training problems | real wording is varied; unseen words have no weight | M1 with word vectors or a small encoder, same examples, same closed-loop evaluation ([The model](DS05-model.md#which-student)) | medium; GPU |
| 5 | **Converters from dataset annotations to trace constraints** exist only for GSM8K's notes | every dataset of [Step datasets](DS23-step-datasets.md) needs one | one converter per dataset, in the order of intake proposed there | small each |
| 6 | **Library capabilities and reasoning tools are not yet behind TWires.** (The 60 reasoning tools are now in `tools/reasoning/`.) The planner (`std.plan`), composition (`std.compose`, `realise`), induction and abduction exist in soplang-words-lib; this repository only wraps the rule engine | decomposition and writing would be rebuilt instead of reused | engine TWires over them, in the pattern of `tool.deduce` (see below) | small to medium |
| 7 | **The menu is built in one stage.** Cost grows with TWires × wires² (E1e) | many TWires or a large working memory make a step slow | choose the TWire first, then each parameter | small |
| 8 | **Arm builds on the DGX Spark** | Python wheels, Node native modules and KB engines must exist for aarch64 | check each dependency before planning around it | small |

Blockers 1 and 2 decide whether the next iteration measures anything real. Both are small in code.

## A correction: reuse, do not rebuild

[Narratives and documents](DS20-narratives-and-documents.md) and [Decomposition](DS24-decomposition.md) first proposed
wire types and TWires of their own. Reading the project family showed that much of it exists. Both designs now
say so and build on it:

| First proposed | Already exists | What remains for this repository |
| --- | --- | --- |
| a method type of its own, decomposition by methods | `k.procedures` (methods with steps, preconditions, effects, alternatives, ranks) read by `std.plan`, a hierarchical task network planner (SHOP2 style) with choice points | done in the design ([DS24](DS24-decomposition.md)): methods are `k.procedures` wires, `tool.split` runs the planner as an engine; to build: the engine wrapper, the learned choice among methods, `tool.solve` in a child machine with local checks |
| `doc.spec`, document structure | `k.genres` (genres, their parts with counts, steps, moves, registers); `w.document` (a schema, no data) | the kinds of a `doc.spec` are the genres; `doc.*` stays as the tree in memory |
| `tool.compose`, `tool.realize` | `std.compose` (genre-driven composition from knowledge, every sentence citing its wire, a size budget) and `realise` | `tool.compose` and `tool.realize` as engine TWires over them |
| `tool.summarize` | `summarize` in the library's NLG functions | an engine TWire; add the aggregate summaries over events if missing |
| story elements | `k.story`, and the method "write a story" in `k.procedures` | reuse |
| inducing rules from examples | `induce`, `learnRules` (anti-unification, admitted on held-out cases) | an engine TWire, used to grow reading rules from data |

The designs keep the machine-side view (what a call looks like, what comes back, how it is checked); the work
they imply is **wrapping**, not writing.

## What a first iteration would be

Two tracks, because the first blocker is in another repository:

1. **Here, now, on a CPU** (no reader, no GPU): the experiments D1 to D7 of
   [the plan](DS08-plan.md#decide-first-experiments-that-choose-between-alternatives): how a new TWire is taught,
   ties as steps, decomposition with checks, the child's context, the menu in stages, the reasoning tools behind
   a generic tool module, the library's planner behind `tool.split`.
2. **In soplang-nlu**: its readers runnable outside one machine. Then G1 on 500 GSM8K questions, G2 with
   steps, G3 with M0.
3. **The KB**: the adapter over the RDF compact store; knowledge worlds by vocabulary, the imported numbers
   plus a percent wire; G4 on the problems that need a constant.
