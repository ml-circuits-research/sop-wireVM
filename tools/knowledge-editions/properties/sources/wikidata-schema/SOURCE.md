# wikidata-schema: the Wikidata property vocabulary

- **What:** every Wikidata property (14,127) with its English label, other English names, description, datatype,
  classes, subproperty, inverse and related properties and stated equivalents in other vocabularies. Imported into
  `k.kinds.wikidata_property` (shards `k.kinds/shards/wikidata-properties-NN`).
- **Origin:** live queries of the Wikidata Query Service, https://query.wikidata.org/sparql , retrieved 2026-12-10
  23:39 UTC by the goal-to-tool project (`sources/goal-to-tool`): `vocabulary.json` (121,567 rows, sha256
  `64f3fb5369722a2865c83ab0225716f4eac17e45dc6a5dc06f95573137cd644a`) from the query `vocabulary.rq` beside it. Not an
  atomic dump snapshot.
- **Version:** 2026-12-11, the name of the export folder (`core.source="wikidata-schema 2026-12-11"`).
- **License:** CC0-1.0.
- **Attribution:** none required; Wikidata contributors.
- **How to fetch:** the export is kept in `external-data/wikidata-schema/2026-12-11/` (docs/worlds/LARGE-SOURCES.md);
  `node tools/import/wikidata-properties.mjs [--from <that folder>]` checks its sha256 and writes the shards. To
  query again, run `vocabulary.rq` at the endpoint (the result will be a later state of Wikidata).
