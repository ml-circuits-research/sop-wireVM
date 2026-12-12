# sop-wireVM: vision

This folder: what sop-wireVM is meant to be, the design chosen, what was measured before writing it down, and
what to run next. Written 2026-12-12 from the owner's brief; everything marked *measured* was run on that day
and can be run again from `experiments/`.

## The idea in short

A person states a problem in natural language. [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu)
reads the text and writes how each sentence is built, as SOP Lang wires. sop-wireVM is a small virtual machine
that takes these wires and reaches an answer by executing **TWires**: instructions that are themselves SOP Lang
wires, with typed parameters (references to wires in working memory) and code that carries out their meaning.

```sop
@t1 tw.kb-find about=$w6        # "half as many clips": look the words up, the KB brings @k.half value=0.5
@t2 tw.mul a=$q1 b=$k.half      # 48 * 0.5  ->  @r1 vm.num value=24 by=$t2
@t3 tw.add a=$q1 b=$r1          # 48 + 24   ->  @r2 vm.num value=72 by=$t3
@t4 tw.halt answer=$r2
```

A model predicts the next TWire and its references; the machine executes it; this repeats until `tw.halt`.
The system teaches itself: from problems with solutions it discovers the TWire sequences that lead to the
solutions, then trains the model on them, so that it solves new problems of the same class.

## Verdict

| Question | Answer |
| --- | --- |
| Is the machine itself feasible? | Yes. It is built and tested here (`wirevm/`, 16 tests), and its wires load in the SOP Lang engine sopworld. |
| Does the self-learning loop work end to end? | Yes, on a micro-world: with worked steps and one twin problem, 99.8% of unseen problems of the trained families are solved (*measured*, E1). |
| Is the naive version feasible (final answer only, forward search)? | No. On GSM8K the smallest trace that reaches the answer is the reference computation for 38% of the easiest quarter of problems, and for 7% of those with four operations (*measured*, E2). The rest are shortcuts. |
| What fixes it? | Using what a solution gives beyond the answer: its steps (the trace is then determined for 73% of GSM8K problems, up to constants) and a twin problem with other numbers (*measured*, E1 and E2). |
| What is not shown yet? | The real reader's circuits on real problems (its models are not in its repository), a neural model at scale, retrieval from a large KB, and steps combined in ways never seen in training (0% on three of five left-out families, *measured*). |
| Will it scale to billions of KB wires? | Storage and lookup: yes, with known engines. The open risk is choosing the right wire among many, not finding wires fast. |

The path proposed: validate three small gates in the first days ([07](07-feasibility.md#fail-fast-gates)), on
controlled problem classes and a small clean KB, before any work at scale.

## Pages

| Page | What it answers |
| --- | --- |
| [01 The machine](01-machine.md) | The three memories, the loop, provenance, what the run time does by itself |
| [02 TWires](02-twires.md) | The contract of a TWire, the minimal set for validation, how to add one |
| [03 The adapter](03-adapter.md) | What soplang-nlu really returns and how it becomes working memory |
| [04 Self-learning](04-self-learning.md) | Trace discovery without blind search, anti-shortcut checks, the training loop |
| [05 The model](05-model.md) | The next-TWire model: its interface, the baseline, what to train on the DGX Spark |
| [06 The knowledge base](06-kb.md) | Tolerant lookup, scaling from thousands to billions of wires, sources |
| [07 Feasibility](07-feasibility.md) | Evidence, risks, the fail-fast gates, what would invalidate the idea |
| [08 Plan](08-plan.md) | Data, the order of experiments on the DGX Spark, the layout of this repository |

## What was run

| Experiment | Question | Result |
| --- | --- | --- |
| [E1](../../experiments/README.md#e1-the-self-learning-loop-on-a-micro-world) | Does discover-then-train work, and which kind of solution does it need? | Answer only: 60% of traces right, 71% solved. Steps and a twin: 99% right, 99.8% solved. |
| [E2](../../experiments/README.md#e2-traces-on-gsm8k) | Can traces be recovered from real problems (GSM8K, 7,473)? | Answer only: mostly shortcuts. Steps: determined for 73%. 65% of solutions use a number the question does not show in digits. |
| [E3](../../experiments/README.md#e3-kb-lookup) | Does a bounded lookup stay fast as the KB grows? Which words does a tolerant lookup find? | 32 microseconds at 100 thousand and at 5 million wires. Inflected forms: 0% exact, 84% with the two string stages. |
| Checks | Are the circuits and contracts real SOP Lang? | 3,000 micro-world circuits pass soplang-nlu's `validateSyntax`; `schemas/wirevm.sop` and a run load in sopworld; TWires run as sopworld actions. |
