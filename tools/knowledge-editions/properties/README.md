# Knowledge catalog with Wikidata properties

This edition consolidates the final useful sources of the retired knowledge checkout into WireVM. The SQLite package loaded by the six trained editors stays pinned to its original release. Changing that package requires another input validation and build.

## Build and check

Run from the WireVM root with Node 22 or newer. Use a new output name for another build.

```sh
node tools/knowledge-edition.mjs --out knowledge-properties
cd runs/knowledge-properties
node --test --test-concurrency=4 tests/*.test.mjs
```

The build reads the two base manifests in `schemas/worlds` and `tools/knowledge-worlds`, overlays the files listed in `edition.tsv` and verifies the source digests. The overlay preserves local work recorded at `8f376652c9c75e15c60830384bf026fd8a8e82d5`, including [14,127 Wikidata property declarations](sources/wikidata-schema/SOURCE.md), language data, additional importers and tests. The maintained engine is pinned in `engine.json`. The old checkout and historical training runs are unnecessary.

The original catalog index had 47,317 entries. Rebuilding from the retired source files indexed 60,805. The first pass compares regenerated artifacts with this rebuild, allowing only the new engine revision in the index. The second regenerates missing key vocabulary, verifies closed-class coverage and rebuilds the catalog. The resulting 46 knowledge worlds have 1,533 shards and 60,833 indexed words, version `a22c3eab384f`. Other imported schemas remain available in the assembled tree.

Use the absolute output path as `SOP_KNOWLEDGE_DIR` for offline NLU studies that require this edition. The directory is a generated artifact. Preserve changes to inputs and tests here, with updated digests in the overlay.
