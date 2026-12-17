# SOP WireVM

Three policies turn chat and diagram requests into typed SOP tool calls.<br>
The common execution test covers 8,137 requests. A second test requires all steps of each of 128 dialogues.<br>
Use the [browser demo](https://ml-circuits-research.github.io/nlu-demo/) to inspect calls, change a drawing and compare mouse edits with translated requests.

[Current work on pronouns and clarification](experiments/editor/references/) · [State-only input](experiments/editor/state/) · [Open issues](open-issues.md)

The browser now passes only the current request and committed state. The table gives historical results with the previous input convention. The new reference models have separate reports.

| Strategy | Input and prediction | Code | Distribution | Requests solved | Dialogues solved |
|---|---|---|---|---:|---:|
| toolVSS | Syntax wires and scene, scores the next call and arguments | [Policy](experiments/editor/policies.py) | [2.14 MB ZIP](models/editor/toolVSS.zip) | [7,031 (86.4%)](experiments/editor/toolVSS-test-report.json) | 74/128 |
| wireVSS | Transformer over wires, emits tool calls with feedback | [Policy](experiments/editor/policies.py) | [4.02 MB ZIP](models/editor/wireVSS.zip) | [7,244 (89.0%)](experiments/editor/wireVSS-test-report.json) | 83/128 |
| toolLLM | FunctionGemma 270M, text and public board to a multi-call program | [Fine-tuning](experiments/editor/gemma_fit.py) | [183.67 MB in four ZIPs](models/editor/toolLLM) | [7,663 (94.2%)](experiments/editor/toolLLM-test-report.json) | 89/128 |

See the [comparison, confidence intervals and gesture tests](experiments/editor/results.md) and [30 blind examples](experiments/editor/blind.md). For precise mouse edits use Direct. In Translated the three models missed the exact distance on all eight relative moves.

Most drawing requests are simulated. A correct action on this test does not measure conversational fluency. [Plan](PLAN.md) · [Open issues](open-issues.md) · [Protocol](experiments/editor/protocol.md) · [Shared data and reproduction](experiments/editor/README.md) · [Requirements](docs/specs/README.md) · [Research history and retirement revisions](archive/README.md)

## Run

With sibling checkouts of [nlu-demo](https://github.com/ml-circuits-research/nlu-demo) and soplang-nlu, use the packaged demo or run the active tests; the sopworld engine (formerly soplang-words-lib) is in `sopworld/`. Python requires the numerical, PyTorch and Pillow dependencies of the editor. Node requires version 22.13 or newer.

```sh
python3 -m http.server 8789 --bind 127.0.0.1 --directory ../nlu-demo/docs
```

```sh
npm ci
source experiments/diagram_dialogue/env.sh
python3 -m unittest discover -s tests -p 'test_*.py'
npm test
```

Open [localhost](http://127.0.0.1:8789/) and choose the strategy in Settings. See [browser integration](browser/README.md) for rebuilding.
