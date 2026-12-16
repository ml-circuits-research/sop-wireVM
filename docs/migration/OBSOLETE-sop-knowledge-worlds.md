# This repository is obsolete

Everything in sop-knowledge-worlds at commit `bd6f83a5cadcdf7596d4cf0377cd073598afd0ba` (2026-12-10) moved,
byte-identical, into [ml-circuits-research/sop-wireVM](https://github.com/ml-circuits-research/sop-wireVM)
(branch `claude/import-knowledge-worlds`, before its merge into main):

| here | in sop-wireVM | commit there |
|---|---|---|
| `docs/worlds/<world>/schema.sop` (65 schemas) | `schemas/worlds/<world>/schema.sop` | `3bab559c` |
| every other file of `docs/worlds/<world>/` | `worlds/<world>/...` (same relative paths) | `3bab559c` |
| `docs/worlds/{index.json,vocab.json,vocab-kinds.json,README.md}` | `worlds/` | `3bab559c` |
| `docs/worlds/{COVERAGE,JOINS,LICENSES,FROM-PSYS2}.md` | `schemas/worlds/` | `3bab559c` |
| everything else (`tools/` with the pinned engine `tools/sopworld/sopworld.mjs` 0.225.1, `sources/`, `tests/`, `migration/`, other `docs/`, root files) | `tools/knowledge-worlds/` (same layout) | `d257bd7e` |

Proof: `schemas/worlds/MANIFEST.tsv` (4,784 files, 135,912,997 bytes) and `tools/knowledge-worlds/MANIFEST.tsv`
(388 files, 6,386,813 bytes) list every file with its source path, size and sha256. Only `.git` was not copied.

The validator and the catalog build run there unchanged, on a view rebuilt from the two trees:

    node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs
    node tools/knowledge-worlds-view.mjs -- node tools/build-catalog.mjs --check

They gave the same results as this repository at `bd6f83a` (1552 files, 0 errors; catalog version f0b777f3c9fe;
`npm test` 3290 tests, 3259 pass, 1 fail, 30 skipped in both). Make new changes to worlds, shards and tools in
sop-wireVM; do not commit here any more. soplang-nlu reads a sop-wireVM checkout as its knowledge directory once its
patch `lib/knowledge-dir.mjs` is applied.
