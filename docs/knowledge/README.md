# Knowledge: sources, import rules, tools

We tested streaming RDF import and indexed fact lookup.<br>
The [import report](rdf-import.md) documents the YAGO runs and the compact SQLite representation.<br>
Keep knowledge in external stores and access it through tools when evaluating tool use.

The machine-side view is in [Knowledge](../specs/DS/DS25-knowledge.md); what came from goal-to-tool, and why, in
[Brought over from goal-to-tool](../specs/DS/DS27-from-goal-to-tool.md).

| Page | What |
| --- | --- |
| [Sources and bulk import](sources.md) | how SQL, RDF, SKOS, OWL and batches become facts; what never happens at import |
| [Streaming RDF import](rdf-import.md) | the RDF importer: pinned archives, SOP shards, the compact SQLite, the YAGO runs |
| [Wikidata property vocabulary](wikidata-property.md) | the property vocabulary: queries, build, search |
| [Semantics and bindings](semantics.md) | why a fact permits a call |
| [Reasoning tools](../reasoning-tools/reasoning.md), [their index](../reasoning-tools/catalog-index.md) | the 60 reasoning tools now in `tools/reasoning/` (the index lists goal-to-tool's 100; the conversation and history tools stayed behind) |

Mappings from the knowledge worlds into `k.number` wires: `schemas/import/skw-numbers.sop`, read by
`wirevm/importers/skw.py`.
