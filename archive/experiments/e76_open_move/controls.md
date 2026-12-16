# Secondary controls after observing the primary E76 result

The main comparison is fixed. Its positive result concerns the previous move only. To avoid attributing the gain to syntax or a neural model without evidence, add two diagnostics. Neither changes the primary models, thresholds, inputs or test membership. Both comparisons are exploratory since the primary results have already been seen.

1. Use a count table learned on training rows, keyed by the pair of normalized reply string and preceding system act set. Back off to exact normalized reply, then previous act then global majority. Break ties by training order. This baseline may benefit from the repeated language of a task corpus.
2. Refit the same state-aware network, omitting role, node and edge features. Retain the same words and local pairs in reader traversal order and the same prior action inputs. This control tests explicit structure beyond reader-derived tokens. It does not measure the full value of tokenization or the reader. Keep all six epochs, seeded weights and minibatch order. Evaluate the exported weights once and keep every failure.

For both controls report paired deltas against the original state-aware model on all test rows and unseen text. Check whether exact text plus prior move still gives conflicting target labels. Report the all-test result even if a subset looks better.
