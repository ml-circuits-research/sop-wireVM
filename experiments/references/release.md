# Staging policies that follow SOP references

We compared the autonomous development results of every completed one-pass toolVSS checkpoint with the policy installed on the main page.
Epoch 8 won the training comparison, but its dialogue score fell by 2.27 percentage points. Epoch 7 gained 8.28 points on drawing and 0.32 on dialogue.
The staged release uses epoch 7. The original experiment keeps epoch 8 and the existing wireVSS stays in place.

## Comparison with the installed policy

The previous main choice uses the 66-operation menu without value types. The candidate uses the 66-operation menu with value types and follows references once. These numbers measure the release change. They do not isolate the effect of following references.

| Autonomous development | Requests | Previous toolVSS | Experiment, epoch 8 | Release, epoch 7 | Release change in points |
|---|---:|---:|---:|---:|---:|
| Drawing | 11,506 | 7,610 (66.14%) | 8,796 (76.45%) | 8,563 (74.42%) | +8.28 |
| Dialogue | 8,197 | 4,488 (54.75%) | 4,302 (52.48%) | 4,514 (55.07%) | +0.32 |
| Capabilities supplement | 901 | 555 (61.60%) | 664 (73.70%) | 634 (70.37%) | +8.77 |
| All | 20,604 | 12,653 (61.41%) | 13,762 (66.79%) | 13,711 (66.55%) | +5.13 |

The [previous policy replay](release-plain-dev.json) uses its own state and the unchanged strict scorer. Its total agrees with the [prior report](results/plain-toolVSS-development.json). The candidate counts come from the original [selection record](results/round/linked-toolVSS-731-selection.json). Changes are computed from unrounded counts.

The [deployment decision](release-decision.json) was made after reviewing development. It guards against a regression on the measured domains. The estimate uses the same data as the decision. We kept checkpoints with at least as many successes as the installed policy on both drawing and dialogue. We ranked those by successes on all development requests including the supplement, breaking ties by earliest epoch and requiring an overall gain. Only epoch 7 qualified. The small dialogue difference is 26 additional successes on these requests. We have no evidence here that it will repeat elsewhere. No test result entered this comparison.

The same rule retains [the existing wireVSS](../turn-audit/results/wireVSS-dev.json). The [linked wireVSS run](results/round/linked-wireVSS-731-selection.json) peaked at epoch 2 on total successes but reached 9,578 out of 11,506 on drawing against 9,582 for the installed policy. Every other epoch also missed at least one protected domain.

## Inputs

Use the [reference round](README.md) setup, the completed run and its recorded development traces. The base website for this release is the sibling nlu-demo checkout at `1cfd82e445839a4a5e7a87268d34f7dbf4281b39`. No GPU or provider credentials are needed. The development replay also uses the [comparison preparation](../compare/README.md) and original verification distribution. Use Node 22 and a Chromium installation.

Start in sop-wireVM. On the training host these commands set the paths and limit CPU interference.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
H=experiments/references
nice -n 15 node --test "$H/release-select.test.mjs"
STAGE=$(nice -n 15 node "$H/release.mjs" linked-toolVSS 731)
cmp "$STAGE/receipt.json" "$H/release-decision.json"
nice -n 15 python3 "$H/release-dev.py" plain-toolVSS > "$STAGE/previous.json"
cmp "$STAGE/previous.json" "$H/release-plain-dev.json"
nice -n 15 node "$H/release-check.mjs" "$STAGE" > "$STAGE/verified.json"
cmp "$STAGE/verified.json" "$H/release-results.json"
cat "$STAGE/previous.json" "$STAGE/verified.json"
```

The training host's Chromium may require `CHROMIUM_FLAGS=--no-sandbox` for the isolated loopback smoke test. Prefer Chromium's sandbox wherever supported. These tests use disposable profiles, a loopback server under `/nlu-demo/`, blocked external name resolution and mocked provider endpoints. They send no paid requests.

## What the installer verifies

* The caller supplies a `linked` or `twice` architecture and seed. The release filter reads its completed selection report under `results/round` and evaluates each epoch. The seed, selected epoch, typed menu, model family, archive SHA-256 and training corpus digest must match. The installer never changes a training report.
* The public manifest's `dataset` field identifies the compiled menu. The training corpus has its own digest in the selection report. The staging receipt records both. It contains no user conversations, provider keys or raw API output.
* The three JS files implementing the selected policy are byte-identical to those used for evaluation. Their directory name is derived from their digests. The original six policies use their original interpreter. The provider UI remains opt-in. The page preserves the previous two comparison defaults and adds the approved release as a distinct choice. The main page replaces just the selected strategy.
* Stage only under `$R/demo-stage/`. The installer copies the current public website and validates the new archive before appending it. The full site verifier checks all model, reader, WASM, SQL and knowledge assets. Never publish the staging directory, its receipts or its fixtures. Only its `docs/` contains website files.
* If refreshing the API interface from sources, run its installer on the base website **before** applying this promotion. The API-only installer restores a native-only loader. Run the release check after every regeneration. Reproducing this exact release requires the stated base UI.

## Checks before publication

The browser parity fixture joins all 20,604 development requests by ID and text and rechecks every domain, the success counts and trace digest. The full counts use recorded execution traces. Only the browser subset re-executes the candidate. It keeps the first three complete sessions for each of drawing, dialogue, knowledge retrieval, the remaining capabilities supplement and refusals. The worker receives the initial world, stored reader syntax and current request. The server retains expected decisions. Every call and argument, final response and rejection must exactly match the selected run. Rejected transactions must preserve the original state. This is a deployment test and does not measure generalization.

The UI checks load every listed model, exercise both main policies and verify the selected digest, feedback and exported calls. They exercise direct and translated edits, undo/redo, save/open and the separate external API path. The provider tests cover the opt-in, refusal and key-handling behavior with both providers mocked.

To publish a reviewed staging result, run the official nlu-demo installer from the sop-wireVM directory. Check that the nlu-demo checkout still has the reviewed base revision and is clean. Review the exact diff before committing to the existing main branch. Publish through the normal Pages workflow.

```bash
git -C ../nlu-demo status --short --branch
git -C ../nlu-demo rev-parse HEAD
node ../nlu-demo/scripts/build.mjs "$STAGE/docs"
node ../nlu-demo/scripts/build.mjs
git -C ../nlu-demo diff --stat
git -C ../nlu-demo status --short
```

## Browser verification

The [release report](release-results.json) records the Chromium checks. The local stage verified 51 assets. In 15 sessions the Chromium worker matched 126 calls across 57 requests and preserved the starting state on all three rejected transactions. This checks serialization, execution and browser parity, including access to SQLite facts. Both main strategies exercise the model identity and calls in the feedback export. OpenAI and Anthropic are mocked. No paid requests are made.

The staging command also refused an unsupported `separate-toolVSS` selection, a missing selection report and the linked wireVSS with a drawing regression. A completed `twice` run is still required for that variant's release checks. This candidate contains only the one-pass toolVSS and the existing native policies.
