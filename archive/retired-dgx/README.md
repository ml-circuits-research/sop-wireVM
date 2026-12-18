# Recovered DGX worktrees

Checked the saved worktree bases and all five original archive hashes on 18 December 2026.<br>
Recovered the unpublished labyrinth sources and semantic-point diagnostics into this directory.<br>
The active simulator and SQLite distribution do not import these files.

* The complete soplang-words-lib bundle passes `git bundle verify`. Its only branch, the saved remote and the [upstream tip](https://github.com/ml-circuits-research/soplang-words-lib/commit/5384940e54533b8920367fd6bd244c751d76087c) all point at `5384940e`. The retired checkout has no separately saved patch. There is no evidence of unpublished commits. A Git bundle cannot prove anything about files that were never saved.
* All seven files in the local doors commit `44319853` are already in this repository under `archive/`. Six match byte for byte. The [archived README](../experiments/doors/README.md) preserves the original and adds a review. The old symlink pointed to checkout-local schemas.
* The labyrinth checkout started at `fcdbc2e9`. Its 34 saved source files include the modified CLI. The semantic checkout started at [06075770](https://github.com/ml-circuits-research/sop-wireVM/commit/06075770). Its audit, report and JSON results are included. Each original SHA-256 list also records the retained external binary arrays, temporary weights and logs. Text files here have normalized trailing whitespace.
* The knowledge overlay was imported in `566a172c`. Data and original recovery bundles remain in the workspace under `external-data/wirevm/retired-worktrees`. This audit did not rebuild or modify the knowledge base.
