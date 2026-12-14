# Running text in, text out on the DGX Spark

What this runs and why: [Text in, text out](../docs/specs/DS/DS33-text-out.md), section 8 for the goal (a small
assistant for a web page or a game: simple talk from a general model, the domain's work from tools). In short:
soplang-nlu reads every sentence of a corpus into syntax wires; a sequence model learns to write syntax wires
(and tool calls) as a language model writes words; a model of the same kind learns the way back to text.

## For a session started on the Spark

Do these in order and stop at the first that fails; report what failed, with its output.

1. Setup (section 1). The tests must pass: `python3 -m unittest discover -s tests -p 'test_*.py'`.
2. `JOBS=16 LIMIT=20000 spark/run.sh data`: a small first build. Record how long each corpus took to read and the
   `skipped` counts of each manifest (`datasets/*-v1.json`): these replace the estimates of section 3.
3. The realiser that points to the circuit's words (DS33, section 7, item 1). The tiny realiser that writes words
   did worse than the wire order (34% against 61%).
4. The plan of DS33, section 9, in its order: the **Step** model over VSA wire vectors, about 25 million numbers,
   trained first as a language model on the conversations (`soda-v1`, `smoltalk-v1`, `stories-v1`), then
   fine-tuned on tool calls (`text-v1`); then **Plan** on the same data; then **Search** with checks. Beside them,
   the token model already built (`spark/run.sh base`, `domain`, `eval`) and a text model of the same size, as the
   baselines of the comparison in section 9. In the Step model, compare the four ways of giving words their
   vectors (DS33, section 10: random, random indexing, from the KB, a small learned code), and score the domain
   model on the conversation tests too, to see what fine-tuning kept.
5. Commit `experiments/e9_text/*.json` and the manifests, and add the numbers to DS33 and `experiments/README.md`
   (E9), each with its command.

Rules that hold here as everywhere: `AGENTS.md`. Bulk data and models stay in `runs/`; never commit them.

## 1. Setup (once)

DGX OS has Docker with the NVIDIA runtime. Use the current NGC PyTorch container (an arm64 tag of
`nvcr.io/nvidia/pytorch`), with the checkouts side by side in one folder mounted at `/work`:

```sh
mkdir -p ~/wire && cd ~/wire
git clone https://github.com/ml-circuits-research/sop-wireVM sop-wirevm
git clone <soplang-nlu> soplang-nlu                       # the reader
git clone <soplang-words-lib> soplang-words-lib           # the rule engine and knowledge worlds (tests)
git clone --depth 1 https://github.com/openai/grade-school-math
docker run --gpus all -it --rm -v ~/wire:/work -w /work/sop-wirevm nvcr.io/nvidia/pytorch:<arm64 tag> bash
# inside the container
apt-get update && apt-get install -y nodejs npm           # the reader runs in Node and calls spaCy
pip install spacy datasets huggingface_hub
python3 -m spacy download en_core_web_sm
(cd ../soplang-nlu && npm install)
python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name())"
```

## 2. The steps of `spark/run.sh`

| Step | What it does |
| --- | --- |
| `data` | the base corpora: SODA (everyday conversations grounded in common sense, CC-BY-4.0), smol-smoltalk (chat made for models under a billion numbers, Apache-2.0), TinyStories (simple English, CDLA-Sharing-1.0); the domain: GSM8K worked solutions with tool calls (MIT). Each is read by soplang-nlu and built with a manifest |
| `base` | the general model: conversations and texts as sequences of wires; the realiser |
| `domain` | fine-tuning: the general model learns the tool calls of the domain (`--init`) |
| `eval` | the results to `experiments/e9_text/` |

Settings: `SIZE` (tiny, small, base, large), `LIMIT` (conversations or texts per corpus), `JOBS` (reader
processes), `EPOCHS`.

## 3. How long (estimates, to be replaced by measurements)

| Step | Basis | Estimate |
| --- | --- | --- |
| Reading 1 million sentences | one soplang-nlu process read 61,000 sentences in 5 minutes here (about 200 a second); 16 at once | about 5 minutes |
| Reading 1 billion words (about 70 million sentences) | the same | about 6 hours |
| Training `small` (about 25 million numbers) on 0.4 billion tokens | 6 x numbers x tokens; 25 of the about 100 TFLOPS the GPU reaches in bfloat16 | under an hour |
| Training a GPT-2-small-sized model (124 million numbers) on 1 billion words of text | 5 billion tokens as wires today | about 2 days |
| The same on 10 billion words | 50 billion tokens | about 17 days: not before one position per wire |

The GPU's bfloat16 throughput is a review's measurement (about 99.8 TFLOPS); the 25% of it a model of this size
really uses is an assumption. Step 2 of the list above replaces these with measured numbers.
