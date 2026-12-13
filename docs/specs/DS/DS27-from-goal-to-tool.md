[Specifications](../README.md) › DS27 Brought over from goal-to-tool

# Brought over from goal-to-tool

> **DS27.** Tools brought over and tested; not yet wired into the machine.
> **Requirements:** [UR-40](../UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main), [UR-37](../UR.md#ur-37-the-kb-analysed-in-depth), [UR-38](../UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use), [UR-18](../UR.md#ur-18-instructions-that-call-an-engine-prolog-z3), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools) · **Functions:** [FS-09](../FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms), [FS-10](../FS.md#fs-10-instructions-that-call-an-engine) · **Qualities:** [NFS-14](../NFS.md#nfs-14-reuse-what-exists-complement-the-llms)

## Abstract: the request, in the owner's words

> "From goal-to-tool I would take what is useful, and I would mark it obsolete. Give up the branch and put everything in main, including the import tools and the verification tools. Do not start the implementation; only take from goal-to-tool what you think can be taken over as tools for us, import scripts and so on: what could become useful." ([UR-40](../UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main))

goal-to-tool (at `9ea294d`, 2026-12-11) planned and executed typed tool calls from semantic-goal circuits. It
is now obsolete; this repository takes what serves the machine. This page: what came over, where it lives,
how it was checked, what stayed behind and why, and what goal-to-tool's results teach. Nothing here is wired
into the machine yet: the pieces are tools, tested where they stand.

## What came over

| Piece | Here | What it does | Checked |
| --- | --- | --- | --- |
| **Streaming RDF importer** | `tools/import/rdf/` (`import-rdf`, `rdf-wires`, `rdf-dictionary`, `rdf-sqlite`, `zip`, `census-rdf`, `full-release-runner`) and `schemas/import/rdf-import.sop` | pinned Turtle-star archives (hashes checked) → schema-checked SOP shards → a compact SQLite: a term dictionary, forward and reverse statement indexes, a label index; quoted statements kept apart, literals typed, blank nodes scoped. Imported YAGO 4.6 in full: 534 million wires, 37 GB | `tests/js/rdf-import.test.mjs`, 4 integration tests (they need the SOP Lang schema checker of soplang-nlu) |
| **Reader of the compact store** | `tools/import/rdf/read-store.mjs` | `resolveIdentity(label, {languages, requiredClass})` and `readPredicate(identity, predicate)`, with ambiguity and truncation reported | through the importer's tests; the starting point of the `kb.find` adapter |
| **Wikidata property vocabulary** | `tools/import/wikidata-property/` | SPARQL results (pinned) → SOP shards → SQLite: 14,127 properties, labels, aliases, inverses, direct-claim IRIs; search with ambiguity | `tests/js/wikidata-property.test.mjs` |
| **Knowledge-world catalog** | `tools/import/world-catalog/` | audits every `k.*` world of sop-knowledge-worlds against a pinned revision; keeps shards licensed CC0 or public domain; projects scalar and set values into a lazily loaded catalog with lookup names | run on `bd6f83a` (`SKW_REVISION` set): 40 worlds, 509,755 wires read, 32,532 entities, 154,658 values, 21,135 lookup names, 10 s |
| **60 reasoning tools** | `tools/reasoning/` | Horn and propositional logic (forward and backward chaining, proofs and their checking, satisfiability, entailment, counterexamples), abduction (enumerate, minimal, discriminate, rank), induction (conjunctions, sequences, rule scores), graphs (paths, components, topological and critical paths, spanning trees), finite constraints (AC-3, MRV, search), exact rationals and number theory, statistics, units, intervals, matching, Bayes, entropy, expected utility, Pareto, minimax, set cover, information gain. Each has typed inputs, a work budget and a status (ok, partial, invalid) | `tests/js/reasoning.test.mjs`: every tool on its sample |
| **FinQA audit** | `tools/datasets/` | checks the pinned FinQA training release, runs its programs with the upstream evaluator's functions extracted safely (no imports, restricted built-ins), exports the audit as SOP | not run here: needs the FinQA release |
| **The knowledge documentation** | `docs/knowledge/` (sources, RDF import, Wikidata properties, semantics) and `docs/reasoning-tools/` | the import rules (identity, literals, SKOS, OWL, SQL), the build procedures, the semantics of each reasoning tool | links checked |
| a small SOP parser and serializer | `tools/lib/sop.mjs` | used by the importers | — |

Run them:

```sh
npm install                                    # n3, fflate, yauzl (Node 22.13 or later)
npm test                                       # 85 tests; 5 skip without the schema checker
SOPLANG_SCHEMA_CHECKER=../soplang-nlu/lib/schema.mjs npm test   # all 85
SKW_REVISION=$(git -C ../sop-knowledge-worlds rev-parse HEAD) \
  node tools/import/world-catalog/build.mjs ../sop-knowledge-worlds/ /tmp/world-catalog/
node tools/import/rdf/import-rdf.mjs SOURCE_DIR OUTPUT_DIR ../soplang-nlu/lib/schema.mjs 1000000   # a pilot
```

## How the pieces map to the machine

| Piece | Becomes |
| --- | --- |
| reasoning tools | engine TWires, generated from their definitions: each input field becomes a `tool.param` wire with its kind; the result's status decides whether the call is refused (invalid), accepted (ok) or accepted as partial; `epistemic` (entailed, candidate, summary) goes on the result wire. A generic tool module, like `tool.deduce`, not sixty hand-written ones |
| the compact RDF store and its reader | the `kb.find` and `kb.follow` adapter ([Knowledge](DS25-knowledge.md#6-what-has-to-be-built-to-connect)); results as statement wires with their source |
| the property vocabulary | the relation names `tool.kb-follow` can take, with aliases for tolerant lookup |
| the world catalog | a KB of common things with lookup names, small enough for the DGX Spark's memory many times over |
| FinQA audit | the first converter of [Step datasets](DS23-step-datasets.md): FinQA programs are step traces |

## What stayed behind, and why

| Part of goal-to-tool | Why it stays |
| --- | --- |
| the planner, `runAgent`, the thinking session, obligations, the 100-tool catalog's conversation and history tools | they solve the machine's problem a second way: a planner over typed contracts, where this repository predicts calls with a model and checks them. Two executors would diverge |
| learned obligations and the intuition models | a closed negative result (below); the ranking idea lives on in the model of this repository |
| dialogue, clarification, conversation memory | outside the present scope; context and preferences are handled as in [Context](DS11-context.md) |
| passage search and question-answering skills | tied to its reader and its runs; the retrieval ideas are in [Related work](DS21-related-work.md) |
| the browser bundles and demos | the machine runs as a library and a command line |

All of it remains readable at `9ea294d`.

## What goal-to-tool's results teach

- **Formalisation is the bottleneck, not the tools.** On 56 frozen two-hop questions over the knowledge
  worlds, supplying the entity and property path directly resolved 53; the same questions read by the rVSS
  reader gave 27 exact proofs (the relational-proof skill's README). The tools were right when given the right
  call. This repository's gate G1 measures the same thing first.
- **A learned planner without checked steps did not transfer.** The learned-obligations planner verified 0 of
  40 held-out requests before it was closed ([Feasibility](DS07-feasibility.md)). This repository trains only on
  verified traces and checks every call.
- **Bounded, pinned, hash-checked imports scale.** YAGO in full in under six hours on one machine, with every
  shard checked against the schema. The import side of the KB is not the risk; lookup quality is (gate G4).
