# SOP WireVM

We train small assistants to choose executable dialogue and drawing calls from the same 247,087 requests.<br>
toolVSS solved 74 of 128 held-out dialogues and wireVSS solved 83. Both failed half of the required clarifications.<br>
Try both on the [same board](https://ml-circuits-research.github.io/nlu-demo/). Check proposed calls and use Undo when an edit misses the request.

[Current plan](PLAN.md) · [Training and contracts](experiments/editor/README.md) · [Dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f6a3168a8411a9848c586544add64898fca03922/dataset/assistant/editor-v1) · [Coverage per tool](experiments/editor/operator-coverage.csv)

| Model | Input and decision | Test requests solved | Model |
| --- | --- | ---: | --- |
| [toolVSS](https://ml-circuits-research.github.io/nlu-demo/?mode=toolVSS) | [Aggregated wire features](experiments/editor/policies.py), one call and observation at a time | [7,031 / 8,137](experiments/editor/toolVSS-test-report.json) | [2.14 MB ZIP](models/editor/toolVSS.zip) |
| [wireVSS](https://ml-circuits-research.github.io/nlu-demo/?mode=wireVSS) | [Causal Transformer over wires](experiments/editor/policies.py), one call and observation at a time | [7,244 / 8,137](experiments/editor/wireVSS-test-report.json) | [4.02 MB ZIP](models/editor/wireVSS.zip) |
| toolLLM | [FunctionGemma 270M](experiments/editor/gemma_fit.py) reads text and the public board, then writes the full SOP program | Training | [Terms](models/editor/toolLLM/Notice.txt) |

Each model can request multiple operations in a turn. The same [editor](wirevm/tools/editor.py) validates references, applies calls to a staged scene and verifies the SVG before commit. The reader is soplang-nlu. Conversations use a small bank of speech acts and session names. There is no free text generation in this path.

Most edit prompts are simulated. The aggregate test includes 7,109 single-turn sessions and only 514 sessions with two requests. Social success measures agreement with an inferred reply category. For a harder check, inspect the separate panel of 128 conversations and the manual samples. These numbers do not estimate general conversational ability.

## Run the current models

Serve the [nlu-demo checkout](https://github.com/ml-circuits-research/nlu-demo) from its docs directory and open http://localhost:8787/. Choose a mode in Settings. The browser runs the checked-in weights without an inference server.

```sh
python3 -m http.server 8787 --bind 127.0.0.1 --directory ../nlu-demo/docs
```

For local tests with Python, install NumPy, Pillow, SciPy and DejaVu Sans. The integrated editor test uses Node 22 and the sibling soplang-words-lib. See the [reproduction instructions](experiments/editor/README.md) for training and the [browser notes](browser/README.md) for parity.

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
```

<details>
<summary>Earlier experiments and local dialogue prototypes</summary>

[Experiment history](experiments.md)

## Local dialogue

Build the local review candidate from the committed models and tables. Run from this checkout with the Python dependencies installed and soplang-nlu alongside it.

```sh
python -m experiments.e66_reactions.assemble_reactions
SOPLANG_NLU_ROOT=../soplang-nlu python -m wirevm.converse --strategy toolVSS --models ../external-data/wirevm/e66/toolVSS-e66-e63.zip --explain
```

Use `/reset` to clear the session. Omit `--explain` to hide the evidence.
The Python entry point for this candidate is
`open_chat("../external-data/wirevm/e66/toolVSS-e66-e63.zip", strategy="toolVSS")`. Without an
explicit checkpoint the default remains E42 in `wirevm.converse`. For wireVSS use
`open_chat(path_to_python_bundle, strategy="wireVSS")`. Both accept a turn of
syntax circuits and return text and circuits. The [E42 report](experiments/e42_toolvss/README.md)
shows how to inspect actual calls and sources. The [experiment log](experiments.md)
also covers the [earlier models](models/e29/release.json).

See also the [E18 masked review](experiments/e18_topics/README.md), [E23 knowledge pilot](experiments/e23_knowledge/README.md)
and [E24 controlled exercises](experiments/e24_hundred/README.md).

For SODA training, clone [sop-llm-dataset](https://github.com/ml-circuits-research/sop-llm-dataset)
next to this checkout. [Dataset instructions](dataset/README.md) describe compressed input and verification.

A virtual machine over SOP Lang wires that learns to solve problems stated in natural language.

[soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu) reads a text into wires. The machine takes
them into working memory and executes **TWires**: instructions that are themselves wires, with typed
references to wires in working memory and code that carries out their meaning. A model predicts the next
TWire; the machine executes it; the run ends with `tool.halt`. From problems with solutions the system discovers
the TWire sequences that lead to the solutions and trains the model on them.

```sop
@t1 tool.kb-find about=$w6        # "half as many clips": the KB brings @k.half value=0.5
@t2 tool.mul a=$q1 b=$k.half      # 48 * 0.5  ->  @r1 vm.num value=24 by=$t2
@t3 tool.add a=$q1 b=$r1          # 48 + 24   ->  @r2 vm.num value=72 by=$t3
@t4 tool.halt answer=$r2
```

**Start here: [docs/specs](docs/specs/README.md)**. The documentation follows the GAMP model:
[user requirements](docs/specs/UR.md) in the owner's words, the [functional](docs/specs/FS.md) and
[non-functional](docs/specs/NFS.md) specifications, and the design specifications `docs/specs/DS/DS01` to `DS35`
(the design, what was measured, the risks and the plan), each traced to the requirements it answers.

## Dialogue experiments

See [whole replies](experiments/e19_circuits/README.md), [instruction transfer](experiments/e20_generalize/README.md),
[selector adaptation](experiments/e21_selection/README.md), [literal reuse](experiments/e22_binding/README.md)
and [knowledge and topic changes](experiments/e23_knowledge/README.md).

[E16 training and search review](experiments/e16_transfer/README.md) tracks the ongoing SODA extension and optional searchVSS browser experiments.

For local small talk see [E12](experiments/e12_social/README.md), [E13 dialogue evaluation](experiments/e13_dialogue/README.md),
[E14 contrast and recall tests](experiments/e14_pairs/README.md) and [browser inference](browser/README.md).
[E15](experiments/e15_stories/README.md) compares wireVSS with a similarly sized token model on TinyStories.
See [E11](experiments/e11_scale/README.md) for the VSA-only predictor. E10 includes separate
experiments with auxiliary pretrained encoders.

The current [Spark workflow](spark/README.md) compares **wireVSS**, **circuitVSS** and **searchVSS**,
then **decodeNL** turns a circuit into text. [DS34](docs/specs/DS/DS34-chat.md) reviews the evidence,
including the limits of free dialogue. [DS35](docs/specs/DS/DS35-assistant.md) covers the assistant,
its stage diagnostics and the memorization and transfer tests. [Processed data](dataset/README.md) are grouped by domain.

## Earlier machine experiments (2026-12-13)

- **Two rules bound the code** ([Core and tools](docs/specs/DS/DS30-core-and-tools.md)), enforced by a test. The
  syntactic analysis comes from soplang-nlu: nothing here writes syntax wires. All processing is in tools
  (`wirevm/tools/`): the core manages the machine, searches over variants and queries the model.
- The machine, a registry of tools, a minimal set of seven TWires, a tolerant KB interface, trace discovery
  with an anti-shortcut check, and a baseline model: `wirevm/`, 40 tests.
- An engine behind a TWire (the SOP Lang rule engine sopworld, with proofs), a thinking loop (variants, checks,
  vote, abstention, consolidation), and context memory with statements and constraints in force.
- Six experiments and gate G1, all on circuits read by soplang-nlu (its `spacy-direct` strategy), with
  results: [experiments](experiments/README.md).
- Teaching a new TWire as a procedure: the skill `.claude/skills/teach-twire/` and `wirevm/teach/` (generate
  texts from templates, read them, discover and verify traces, data gates, fine-tune, evaluate, add to
  `benchmarks/`), on CPU, no language model: [how, and what was measured](docs/specs/DS/DS29-teaching-a-twire.md).
- Knowledge and tools brought over from goal-to-tool (now obsolete): the streaming RDF importer and its store
  reader, the Wikidata property vocabulary, the knowledge-world catalog, 60 reasoning tools, a FinQA audit, and
  the import rules: `tools/`, [docs/knowledge](docs/knowledge/README.md),
  [what and why](docs/specs/DS/DS27-from-goal-to-tool.md). 85 Node tests.
- E8 replaced the original model with a generic encoder. DS34 tests the trained readers.
  Combining free dialogue and reliable planning over an external knowledge base is still open.

## Run

```sh
python3 -m unittest discover -s tests -p 'test_*.py'      # on readings kept in readings/: no reader needed
SOPLANG_NLU_ROOT=../soplang-nlu python3 experiments/e1_toy/run.py      # reads its texts through soplang-nlu
npm install && npm test                                   # the Node tools
```

Python 3.10 or later with NumPy. The drawing tests require Pillow and the DejaVu Sans font. Drawing model fitting also uses SciPy. Use spaCy and `en_core_web_sm` for the reader that runs without soplang-nlu's
trained models. The tools under `tools/` need Node 22 and checkouts of soplang-nlu and soplang-words-lib. Every
command: [the plan](docs/specs/DS/DS08-plan.md#running-what-exists).

</details>
