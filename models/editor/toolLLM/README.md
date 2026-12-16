# toolLLM for Circuit Chat

We compared the adapted FunctionGemma weights with the browser Q5_0 export on 128 development requests.<br>
All 128 programs matched and 123 solved the request in each runtime.<br>
The [browser release](https://github.com/ml-circuits-research/nlu-demo/tree/2978b7d/docs/build/gemma) holds the four ZIPs. This directory holds the [checksums](model.json) and distribution terms.

The four files contain consecutive segments of one 191,041,920-byte GGUF. They total 183,673,560 bytes on disk. Read the [notice](Notice.txt), [terms](Terms.txt) and [use restrictions](Prohibited-Use.txt) before using or redistributing the adapted model. The browser loads the model on demand and verifies each ZIP and the joined weights.

## Reconstruct the GGUF

From the downloaded release directory, choose a new output path. Keep the license and notice with the model.

```sh
set -e
for part in toolLLM-0{1,2,3,4}.zip
do
    unzip -p "$part" modified.gguf.part
done > assistant-Q5_0.gguf
printf '%s  %s\n' 084a6cd73dd56f5e1e9f94951fa70bf56395a63a0518429fed57a50ab56177df assistant-Q5_0.gguf | sha256sum -c -
```

## Rebuild

Follow the [training procedure](../../../experiments/editor/README.md) first. Use a built llama.cpp checkout at revision `1579b02545274244eb159d204218d8dfab37baf0`. From the WireVM root run the following with FUNCTIONGEMMA_ROOT and LLAMA_CPP set.

```sh
source experiments/diagram_dialogue/env.sh
python experiments/editor/gemma_export.py Q5_0
```

Use the [same prompt](../../../experiments/editor/gemma_data.py) and [executor](../../../wirevm/tools/editor.py) for inference. The model emits SOP calls. The executor verifies arguments and generates the response. See the [comparison and browser checks](../../../experiments/editor/results.md).
