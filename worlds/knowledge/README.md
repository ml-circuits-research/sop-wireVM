# Optional SQLite knowledge package

We read all 1,526 imported fact and vocabulary files and checked their original hashes.<br>
The portable profile accepts 503,500 records with 499,705 distinct IDs. The 17 databases occupy 36,347,746 bytes in transit.<br>
Load selected domains on demand. Keep citations and the distinction between library evidence and session claims.

## Deployment

From the repository root, run `npm ci`, `npm run build:knowledge` and `npm run test:knowledge`. The output is under `runs/knowledge/`. The build includes SQL.js for browsers, its license, source notices, the compiled schema profile, per-file integrity hashes and a database per partition. Keep it as a separate static asset directory. The package can be rebuilt from tracked sources. The demo currently does not load this directory.

Use [the build record](build.json) from a trusted application release. The catalog controls which files can be opened. Verify its SHA-256 before handing it to [knowledgeTool](../../browser/knowledge-context.mjs), as in [the check](../../tools/knowledge-check.mjs). Supply SQL.js and a fetch function returning the named gzip file as a Uint8Array. Gzip decompression uses DecompressionStream. A two-database cache is the default. Uncompressed databases occupy 194,629,632 bytes in total. Each database is below 29 MB. Fetch times and browser memory still need measurement on real devices.

Both the builder and runtime use the pinned SQL.js SQLite engine. Catalog version 3 stores the SHA-256 and length of each uncompressed database. Gzip is transport only and its size varies by compressor. Each member is decompressed with the catalog size bound and verified before SQLite opens it. The regression uses different gzip encodings of one database and corrupts a database byte.

## Value observations

The build also writes a 153,468-byte types.json, SHA-256 checked through the catalog. It contains 2,751 source rows for 1,940 normalized strings from the [declared kinds](../frames/signals.sop). One record per matching kind is sufficient to cite an observation. Numeric input is validated against vm.num.value. The model sees a typed observation for the matching literal. A city may license more than one field. This index never selects a tool or updates a personal claim.

## Contract

```sop
@t1 tool.knowledge-find query=$literal.cats source=$knowledge.general
@t2 tool.knowledge-get batch=$batch.t1 field=$kb.legs direction=$direction.value
```

Each call takes one typed source. Multiple calls may reference different domains. A query must be backed by a current vm.value. The provider requires the soplang-nlu lemmatiseWord function. Identity keys of exposed records rank ahead of inverse keys and incidental mentions. A literal wins a tie, followed by reader lemmas and then an unambiguous core.word declaration. The batch reports term, matched form, basis and any alias ID.

The optional candidate imports the [module](modules.sop) and [contracts](../../schemas/tools/knowledge/lookup.sop). The frozen 60-operation baseline remains available. The [access declarations](access.sop) expose a single hop from a declared subject to one field, or back from a field value. The temporary fact references the original record, batch and source, including the partial assertion flag. The response keeps separate values from different sources. Calls with missing proof fail the transaction. No private session claims are created.

Lookup uses bound SQLite parameters and normalized whole literals on identity keys and the [declared additional keys](domains.json). No free SQL and no full-text inference. The response contains the bounded SOPWorldInstance, source paths, digests and licenses per returned wire, per-source counts and an overflow flag. The host can supply the returned context to subsequent tools. It must keep this evidence separate from facts about the speaker. A result may represent multiple senses or conflicting claims. A missing result is unknown.

The current policy admits 32 wires and 32 KiB per query, takes one source per call and keeps reference targets together. These are resource limits. A hit is not a truth judgment. No ranking quality is claimed. Repeated identical IDs within different files retain the source records. Conflicting definitions fail the build.

## Audit and gaps

Run `node tools/check-world-schemas.mjs` to check the library against the embedded engine. Run `SKW_NO_CACHE=1 node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs` for the imported validator. It additionally checks native rules, file licenses, and combined shards. Run `node tools/knowledge-audit.mjs` for the [stricter standalone snapshot audit](../../schemas/worlds/fact-audit.json). Recompute reviewed manifests via `node tools/knowledge-audit.mjs --write` and `node tools/knowledge-build.mjs runs/knowledge --write` only after inspecting source or contract changes.

The adapter preserves multiple parents, repeated roles, bounds and quoted enums. The [compatibility declarations](adaptations.json) expose the existing k.charts.rank type and permit a string when the declared join resolves to a string-valued identity. All six affected assertions refer to an existing action named “fly away”. The immutable source schemas and original facts remain byte-identical.

The response separates 503,293 complete records in `context` from 207 partial assertions in `assertions`. The latter require an identity, a source and at least one substantive property. They cannot be used as complete objects. For example, an assertion that a triangle is a polygon does not provide its sides. Neither view may be silently promoted to a statement made by the user. A build with any unresolved component fails. The 7,188 core.word wires and 9,964 other wires outside k.* are counted separately. Old reader and planning rules are never invoked.

The check used an actual stored rVSS reading and queried two local databases in Node. It observed 17 general hits and 15 language hits. In one run opening and querying took 524 ms after loading WASM. Among 100 cached repeats the median was 0.64 ms and the 95th percentile 1.82 ms. These measurements exclude network transfer and model inference.

## Regression check for the eight initially excluded files

The [recovery inventory](recovered.json) records the intermediate audit at `296f937d`. The original reader dropped the whole file on a single failure. Splitting reference components recovered 191 complete records. Exposing the declared rank type and checking action joins recovered another 51. The remaining 207 have a source and one or more facts but lack mandatory attributes of complete objects.

| Source under worlds | Complete | Partial |
| --- | ---: | ---: |
| k.animals/shards/psys2.sop | 0 | 55 |
| k.animals/shards/sounds.sop | 0 | 32 |
| k.attributes/shards/things-abilities.sop | 65 | 0 |
| k.charts/shards/charts.sop | 97 | 0 |
| k.geo/shards/numbers.sop | 78 | 22 |
| k.people/shards/derived.sop | 0 | 78 |
| k.shapes/shards/derived.sop | 0 | 12 |
| k.shapes/shards/psys2.sop | 2 | 8 |
| Total | 242 | 207 |

`npm run test:knowledge` [reopens every database](../../tools/knowledge-recovery.mjs) with SQL.js. It compares the 449 canonical SOP records by source and ID with the imported files, verifies their file digests and license presence and checks that every record has an index entry. The build fails for a dangling lookup, an ownership cycle or a record without a term.

The first SQLite index had no direct terms for 328,701 other records. The [type-specific paths](domains.json) add explicit lexical keys or follow a declared reference in that source only. A plus sign follows the same ownership slot to the root, as needed for nested schema metadata. 196,104 records have a direct key and 307,396 are indexed through a reference. The geometry check looks up a real reading of “cat” and verifies three points and the associated parts. Bounded results can still omit indexed matches. A contour excerpt must not be treated as a complete drawing.
