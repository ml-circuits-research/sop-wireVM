# Running text in, text out on the DGX Spark

What this runs and why: [Text in, text out](../docs/specs/DS/DS33-text-out.md). In short: soplang-nlu reads every
sentence of a corpus into syntax wires; a sequence model learns to write syntax wires (and tool calls) as a
language model writes words; a second model of the same kind learns the way back from wires to text.

## 1. Setup (once)

DGX OS has Docker with the NVIDIA runtime. Use the current NGC PyTorch container (an arm64 tag of
`nvcr.io/nvidia/pytorch`), with the four checkouts side by side in one folder mounted at `/work`:

```sh
mkdir -p ~/wire && cd ~/wire
git clone https://github.com/ml-circuits-research/sop-wireVM sop-wirevm
git clone <soplang-nlu> soplang-nlu                       # the reader
git clone <soplang-words-lib> soplang-words-lib           # the rule engine and knowledge worlds (tests)
git clone --depth 1 https://github.com/openai/grade-school-math
docker run --gpus all -it --rm -v ~/wire:/work -w /work/sop-wirevm nvcr.io/nvidia/pytorch:<arm64 tag> bash
# inside the container
apt-get update && apt-get install -y nodejs npm           # the reader runs in Node and calls spaCy
pip install spacy huggingface_hub
python3 -m spacy download en_core_web_sm
(cd ../soplang-nlu && npm install)
python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name())"
python3 -m unittest discover -s tests -p 'test_*.py'      # must pass, as on any machine
```

## 2. Run

```sh
spark/run.sh data      # GSM8K -> text-v1; 200,000 TinyStories -> stories-v1 (STORIES=, JOBS=)
spark/run.sh train     # three models of size SIZE (small by default): realize, stories, explain
spark/run.sh eval      # results -> experiments/e9_text/spark-*.json
SIZE=base spark/run.sh train && SIZE=base spark/run.sh eval
```

Every dataset is built once, with its manifest in `datasets/` (counts, sources, licences, reader, SHA-256); the
rows and the models go to `runs/`, which git ignores. Send back the manifests and `experiments/e9_text/*.json`.

## 3. How long (estimates, to be replaced by measurements)

| Step | Basis | Estimate |
| --- | --- | --- |
| Reading 200,000 stories (about 2.4 million sentences) | one soplang-nlu process read 61,000 GSM8K sentences in 5 minutes here (about 200 a second); 16 at once | 15 to 20 minutes |
| Reading all 2.7 million stories (about 32 million sentences) | the same | about 3 hours |
| Training `small` (6 layers, width 384, about 25M numbers) on 200,000 stories, 2 passes | about 0.4 billion tokens; 6 x parameters x tokens; 25 of the about 100 TFLOPS the GPU reaches in bfloat16 | under 1 hour |
| Training `base` (12 layers, width 768, about 115M numbers) on all stories, 1 pass | about 2.7 billion tokens | about 20 hours |
| Writing one sentence | a circuit is about 5 times longer than its text, and generation has no cache yet | slower than a text model of the same size; add a key-value cache before any timing claim |

The GPU's bfloat16 throughput is a measured figure of a review (about 99.8 TFLOPS); the 25% of it a model of
this size really uses is an assumption. The first `small` run replaces these estimates with measured ones.
