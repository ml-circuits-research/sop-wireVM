# Optional SQLite knowledge package

We read all 1,526 imported fact and vocabulary files and checked their original hashes.<br>
The portable profile accepts 503,242 records with 499,447 distinct IDs. The 17 databases occupy 30,252,974 bytes in transit.<br>
Load selected domains on demand. Keep citations and the distinction between library evidence and session claims.

## Deployment

From the repository root, run `npm ci`, `npm run build:knowledge` and `npm run test:knowledge`. The output is under `runs/knowledge/`. The build includes SQL.js for browsers, its license, source notices, the compiled schema profile, per-file integrity hashes and a database per partition. Keep it as a separate static asset directory. The package can be rebuilt from tracked sources. The demo currently does not load this directory.

Use [the build record](build.json) from a trusted application release. The catalog controls which files can be opened. Verify its SHA-256 before handing it to [knowledgeTool](../../browser/knowledge-context.mjs), as in [the check](../../tools/knowledge-check.mjs). Supply SQL.js and a fetch function returning the named gzip file as a Uint8Array. Gzip decompression uses DecompressionStream. A two-database cache is the default. Uncompressed databases occupy 172,056,576 bytes in total. Each database is below 22 MB. Fetch times and browser memory still need measurement on real devices.

## Contract

```sop
@t1 tool.knowledge-find query=$literal.cat source=$knowledge.general source=$knowledge.language
```

Pass a checked wire with repeated source slots and the actual current request inputs to `run(call,inputs)`. The query references a current vm.value. The host provides source handles through `sources`. This optional provider has its own [module](modules.sop) and [call schema](../../schemas/tools/knowledge/lookup.sop). It is outside the frozen 60-operation policy. Its source argument is repeated, which the existing editor program parser cannot express. Before enabling learned selection, teach the parser and all three action encodings about repeated arguments or use a source-set reference.

Lookup uses bound SQLite parameters and normalized whole literals on identity keys and the [declared additional keys](domains.json). No free SQL and no full-text inference. The response contains the bounded SOPWorldInstance, source paths, digests and licenses per returned wire, per-source counts and an overflow flag. The host can supply the returned context to subsequent tools. It must keep this evidence separate from facts about the speaker. A result may represent multiple senses or conflicting claims. A missing result is unknown.

The current policy admits 32 wires and 32 KiB per query, alternates sources and keeps reference targets together. These are resource limits. A hit is not a truth judgment. No ranking quality is claimed. Repeated identical IDs within different files retain the source records. Conflicting definitions fail the build.

## Audit and gaps

Run `node tools/check-world-schemas.mjs` to check the library against the embedded engine. Run `SKW_NO_CACHE=1 node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs` for the imported validator. It additionally checks native rules, file licenses, and combined shards. Run `node tools/knowledge-audit.mjs` for the [stricter standalone snapshot audit](../../schemas/worlds/fact-audit.json). Recompute reviewed manifests via `node tools/knowledge-audit.mjs --write` and `node tools/knowledge-build.mjs runs/knowledge --write` only after inspecting source or contract changes.

The adapter preserves multiple parents, repeated roles, bounds and quoted enums. It accepts complete, exported records. Of the 449 fact records in eight initially blocked shards, checking each connected component recovered 191 records. The 258 remaining records stay in the source repo. The [list](build.json) includes partial animal and shape assertions, unexported chart ranks and a literal type mismatch. No source file is lost. The 7,188 core.word wires and 9,964 other wires outside k.* are counted separately. Old reader and planning rules are never invoked.

The check used an actual stored rVSS reading and queried two local databases in Node. It observed 15 hits per source. In one run opening and querying took 411 ms after loading WASM. Among 100 cached repeats the median was 0.59 ms and the 95th percentile 1.84 ms. These measurements exclude network transfer and model inference.
