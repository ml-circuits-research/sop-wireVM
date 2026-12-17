# goal-to-tool: what the retired goal-to-tool project left to the worlds

- **What:** goal-to-tool was a tool planner fed by the semantic-goal reader of soplang-nlu, closed on 2026-12-11. Its
  general knowledge was inventoried in soplang-nlu `docs/handoffs/goal-to-tool-knowledge.md` (commit `cebe683`).
  Taken here: the Wikidata property vocabulary it queried (`sources/wikidata-schema`, `k.kinds.wikidata_property`),
  the PubChem elements table it vendored (`sources/pubchem-elements`, `k.elements`), its guide for importing RDF,
  SKOS, OWL and SQL sources (`docs/import-guide.md`) and its importers of YAGO, Wikidata5M and the Wikidata
  properties (`tools/import/goal-to-tool/`). Its passage indexes and the large sources it used are listed in
  `docs/worlds/LARGE-SOURCES.md`.
- **Origin:** https://github.com/ml-circuits-research/goal-to-tool
- **Version:** commit `9ea294d` (`core.source="goal-to-tool 9ea294d"` next to the original source).
- **License:** MIT (the repository's licence).
- **Attribution:** none needed beyond the MIT notice.
- **How to fetch:** a checkout of goal-to-tool at `9ea294d`.
