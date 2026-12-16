[Specifications](../README.md) › DS08 Plan

# Plan: data, experiments on the DGX Spark, repository

**Current dialogue work** follows [DS34](DS34-chat.md) and the [Spark instructions](../../../spark/README.md).
The earlier plan below describes the original experiments. For chat, run the three VSA strategies and
decodeNL before any tool training. Use the CSV layout in [dataset](../../../dataset/README.md).


> **DS08.** The plan; it changes as experiments decide.
> **Requirements:** [UR-08](../UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark), [UR-42](../UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices), [UR-10](../UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](../UR.md#ur-14-validate-small-design-for-large), [UR-39](../UR.md#ur-39-what-would-prevent-an-iteration-of-implementation) · **Functions:** [FS-22](../FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) · **Qualities:** [NFS-10](../NFS.md#nfs-10-runs-on-a-dgx-spark-cpu-first), [NFS-13](../NFS.md#nfs-13-measured-reproducible-committed)

## Abstract: the request, in the owner's words

> "Deliver a feasibility analysis, simple simulations, an initialised experiment that I can run on a DGX Spark, data sources, algorithms, training pipelines." ([UR-08](../UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark))

> "Do one more review; fix in the plan and in the documentation what seems evidently wrong; mark clearly which experiments must be done at the beginning, to decide better where there are several choices." ([UR-42](../UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices))

This page: where problems with solutions come from, the order of experiments, and how the repository is laid
out.

## Problems with solutions

What matters about a dataset is what its solutions give beyond the answer ([Self-learning](DS04-self-learning.md#what-a-solution-can-give-and-what-each-is-worth)).

| Data | Problems | Solutions give | Use | Licence |
| --- | --- | --- | --- | --- |
| **The micro-world** (`wirevm/toy.py`), widened | unlimited | program, steps, twins | Bootstrap and regression test; every new TWire gets a family here first | this repository |
| **GSM8K** | 7,473 train, 1,319 test | steps as calculator notes | The first real set; E2 is measured on it | MIT (checked in its repository) |
| **GSM-Symbolic** | templates built from GSM8K problems, with generated variants | twins | Anti-shortcut check on real text; evaluation only | CC BY-NC-ND 4.0 (checked on its dataset card) |
| SVAMP, ASDiv, MAWPS | about 1,000, 2,300, 3,300 | an equation | One- and two-step classes, closer to the validation target than GSM8K | confirm at intake |
| MathQA | about 37,000 | operation programs | Steps for a wider operation set | confirm at intake |
| bAbI | 20 generated tasks | supporting sentences | Context memory: which earlier wires a question needs | confirm at intake |
| ProofWriter | generated rules and facts | proofs | Rule TWires | confirm at intake |
| KQA Pro, MetaQA | about 118,000; about 400,000 | step programs; hop paths | KB TWires with several hops | confirm at intake |

Sizes in the last five rows are from memory. A fuller list, with what each dataset's steps map to and a proposed
order of intake: [Step-by-step datasets](DS23-step-datasets.md); the recipe that trains on them:
[Training across tasks](DS22-training-across-tasks.md). Texts used for evaluation must stay out of training, as
soplang-nlu already enforces for its own data.

**Synthetic bootstrap.** The first traces should come from generated problems, where programs and twins are
free and the anti-shortcut check is exact. Real problems come second, with steps. Problems with only an answer
come last, through refinement, and their traces are trusted only where a twin or a template confirms them.

## Decide first: experiments that choose between alternatives

Where the design has several options, one experiment decides. They are ordered by what they need: the first
group runs now, on a CPU, in the micro-world, with the reader that runs here (`spacy-direct`) and no GPU. Each is one script and one table.

| # | Decision | Options | Experiment | What decides | Needs |
| --- | --- | --- | --- | --- | --- |
| D0 | **One model: the next VSA point** (first, by the owner's choice, 2026-12-14) | M0's hand-made features; a generic encoder of wires as VSA points with a linear decoder, a small network step by step, or the whole plan from the problem as read | E1's problems, circuits and traces; families left out; then one shared dataset of five kinds of task with Search, Step and Plan ([DS31](DS31-vsa-points.md), [DS32](DS32-three-architectures.md)) | the generic model at least equal inside trained kinds | CPU. **Done**: inside trained kinds 98.5% to 100% against M0's 99.5% to 99.8% (E7); the generic model is now the machine's model, with no rule written by hand, and solves 96% to 100% of new problems of five trained kinds (E8). **Open**: transfer to a new way of asking (24% to 64%), a new combination of operations (at most 53%), a new relation (0% to 4%) |
| D1 | How a new TWire is taught | a few hand examples; templates with twins and contrast problems; with or without replay of old examples; fine-tune or retrain | teach one new TWire end to end; solved share against 10 to 500 new examples; old families before and after | the smallest number of examples at which held-out problems of the new TWire reach 95% with no loss on old families | CPU. **First result** ([Teaching a TWire](DS29-teaching-a-twire.md)): 20 to 50 problems within trained wordings; replay and contrast problems are both needed; open: wordings never trained on (0% and 11%) |
| D2 | Ties between mentions | absorbed by the model; explicit steps (`tool.refer`); given (the ceiling) | pronoun families with twins; questions about the text ([Meaning](DS28-meaning.md#10-first-steps)) | steps at least equal absorbed on end tasks, and answer "what does it refer to" | CPU |
| D3 | Long problems | flat; decomposed without checks; decomposed with local checks and retry | composed problems of 8 to 16 steps ([Decomposition](DS24-decomposition.md#6-what-to-do-first)) | decomposed with checks clearly above flat | CPU |
| D4 | What a child machine starts with | all of the parent's memory; declared inputs; declared and pulls; declared, learned selection and pulls | the same problems as D3 ([context selection](DS24-decomposition.md#5-what-the-child-gets-choosing-its-initial-working-memory)) | subgoals solved, steps, menu size | CPU, after D3 |
| D5 | How the menu is built | one stage (every call scored); two stages (the TWire, then each parameter) | accuracy and time per step at 16, 64, 256 TWires and 10 to 40 wires | two stages lose under 1 point and stay under 5 ms per step | CPU |
| D6 | Engines as instructions | one hand-written tool module per engine; one generic tool module over the 60 reasoning tools' definitions | wrap three tools of different families (a Horn prover, a path search, a constraint solver); teach each with D1's method | the generic tool module teaches each tool with no tool-specific code | CPU, after D1 |
| D7 | Planning by the library | does `std.plan` over methods in `k.procedures` form give the splits the problems of D3 need, behind `tool.split` | the problems of D3 | every split the reference solutions use is produced; what is missing is added as methods, not as code | CPU, soplang-words-lib |
| D8 | The reader | `spacy-direct` (runs here); brainVSS, rVSS, combVSS (need the library's models) | G1 below, per reader; then E1 and E6 again with each | coverage of operands and valid circuits; problems solved in closed loop | **First result**: `spacy-direct` gives a valid circuit for 7,471 of 7,473 GSM8K questions and every digit operand in 93.4% of problems (95% needed); the others need soplang-nlu's models |
| D9 | The KB store and lookup | this repository's SQLite; the RDF compact store behind an adapter; string stages alone or with a semantic stage | G4 below | recall at k on real questions, time per lookup | the adapter; a built store |
| D10 | The model | M0 (hashed features that name keys of the syntax schema); a schema-agnostic encoder (features by walking references, key names from the data, number relations from tools); M1 (a small neural model over wires) | the same examples, closed loop; the left-out-family test; D1's held-out wording; problems with meaning wires | the generic encoder at least equal to M0 in closed loop, then M1 at least equal to it, and fewer examples for a new TWire or new words | the encoder: CPU; M1: GPU |
| D11 | Meaning wires or semantic-goal | meaning steps in the machine; semantic-goal output as extra wires | the same problems through both | decides whether semantic-goal stays in soplang-nlu | soplang-nlu's readers; after D2 |

Decided already, by measurement: supervision (steps and a twin, not the answer alone: E1, E2); structure in the
model's input (kept: E1d); thinking after the first choice (kept, with abstention: E5); composition of rules
(inside an engine, not by the model: E4).

## Experiments, in order

A step starts only when the gate before it holds. Experiments done keep their numbers (E1 to E6); later ones
are named, not numbered.

| When | What | Gate | Where |
| --- | --- | --- | --- |
| Done | E8 three architectures on one shared dataset (D0); E7 wires as VSA points (D0); E1 micro-world loop; E1b examples for a new combination; E2 GSM8K traces, also with an imported KB; E3 KB lookup; E4 an engine behind a TWire; E5 thinking; E6 teaching a new TWire (D1, first result); G1 with one reader of soplang-nlu (D8, first result). Since 2026-12-13 all of them read their texts through soplang-nlu | | this repository, a 2-core CPU |
| Now | **The next steps of [DS32](DS32-three-architectures.md#6-next)** (identifiers seen as words, more ways of asking from real problems, a check not written by hand, long problems), then **D1 to D7**; none needs a trained reader or a GPU | each row's own | CPU |
| Now, on the DGX Spark | **Text out** ([DS33](DS33-text-out.md#9-language-first-then-tools-the-three-strategies-compared-2026-12-14)): a language model of about 25 million numbers on conversations, then tool calls on the same model; Step first, then Plan, then Search; the realiser that points to the circuit's words; a text model of the same size as the baseline | the true next turn chosen among four; valid circuits; read back the same | Spark GPU; 16 reader processes |
| Now, in soplang-nlu | **Unblock** ([blockers](DS26-blockers.md)): its readers runnable outside one machine | — | — |
| Then | **G1** again: numbers lifted from wherever a circuit holds them; GSM8K and the micro-world texts with the trained readers (D8) | G1 | Spark CPU; soplang-nlu's models |
| Then | **G2**: discovery with steps on real circuits; the knowledge worlds as the KB | G2 | Spark CPU, problems in parallel |
| Then | **G3**: train the model on G2's traces; closed loop on held-out GSM8K problems (its micro-world half holds: E1 on read circuits) | G3 | CPU |
| Then | **Wider micro-world**: percent, comparison, rates, time; each new TWire taught with D1's method; twins everywhere | each family at 95% | CPU |
| Then | **A larger model** against the generic model (D10) | at least equal in closed loop, better on what was never trained on | Spark GPU |
| Then | **Refinement**: hide the steps of half of GSM8K, discover with the model's help, compare with the hidden steps | traces right at least 80% | Spark |
| Then | **G4**: the KB adapter; recall at k on a clean KB (D9); `tool.kb-follow` on a small relation set; MetaQA or KQA Pro | G4 | Spark |
| Later | **The KB at scale**: YAGO 4.6 (built: 143 million wires for its facts, 534 million for the full release), then Wikidata; recall at k again at each size | recall does not fall | Spark, NVMe |
| Later | **Small working memory** with the memory tool module; macro TWires from frequent sub-traces | | Spark |
| Later | **Narratives and documents** ([proposal](DS20-narratives-and-documents.md#10-order-of-work-when-this-is-taken-up)): the library's composer behind TWires; events and order; symbolic summaries | MATRES for order, QuALITY for long texts, BookSum for summaries | CPU, Spark for a style model |
| Later | **semantic-goal in soplang-nlu** (D11) | — | soplang-nlu's readers |
| Alongside | **Engines**: reading rules for more sentence shapes on real circuits; a second engine (a solver) with the same pattern | each new rule set keeps E4 at 100% | CPU |
| Alongside | **Checks**: units through multiplication and division; a second derivation; then consolidation only of what a check confirmed | confident answers stay above 97% right; consolidation does not lower the first choice | CPU |
| Alongside | **Context**: route a turn into memory by meaning steps (`tool.prefer`, `tool.ask`, [Meaning](DS28-meaning.md)); preferences as weights; the order WMem, CTXT, KB when wires disagree | the tests of [Context](DS11-context.md) extended to learned calls | CPU |

## Running what exists

```sh
python3 -m unittest discover -s tests -p 'test_*.py'            # 40 tests, 35 seconds; 3 need SOPWORLD_ROOT.
                                                                # They run on readings kept in readings/: no reader needed.

# Everything below reads texts through soplang-nlu. A text already read on this machine is taken from
# runs/readings/; a new one needs the checkout and, for the default reader, Python with spaCy and en_core_web_sm.
export SOPLANG_NLU_ROOT=../soplang-nlu                          # WIREVM_READER=spacy-direct is the default
pip install spacy && pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl

python3 -m wirevm.datasets build --name mix-v1                  # the shared dataset: 2 minutes
python3 experiments/e8_architectures/run.py --seed 1            # Search, Step, Plan: 6 minutes
python3 -m wirevm.textdata build --name text-v1 --gsm8k ../grade-school-math/grade_school_math/data   # text to text: 5 minutes
python3 -m wirevm.wirelm train --data text-v1 --tasks realize --size tiny --epochs 4 --out runs/wirelm/realize-tiny   # 44 minutes; needs PyTorch
python3 experiments/e1_toy/run.py --out experiments/e1_toy/results-seed1.json        # with M0: 2 minutes, one core
python3 experiments/e1_toy/fewshot.py                           # 2 minutes
python3 experiments/e1_toy/show_choice.py                       # one problem, step by step
python3 experiments/e1_toy/walkthrough.py                       # training and solving, every input and output
python3 experiments/e1_toy/table_size.py                        # the model's table size against results
python3 experiments/e1_toy/why.py                               # why one call wins, fact by fact
python3 experiments/e1_toy/structure.py                         # structure against words alone
python3 experiments/e1_toy/scaling.py                           # cost of a step against tools and wires
python3 experiments/e1_toy/decomposition_math.py                # reliability and search cost: flat against decomposed (a model)
python3 experiments/e5_think/run.py                             # 75 seconds
python3 -m wirevm.teach run schemas/teach/rem.sop --report experiments/e6_teach/results/rem.json   # teach a TWire: 4 minutes
python3 -m wirevm.teach bench-check                             # every benchmark example replays

git clone --depth 1 https://github.com/openai/grade-school-math ../grade-school-math
gcc -O3 -march=native -o /tmp/exprsearch experiments/e2_gsm8k_traces/exprsearch.c -lm
python3 experiments/e2_gsm8k_traces/analyze.py ../grade-school-math/grade_school_math/data/train.jsonl /tmp/exprsearch

python3 experiments/e3_kb_lookup/run.py                         # 40 seconds, 400 MB of disk for a moment

# with checkouts of soplang-nlu and soplang-words-lib beside this one
node tools/check-with-sopworld.mjs ../soplang-words-lib
SOPWORLD_ROOT=../soplang-words-lib python3 -m unittest discover -s tests -p 'test_*.py'
python3 experiments/e4_engine/run.py --sopworld ../soplang-words-lib                 # 35 seconds
node tools/read-problems.mjs --nlu ../soplang-nlu --in ../grade-school-math/grade_school_math/data/train.jsonl --out runs/g1/gsm8k.jsonl \
     --strategy-module ../soplang-nlu/strategies/spacy-direct/index.mjs --strategy-export spacyDirect      # G1: 4 minutes
python3 experiments/g1_reader/coverage.py runs/g1/gsm8k.jsonl --out experiments/g1_reader/results-spacy-direct-gsm8k-train.json
python3 -m wirevm.reading                                       # after changing tests: keep the readings they need
```

Python 3.10 or later with numpy (and spaCy for the default reader). Node 22.13 or later for the tools; the importers under `tools/import/` need
`npm install` (n3, fflate, yauzl).

## The repository

```text
docs/specs/           UR.md, FS.md, NFS.md (requirements and specifications) and DS/ (design specifications)
docs/knowledge/       import rules and procedures (from goal-to-tool); docs/reasoning-tools/ the reasoning tools
schemas/wirevm.sop    the machine's wires and the TWire contracts, in SOP Lang
schemas/proposed/     contracts proposed and not built (narrative, decomposition, meaning), each with an example
schemas/import/       mappings and schemas of the importers
schemas/tools/        contracts of the TWires outside the minimal set
schemas/teach/        the types of a teaching spec, and the specs
wirevm/               the core: it manages the machine, searches over variants, queries the model
  sop.py              read and write wires
  schema.py           the TWire contracts, read from the schema's tool.param wires
  vm.py               the machine: memories, loop, provenance, promotion, the menu of calls
  twires.py           the registry of tools: TWires, loaders, checks, kinds of parameters
  kb.py               the KB interface, tolerant lookup, MemoryKB and SqliteKB
  search.py           trace discovery, fingerprints, twins, waypoints, steps, compile and replay
  model.py            the model: wires as vectors, scores of the legal calls, training, the model file
  datasets.py         the shared dataset: build, verify by replay, load against its manifest
  wireseq.py          wires and texts as tokens, and back
  textdata.py         text-to-text datasets read by soplang-nlu
  wirelm.py           the sequence model that writes wires or text (PyTorch)
  think.py            variants, vote, abstention, consolidation (Search)
  reading.py          texts to soplang-nlu and back; the store of readings
  tools/              all processing: core.py (the minimal TWire set), perceive.py (numbers of a circuit),
                      checks.py (what a constraint in force demands), percent.py, remainder.py, maximum.py,
                      memory.py (tool.drop, tool.save), engine.py (an engine behind a TWire)
  importers/skw.py    knowledge worlds into k.number wires, by kb.map wires (schemas/import/)
  toy.py              the micro-worlds, as text: word problems, family relations
  teach/              teaching a new TWire: generate, discover, check, fine-tune, evaluate, add to the benchmark
readings/             circuits read by soplang-nlu for the texts the tests use
datasets/             the shared dataset mix-v1, and the manifests of the text-to-text datasets
spark/                running text out on the DGX Spark: setup, corpus, run.sh
worlds/kin/           rules and words of the family-relation world, in SOP Lang
tools/
  read-problems.mjs   the adapter: texts through soplang-nlu's reader to circuits
  sopworld-engine.mjs sopworld as a line server for the engine TWire
  check-with-sopworld.mjs, check-schemas.mjs
  import/             RDF importer and its store reader, Wikidata properties, knowledge-world catalog (Node)
  reasoning/          60 reasoning tools (logic, abduction, induction, graphs, constraints, math, decision)
  datasets/           dataset audits (FinQA)
experiments/          E1 to E6 and the G1 script, with their results
benchmarks/           verified examples per TWire, added by the teaching pipeline
tests/                Python tests; tests/js/ the Node tools' tests (npm install && npm test)
```
