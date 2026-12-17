# Leaving sop-knowledge-worlds and soplang-words-lib

On 16 December 2026 the content of two older repositories was brought into sop-wireVM, byte for byte, so that
they can be declared obsolete.

| Old repository | Commit | Where it is now | Proof |
|---|---|---|---|
| sop-knowledge-worlds, `docs/worlds` | bd6f83a | schemas in `schemas/worlds/`, knowledge in `worlds/` | `schemas/worlds/MANIFEST.tsv` (4,784 files) |
| sop-knowledge-worlds, everything else | bd6f83a | `tools/knowledge-worlds/` | `tools/knowledge-worlds/MANIFEST.tsv` (388 files) |
| soplang-words-lib (the sopworld engine, 0.250.0) | 5384940 | `sopworld/` | `sopworld/MANIFEST.tsv` (587 files) |

## Current layout

The two old repositories are historical sources. Commit `7c85f029` preserves the pristine import for all three manifests. Later changes, including the ordered parser and the offline fixture adapter, live here. No content from uncommitted work in other checkouts is required.

The engine resolves test knowledge locally. The pilot integration lives under `archive/sopworld` and uses only local regression fixtures. The imported validation scripts retain the pinned validator they shipped with. They run against disposable copies of the data, without writes through to the originals.

Use `SOP_KNOWLEDGE_DIR=/absolute/path/to/sop-wireVM` for the optional analysis and symbolic readers in soplang-nlu from commit `810969e`. The original patch, reference lists and notices here are kept for provenance. The active demo uses [these build instructions](../../demo/). The historic GitHub Pages checkout is independent.
