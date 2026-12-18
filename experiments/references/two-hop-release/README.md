# Two graph passes in the browser

Both small models peaked on the fourth pass. The [final receipt](verified.json) verifies their archives against the selected development traces.
wireVSS advances to the main page. The new toolVSS lost every request in two development sources, so it is available on the comparison page only.
Both interfaces ask permission before adopting a model proposal to reset a populated board, clear it, or remove an existing chart.

## Release review

The experiment selects by total autonomous development successes. Both selections also clear the original release comparison with the previous models on drawing and dialogue. During the subsequent regression investigation we noticed that the domain totals hid entire groups with zero remaining successes. We added a retrospective check of coverage per development source before changing a default. No checkpoint was reselected. The [check](defaults.py) requires all 20,604 development IDs and the installed and selected model trace hashes. It compares both models on every available source. The regular test had already been seen when we added this review.

For toolVSS, the previous model solved 78/120 and 42/222 requests in the two affected sources. The new one solved zero in both. The installed toolVSS remains available next to the new wireVSS. The comparison menu preserves the previous seven choices and both new selections. The identity supplement fell from 468/468 to 408/468 for wireVSS.

The release also includes a UI safeguard against unintended resets. The worker evaluates a proposal on an isolated session. Cancellation preserves the previous world and records the proposed calls in chat history. The autonomous metrics count model errors before any human intervention. The staging script checks the previous UI against its source at `fcc8d5d6` and keeps the release-specific model loader. A fresh final run needs the frozen development logs for the published variants as well as both new selections. The rehearsal below describes the earlier snapshot.

## Development rehearsal

We applied the [unchanged release rule](../release.md) separately against the two policies on the main page. Each protected domain must match or exceed its previous count. Eligible epochs rank by total autonomous strict successes including the supplement, with ties going to the earlier epoch. The total must improve. The development set used for these choices cannot establish future performance.

| Domain | Requests | Installed toolVSS | Two passes, epoch 4 | Installed wireVSS | Two passes, epoch 3 |
|---|---:|---:|---:|---:|---:|
| Drawing | 11,506 | 8,563 | 9,507 | 9,582 | 10,388 |
| Dialogue | 8,197 | 4,514 | 4,806 | 4,682 | 4,797 |
| Supplement | 901 | 634 | 584 | 890 | 621 |
| Total | 20,604 | 13,711 (66.55%) | 14,897 (72.30%) | 15,154 (73.55%) | 15,806 (76.71%) |

The installed policies are linked-toolVSS epoch 7 and typed-wireVSS. For these cutoffs only the last completed epoch in each row clears both protected domains. Total gains are 5.76 and 3.16 percentage points, respectively.

The 901 supplemental turns are excluded from both protected domains. The comparison below joins the development logs by source, session, turn and request. These are strict outcomes over all turns including any accumulated state errors.

| Supplemental source | Requests | Installed toolVSS | Epoch 4 | Installed wireVSS | Epoch 3 |
|---|---:|---:|---:|---:|---:|
| identity | 468 | 408 | 352 | 468 | 215 |
| implicit | 108 | 87 | 93 | 104 | 91 |
| knowledge | 250 | 118 | 120 | 244 | 244 |
| paired | 75 | 21 | 19 | 74 | 71 |

The identity cases account for 253 of the 269 net losses in the wireVSS supplement. The unchanged release rule permits this regression. The count on knowledge stays at 244 out of 250. The data do not identify the cause of the identity errors.

## Local reproduction

Start in sop-wireVM with Node 22, Chromium, a clean sibling nlu-demo checkout at `3a4296d47f157ba3c2798820e64ddd7c14eb8e25`, and the [reference round](../README.md) files. The script runs on Linux. The short path through the parent process's file descriptor keeps Chromium's Unix sockets and profiles under the unique staging directory. Use Chromium's default sandbox when available. On the training machine set `CHROMIUM_FLAGS=--no-sandbox` for these offline loopback checks if required.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export CUDA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
H=experiments/references/two-hop-release
nice -n 15 python3 -B "$H/stage.py" --preview 4 3
```

The preview reads completed epochs only through the two supplied cutoffs. It fails if either endpoint would lose the normal selection within that prefix. It writes temporary development records outside the checkout, keeps the original training and published selection files untouched, and marks the combined receipt with the preview cutoffs.

After the two complete training runs have written `selected.json`, repeat selection across their full curves and verify both promotions together.

```bash
STAGE=$(nice -n 15 python3 -B "$H/stage.py" --final) && cat "$STAGE/combined.json"
```

The final invocation validates the complete checkpoint digests, training order and experimental selections. Both invocations use the existing installer twice in isolated directories. The second receives the first staged website. The browser verifier then serves the combined site for both checks. Each promotion keeps its own original receipt. The top-level `release` in `combined.json` is the combined cache version. The manifest checks preserve every earlier comparison item and its archive hash.

The command prints a stage path only after the browser checks succeed. Inspect `combined.json`, especially `preview` (null for a final run), `promotions`, and `checks`. Only the combined stage's `docs/` is a candidate website. Keep all receipts, development fixtures and browser profiles off the website. This procedure makes no change to the checked-out demo.

## Browser checks

Each pass runs the upstream `release-check.mjs` against the same combined website. The shared comparison UI driver waits for the actual SVG image to decode before checking its width, and surfaces browser exceptions when DevTools serializes their value as an empty object. An earlier repeated UI run returned an empty object without a diagnostic, so the reason for that failure is unconfirmed. The runtime files and all original assertions are preserved. The policy checks use stored reader circuits and compare against recorded calls, arguments, responses and rollbacks on development. The UI also checks the model choices, saved user feedback and opt-in API with local mocks.

The [rehearsal receipt](preview.json) at 379fab46 used the identical browser checks in a staging copy. It records cache version `6fce196fd30f03ca`. Chromium matched the development traces in 15 sessions for each model, covering 57 requests and 125 calls for toolVSS and 60 requests and 131 calls for wireVSS. Each set included three exact rollbacks. All 53 assets verified and all nine comparison choices passed, including exported feedback. No provider was contacted.
