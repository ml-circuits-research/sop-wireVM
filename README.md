# SOP WireVM

Chat, drawing and training use the same [portable JavaScript tools](experiments/editor/world/).<br>
The state is a typed SOP graph. Save world and Open world preserve the session across reloads.<br>
The [new circuits](experiments/editor/circuits/) are under review. The [published demo](https://ml-circuits-research.github.io/nlu-demo/) still uses the previous models.

[Previous model comparison](experiments/editor/references/comparison/paired.json) · [Release checks](PLAN.md) · [World library](schemas/worlds/) · [Known problems](open-issues.md)

## Build a matching release

The current source and the archived weights have different observation contracts. The build refuses to combine them. Use the published version while new weights await review. The following steps apply to a release with matching weights.

Use Node.js 22.15 or later. The [portable reader build](https://github.com/ml-circuits-research/soplang-nlu/tree/main/portableLib) uses Python with PyTorch and NumPy. Set `SOP_PORTABLE_PYTHON` if needed. The browser needs only the contents of `demo/dist/`.

```sh
npm ci --prefix ../soplang-nlu/portableLib
npm run build --prefix ../soplang-nlu/portableLib
node demo/build.mjs
python3 -m http.server 8789 --bind 127.0.0.1 --directory demo/dist
```

Open [localhost](http://127.0.0.1:8789/) and choose the strategy in Settings. Each uses only the current request and public state. Historical results below predate the state change.

## Earlier measurements

| Strategy | Input and prediction | Code | Distribution | Requests solved | Dialogues solved |
|---|---|---|---|---:|---:|
| toolVSS | Syntax wires and scene, scores the next call and arguments | [Policy](experiments/editor/policies.py) | [2.14 MB ZIP](models/editor/toolVSS.zip) | [7,031 (86.4%)](experiments/editor/toolVSS-test-report.json) | 74/128 |
| wireVSS | Transformer over wires, emits tool calls with feedback | [Policy](experiments/editor/policies.py) | [4.02 MB ZIP](models/editor/wireVSS.zip) | [7,244 (89.0%)](experiments/editor/wireVSS-test-report.json) | 83/128 |
| toolLLM | FunctionGemma 270M, text and public board to a multi-call program | [Fine-tuning](experiments/editor/gemma_fit.py) | [183.67 MB in four ZIPs](models/editor/toolLLM) | [7,663 (94.2%)](experiments/editor/toolLLM-test-report.json) | 89/128 |

See the [comparison, confidence intervals and gesture tests](experiments/editor/results.md) and [30 blind examples](experiments/editor/blind.md). For precise mouse edits use Direct. In Translated the three models missed the exact distance on all eight relative moves.

Most drawing requests are simulated. A correct action on this test does not measure conversational fluency. [Plan](PLAN.md) · [Open issues](open-issues.md) · [Protocol](experiments/editor/protocol.md) · [Shared data and reproduction](experiments/editor/README.md) · [Requirements](docs/specs/README.md) · [Research history and retirement revisions](archive/README.md)

## Checks

```sh
npm ci
source experiments/diagram_dialogue/env.sh
python3 -m unittest discover -s tests -p 'test_*.py'
npm test
node tools/check-world-schemas.mjs
node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs
```

See [migration and source manifests](docs/migration/) and [how to teach a tool](.claude/skills/teach-twire/SKILL.md).
