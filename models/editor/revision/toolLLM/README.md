# Local toolLLM candidate for editor-v2

We adapted FunctionGemma 270M for two passes over the 345,324 training requests and tested the compact Q5_0 export in Chromium.<br>
Of 128 first turns from development sessions, the uncompressed model solved 120 and Chromium solved 115. The two emitted identical programs on 113.<br>
Keep this candidate separate from the [published editor-v1 model](../../toolLLM). The manifest identifies the local build.

The [training run](../../../../experiments/editor/revision/comparison/gemma-fit.json) updated 100,326,016 Transformer parameters and froze the shared vocabulary weights. This model receives the user's text and a text view of the board and history. Its output is a sequence of SOP tool calls.

The [four ZIP parts](model.json) together weigh 183,675,062 bytes. They reconstruct a single 191,041,920-byte GGUF. Each part includes the [notice](Notice.txt), [terms](Terms.txt) and [use restrictions](Prohibited-Use.txt). As with the earlier model, this code directory contains metadata and license documents. The weights for this experimental build are local. Use the [comparison guide](../../../../experiments/editor/revision/comparison/) and run the following from the repository root with the fitted checkpoint in the external training workspace.

```sh
source experiments/diagram_dialogue/env.sh
export WIREVM_EDITOR_VERSION=2 HF_HUB_OFFLINE=1
python experiments/editor/gemma_export.py Q5_0
```

The [deployment check](../../../../experiments/editor/revision/comparison/compression-report.json) measures the combined change of precision and runtime. It cannot separate their individual effects. The dialogue test and the development sample each have 128 cases and use different inputs.
