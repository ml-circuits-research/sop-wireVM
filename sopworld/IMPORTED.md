# Imported: soplang-words-lib (sopworld)

At WireVM revision `7c85f029` this directory held a byte-identical copy of the whole repository
[ml-circuits-research/soplang-words-lib](https://github.com/ml-circuits-research/soplang-words-lib)
at commit `5384940e54533b8920367fd6bd244c751d76087c` (2026-11-21), package `sopworld` version 0.250.0,
licence MIT (see `LICENSE`). Imported on 2026-12-16. Only the `.git` directory was left out.

- `MANIFEST.tsv` lists every file: source path, destination path, bytes, sha256 (587 files, 21,291,776 bytes).
- The internal layout is unchanged, so the engine's own commands run from here: `cd sopworld && npm test`
  (builds `docs/sopworld.mjs` from `src/` with `tools/build.mjs`, then runs `test/**/*.test.mjs`).
  On import: 1106 tests, 1094 pass, 0 fail, 11 skipped, 1 todo, the same as in the original checkout;
  the build reproduced the committed `docs/` files byte for byte.
- sop-wireVM uses this copy by default (`tools/*.mjs`, `tests/test_engine.py`); `SOPWORLD_ROOT` or an explicit
  path argument still selects another checkout.
- From now on the engine is developed here; the old repository is obsolete.

## Editor cleanup on 2026-12-17

The manifest above describes the historical import at `7c85f029`. It stays byte-identical.
[The archive](../archive/sopworld/) now holds `skills/`, `compat/psys2/`, the previous agent instructions, work queue, log, questions and pins.
It also holds the six benchmarks for external pilot data, the corpus utility and five regression files that import the retired adapter.
The ordinary engine test command explicitly includes these regressions against the current engine.
No runtime selector or environment setting reads an external pilot checkout. Knowledge shards keep their original filenames.
