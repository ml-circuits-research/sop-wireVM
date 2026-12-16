# This repository is obsolete

The whole of soplang-words-lib (the sopworld engine) at commit `5384940e54533b8920367fd6bd244c751d76087c`
(2026-11-21, version 0.250.0, MIT) moved, byte-identical, into
[ml-circuits-research/sop-wireVM](https://github.com/ml-circuits-research/sop-wireVM) as the directory `sopworld/`
(commit `1902f834` on branch `claude/import-knowledge-worlds`, before its merge into main). The layout is unchanged.

Proof: `sopworld/MANIFEST.tsv` lists all 587 files (21,291,776 bytes) with source path, size and sha256; only `.git`
was not copied. Provenance: `sopworld/IMPORTED.md`.

The build and the tests run there as here: `cd sopworld && npm test` gave 1106 tests, 1094 pass, 0 fail, 11 skipped,
1 todo, the same as this checkout, and the build reproduced the committed `docs/` files byte for byte.
sop-wireVM's tools and tests use `sopworld/` by default (commit `2de8a26f`).

Note: the tests still read the published worlds of sop-knowledge-worlds through `repos.pin` and `tools/worlds.mjs`
(a clone at commit `a0e8538` into `.cache/`, or `SOP_KNOWLEDGE_WORLDS_DIR`). That repository is obsolete too and stays
readable; pointing these tests at sop-wireVM's worlds is a later change. Develop the engine in sop-wireVM `sopworld/`
from now on; do not commit here any more.
