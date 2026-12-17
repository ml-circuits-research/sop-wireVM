# Offline editor

The release loads the chosen policy, reader and local tools from one static directory.<br>
The smoke test starts an isolated server, exercises the three strategies and both readers, and checks SOP reload.<br>
Build here with a sibling checkout of [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu). No dataset checkout is needed.

## Build

The source on main is under [circuit review](../experiments/editor/circuits/). The build checks the release digest, executors, input definitions and limits before staging. The currently tracked weights predate this contract. Use the [existing deployment](https://ml-circuits-research.github.io/nlu-demo/) until a matching release is ready.

From the WireVM root, use Node.js 22.15+ and the Python environment described in [Portable NLU](https://github.com/ml-circuits-research/soplang-nlu/tree/main/portableLib).

```sh
npm ci --prefix ../soplang-nlu/portableLib
npm run build --prefix ../soplang-nlu/portableLib
node tools/state-profile.mjs --check
node demo/build.mjs
python3 -m http.server 8789 --bind 127.0.0.1 --directory demo/dist
```

For a different location set `SOPLANG_NLU_ROOT` to the reader checkout. Publish the contents of `demo/dist` over HTTPS. A static server can also run on localhost. The build checks the release hashes and the shared dataset identity of the policies. Only the selected model downloads during use. The catalog includes the compact role dictionary and its license. Model inference and editor actions run locally. Dictation is optional and may use a network service provided by the browser.

For the development check, run `node demo/smoke.mjs` with Playwright Core installed or `PLAYWRIGHT_PATH` set to its absolute `index.mjs`. Set `CHROMIUM` if the executable is outside `/usr/bin/chromium`. This checks normal requests, direct controls, stable reload and refusal of an invalid file. Consult [results and limitations](../PLAN.md) before inferring model quality.

## Reuse

The editor UI and spell assets came from the MIT-licensed nlu-demo project. The runtime and deployment script now live here. Retain the [license](LICENSE), the licenses under `vendor/gemma`, and the [model notice and terms](../models/editor/references/toolLLM/Notice.txt). The four ZIP parts form the modified FunctionGemma release. No source checkout of the previous host is required.
