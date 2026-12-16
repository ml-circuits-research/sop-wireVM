# Imported: sop-knowledge-worlds (everything except docs/worlds)

This directory is a byte-identical copy of the repository
[ml-circuits-research/sop-knowledge-worlds](https://github.com/ml-circuits-research/sop-knowledge-worlds)
at commit `bd6f83a5cadcdf7596d4cf0377cd073598afd0ba` without `.git` and without `docs/worlds/`, imported on
2026-12-16: `tools/`, `sources/`, `tests/`, `migration/`, the other `docs/`, `.github/`, `.gitattributes`,
`.gitignore` and the root files (licence: see `LICENSE`; the licences of the data are in the worlds' headers and
in `schemas/worlds/LICENSES.md`). `MANIFEST.tsv` lists every copied file: source path, destination path, bytes,
sha256 (388 files, 6,386,813 bytes). No copied file was changed.

`docs/worlds/` was imported before, split as the owner asked: each world's `schema.sop` into
`schemas/worlds/<world>/schema.sop`, everything else into `worlds/<world>/...` and the global files into
`worlds/` or `schemas/worlds/` (`schemas/worlds/MANIFEST.tsv`, 4,784 files).

## How the original tools run here

The tools find the worlds at `docs/worlds/` next to `tools/` (`tools/lib/worlds.mjs`: `WORLDS_DIR`), and many of
the about 95 scripts also name `docs/worlds` themselves, so no single path could be changed. Instead,
`tools/knowledge-worlds-view.mjs` (at the root of sop-wireVM) brings `tools/knowledge-worlds/docs/worlds/` up to
date from the two trees with hard links (file by file, atomically; cheap enough to run before every use), and can
then run any command here:

    node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs
    node tools/knowledge-worlds-view.mjs -- node tools/build-catalog.mjs --check

The only file added inside this tree besides `MANIFEST.tsv` and this note is `docs/.gitignore`, which keeps the
view out of git. A hard link shares the file, so a tool that rewrites a file in place updates `worlds/` or
`schemas/worlds/`; a file a tool creates anew exists only in the view and must be copied back by hand.

On import, both commands gave the same result here and in the original checkout (and `npm test` of this tree:
3290 tests, 3259 pass, 1 fail ("a word for every key", failing in the original too), 30 skipped, in both): `validate.mjs` "ok: 1552 files,
0 errors" (the same per-file wires, bytes and warnings), `build-catalog.mjs --check` "46 worlds, 1506 shards,
46657 words, version f0b777f3c9fe", nothing stale.

## Engine

These tools use the pinned single-file build `tools/sopworld/sopworld.mjs`, sopworld 0.225.1 (see
`tools/sopworld/VERSION`, sha256 c369901d...), kept byte-identical. The engine at the root of sop-wireVM
(`sopworld/`, 0.250.0) is newer; switching these tools to it is a separate decision, not made here.
All 65 world schemas load in both (`node tools/check-world-schemas.mjs [engine]`).
