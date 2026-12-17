# Leaving sop-knowledge-worlds and soplang-words-lib

On 16 December 2026 the content of two older repositories was brought into sop-wireVM, byte for byte, so that
they can be declared obsolete.

| Old repository | Commit | Where it is now | Proof |
|---|---|---|---|
| sop-knowledge-worlds, `docs/worlds` | bd6f83a | schemas in `schemas/worlds/`, knowledge in `worlds/` | `schemas/worlds/MANIFEST.tsv` (4,784 files) |
| sop-knowledge-worlds, everything else | bd6f83a | `tools/knowledge-worlds/` | `tools/knowledge-worlds/MANIFEST.tsv` (388 files) |
| soplang-words-lib (the sopworld engine, 0.250.0) | 5384940 | `sopworld/` | `sopworld/MANIFEST.tsv` (587 files) |

What is left to do outside this repository:

- **soplang-nlu** still loads worlds and the engine from a sop-knowledge-worlds checkout. The patch in
  `soplang-nlu/` makes it accept a sop-wireVM checkout instead; apply it there with `git am`. The remaining
  references (comments, archived tests, experiments, documents) are listed in `soplang-nlu/REMAINING-REFERENCES.md`.
- The two `OBSOLETE-*.md` files are notices to commit into the old repositories.
- The engine's own tests in `sopworld/` still fetch sop-knowledge-worlds at a pinned commit (`sopworld/repos.pin`,
  `sopworld/tools/worlds.mjs`). They were copied unchanged. Pointing them at the in-repository worlds is a
  separate decision, because the pinned commit is older than the imported one.
