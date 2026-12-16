# E71 · Frozen comparison of brainVSS retrieval in toolVSS

15 December 2026. The owner asks whether brainVSS can rank neighbors with fewer false matches. Freeze before encoding, calibration or scoring. E70 at d93c609e supplies the panels, denominators, retrieval boundaries and historical MiniLM numbers only. No external encoder, distillation, neural fitting, generation, policy change, E54 restart or candidate change. The owner decides after inspection. No pass threshold.

## Arms

- A uses the existing task-specific match in E70. Exact property equality scores 1, mismatch 0. E45 has no production lexical score. Use case-folded word frequency cosine there, with the soplang-nlu word cutter.
- B uses soplang-nlu brainVSS at 162d1cf3, packaged model b384a893, CPU greedy (beam 1), first reading, normalForm, E7 treeOf and compile_tree on Space(1024). A single message is one text. All tools still see the frozen original reader inputs. The additional reading serves retrieval only.
- C gives equal cosine weight to B and the shape star. Reconstruct the latter over the same tree with the reader's positional E1 kind vectors (kap) and smooth positions Zs. This is a measurement adapter, not a released sentence search API.
- D sums the same lowercased word stars with multiplicity, no binding or position. Only the cutter is needed.
- E gives equal weight to B and another B tree with distributional word stars. Use only the text in the archived SODA modules 0–119 in order, one sentence per line, lowercased wordsOf. Use brainVSS dist/vectors.py defaults for positional counts (±2), smoothed positive PMI, seeded truncated SVD and 128-component unit vectors in float16. Project to phasors with a fixed complex Gaussian matrix (NumPy default_rng 71005, real then imaginary, phase). Unknown or empty rows use f(w). This is a static word neighborhood. The sentence tree supplies context.

Use real/imaginary components, unit norm, float32 exhaustive cosine. An unavailable representation gives no candidate. Zero vector or unreadable query is never a match. Keep misses in denominators. Ties follow E70.

## Acceptance and endpoints

One common numerical cutoff for A–E on single-fact acceptance. Before any held-out scoring, use only dialogue-memory-e38-v2 training rows. Pair each distinct extractable question with each distinct positive statement of the same owner. Truth is extracted field equality. On 0.001 through 1.000 in 0.001 steps choose the largest cutoff maximizing pooled balanced accuracy across all five arms. Accept iff score ≥ cutoff. Freeze the value and its provenance. This cutoff is for retrieval. It does not determine success of the experiment.

1. E70 full memory, 768 sessions. Closest positive statement of requested owner, latest on ties, k=1, with the common cutoff even for one candidate. Require both owner answers with exact evidence. Report four crossed subsets and both margins. Inspect correct nearest field before rejection on eligible questions to distinguish ranking errors from abstention.
2. Replay the exact 384 eligible E70 source removals, count unsupported session citations. Also keep the 384 matched single-source positive controls to expose blanket refusal. E70 MiniLM used forced nearest with no rejection, so historical memory figures are descriptive only.
3. E60 final actions, all 225 targets and 5,251 distractors. Keep k=3, positive neighbors, squared vote, confidence 0.27 and execution unchanged across arms. No added cutoff.
4. E54 stage 3, same normalized supported construction heads and top five table entries as E70. k=1 without rejection on valid inputs, tie by lexical index. Score all 193,346 and separately the 1,308 unseen heads. Never index the test tails.
5. E45 reference versus each of the 4,000 changed statements, grouped by role reversal, actor, relation and negation. Count false equivalences at the same single-fact cutoff. Also measure acceptance of the 1,000 true passives and whether a passive strictly outranks all four errors. The cutoff transfers from memory without fitting on E45.

Paired 95% percentile intervals vs A, 20,000 whole-cluster resamples with E70 seeds 70001–70004 on sessions (also for controls), CLINC requests and event conversations. Add sensitivity by property pair and normalized event head. E45 clusters by original world group, seed 71005. No multiplicity correction. Take four A/B outcome disagreements per test by increasing SHA256 of the test and case ID, filling shortages in overall hash order. No selection by direction.

Measure warmed single-input CPU on the first 1,000 readable E60 training requests after 32 warmups, including tree conversion where needed. Separate incremental cost when the reader's circuit and kinds exist from standalone cost. Report representation bytes, independent assets and index bytes separately. No browser latency inference.
