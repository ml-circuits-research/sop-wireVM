[Vision](README.md) › Plan

# Plan: data, experiments on the DGX Spark, repository

This page: where problems with solutions come from, the order of experiments, and how the repository is laid
out.

## Problems with solutions

What matters about a dataset is what its solutions give beyond the answer ([Self-learning](04-self-learning.md#what-a-solution-can-give-and-what-each-is-worth)).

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
order of intake: [Step-by-step datasets](23-step-datasets.md); the recipe that trains on them:
[Training across tasks](22-training-across-tasks.md). Texts used for evaluation must stay out of training, as
soplang-nlu already enforces for its own data.

**Synthetic bootstrap.** The first traces should come from generated problems, where programs and twins are
free and the anti-shortcut check is exact. Real problems come second, with steps. Problems with only an answer
come last, through refinement, and their traces are trusted only where a twin or a template confirms them.

## Experiments, in order

Each line is one script and one table. A step starts only when the gate before it holds.

| Step | What | Gate | Where |
| --- | --- | --- | --- |
| Done | E1 micro-world loop; E1b examples for a new combination; E2 GSM8K traces; E3 KB lookup; E4 an engine behind a TWire; E5 thinking; G1 script with the stand-in reader | | this repository, a 2-core CPU |
| Day 0 | **Unblock** ([blockers](26-blockers.md)): soplang-nlu's readers runnable outside one machine; the KB adapter over existing stores | — | — |
| Day 1 | **G1**: read GSM8K and the micro-world texts with brainVSS; coverage | G1 | Spark CPU; needs soplang-nlu's models |
| Days 2-3 | **G2**: discovery with steps on real circuits; lexicon from sop-knowledge-worlds as the KB | G2 | Spark CPU, problems in parallel |
| Days 3-5 | **G3**: train M0 on G2's traces; closed loop on held-out problems; micro-world through the real reader | G3 | CPU |
| Week 2 | **E4**: widen the micro-world (percent, comparison, rates, time), one family and one TWire at a time; twins everywhere | each family at 95% | CPU |
| Week 2 | **E5**: M1, the wire transformer, against M0 on the same examples; the left-out-family test | M1 at least equal to M0 in closed loop | Spark GPU |
| Week 3 | **E6**: refinement. Hide the steps of half of GSM8K, discover with the model's help, compare with the hidden steps | traces right at least 80% | Spark |
| Week 3 | **G4**: recall at k on a clean KB; `tw.kb-follow` on a small relation set; MetaQA or KQA Pro | G4 | Spark |
| Later | **E7**: the KB at scale: YAGO 4.6 (143 million wires, already built), then Wikidata in a triple store; recall at k again at each size | recall does not fall | Spark, NVMe |
| Later | **E8**: small WMem capacity with the memory plugin; macro TWires from frequent sub-traces | | Spark |
| Alongside | **Menu in stages**: choose the TWire, then each parameter; offer only relevant TWires | 256 TWires and 40 wires under 5 ms per step | CPU |
| Early | **Decomposition** ([strategy](24-decomposition.md#6-what-to-do-first)): a nestable machine, `tw.split` and `tw.solve`, long composed problems, flat against decomposed with local checks | decomposed with checks clearly above flat at 8 to 16 steps | CPU |
| Early | **Meaning in memory** ([proposal](28-meaning.md#9-first-steps)): sentence numbers and agreement features from the adapter; `tw.refer` with pronoun families and twins; questions about the text; ties absorbed against ties as steps against ties given | ties as steps at least equal the absorbed ones on end tasks | CPU |
| Later | **semantic-goal in soplang-nlu**: the machine with meaning steps against the machine given semantic-goal output as extra wires; remove the layer from soplang-nlu only if the first is at least as good | — | needs soplang-nlu's readers |
| Later | **Narratives and documents** ([proposal](20-narratives-and-documents.md#10-order-of-work-when-this-is-taken-up)): document wires and text by templates; events and order; symbolic summaries; composition | MATRES for order, QuALITY for long texts, BookSum for summaries | CPU, Spark for a style model |
| Alongside | **Engines**: reading rules for more sentence shapes on real circuits; a second engine (a solver) with the same pattern | each new rule set keeps E4 at 100% | CPU |
| Alongside | **Checks**: units through multiplication and division; a second derivation; then consolidation only of what a check confirmed | confident answers stay above 97% right; consolidation does not lower the first choice | CPU |
| Alongside | **Context**: route turns by their semantic-goal type; preferences as weights; the order WMem, CTXT, KB when wires disagree | the tests of [Context](11-context.md) extended to learned calls | CPU |

Sizing, as estimates to check on the machine: reading 7,473 questions with brainVSS at its measured median of
654 ms per text is about an hour and a half on one thread, less with workers; discovery for GSM8K is seconds;
M0 trains in seconds; M1 at 5 to 30 million weights on a few hundred thousand steps is minutes to hours on the
Spark's GPU; a YAGO-size SQLite store fits the NVMe and its hot index pages fit the 128 GB of shared memory.

## Running what exists

```sh
python3 -m unittest discover -s tests -p 'test_*.py'            # 27 tests, 6 seconds; 3 need SOPWORLD_ROOT

python3 experiments/e1_toy/run.py --out experiments/e1_toy/results-seed1.json        # 80 seconds, one core
python3 experiments/e1_toy/fewshot.py                           # 2 minutes
python3 experiments/e1_toy/show_choice.py                       # one problem, step by step
python3 experiments/e1_toy/walkthrough.py                       # training and solving, every input and output
python3 experiments/e1_toy/table_size.py                        # the model's table size against results
python3 experiments/e1_toy/why.py                               # why one call wins, fact by fact
python3 experiments/e1_toy/structure.py                         # structure against words alone
python3 experiments/e1_toy/scaling.py                           # cost of a step against tools and wires
python3 experiments/e1_toy/decomposition_math.py                # reliability and search cost: flat against decomposed (a model)
python3 experiments/e5_think/run.py                             # 45 seconds

git clone --depth 1 https://github.com/openai/grade-school-math ../grade-school-math
gcc -O3 -march=native -o /tmp/exprsearch experiments/e2_gsm8k_traces/exprsearch.c -lm
python3 experiments/e2_gsm8k_traces/analyze.py ../grade-school-math/grade_school_math/data/train.jsonl /tmp/exprsearch

python3 experiments/e3_kb_lookup/run.py                         # 40 seconds, 400 MB of disk for a moment

# with checkouts of soplang-nlu and soplang-words-lib beside this one
node tools/check-with-sopworld.mjs ../soplang-words-lib
SOPWORLD_ROOT=../soplang-words-lib python3 -m unittest discover -s tests -p 'test_*.py'
python3 experiments/e4_engine/run.py --sopworld ../soplang-words-lib                 # 10 seconds
node tools/read-problems.mjs --nlu ../soplang-nlu --in problems.jsonl --out circuits.jsonl --strategy brainvss
python3 experiments/g1_reader/coverage.py circuits.jsonl
```

Python 3.10 or later with numpy; Node 22 for the tools; no other dependency.

## The repository

```text
docs/vision/          this documentation
schemas/wirevm.sop    the machine's wires and the TWire contracts, in SOP Lang
schemas/proposed/     contracts proposed and not built (narrative.sop, decomposition.sop), each with an example run
wirevm/
  sop.py              read and write wires
  schema.py           the TWire contracts, read from the schema's tw.param wires
  vm.py               the machine: memories, loop, provenance, promotion, the menu of calls
  twires.py           the registry and the minimal TWire set
  plugins/            optional TWires: percent.py (an example), memory.py (tw.drop, tw.save),
                      engine.py (an engine behind a TWire; the sopworld rule engine)
  kb.py               the KB interface, tolerant lookup, MemoryKB and SqliteKB
  importers/skw.py    knowledge worlds into k.number wires, by kb.map wires (schemas/import/)
tools/import/        RDF importer and its store reader, Wikidata properties, knowledge-world catalog (Node)
tools/reasoning/     60 reasoning tools (logic, abduction, induction, graphs, constraints, math, decision)
tools/datasets/      dataset audits (FinQA)
tests/js/            tests of the Node tools: npm install && npm test
  search.py           trace discovery, fingerprints, twins, waypoints, steps, compile and replay
  policy.py           candidates, features, the baseline model M0, the model file (save, load)
  think.py            variants, checks, vote, abstention, consolidation
  toy.py              the micro-worlds: word problems, family relations
worlds/kin/           rules and words of the family-relation world, in SOP Lang
tools/
  read-problems.mjs   the adapter: texts through soplang-nlu's reader to circuits
  flat-reader.mjs     a stand-in reader and fallback
  sopworld-engine.mjs sopworld as a line server for the engine TWire
  check-toy-circuits.mjs, check-with-sopworld.mjs, check-schemas.mjs
experiments/          E1 to E5 and the G1 script, with their results
tests/
```
