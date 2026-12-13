[Specifications](../README.md) › DS18 Scale and kinds of thinking

# How many tools, how fast, and engines that think step by step

> **DS18.** Analysis; the cost of a step is measured (E1e).
> **Requirements:** [UR-25](../UR.md#ur-25-general-understanding-system-2-rules-or-models-typed-wires-or-plain-text), [UR-26](../UR.md#ur-26-how-many-tools-and-how-fast), [UR-18](../UR.md#ur-18-instructions-that-call-an-engine-prolog-z3), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools) · **Functions:** [FS-10](../FS.md#fs-10-instructions-that-call-an-engine) · **Qualities:** [NFS-02](../NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory), [NFS-15](../NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured)

## Abstract: the request, in the owner's words

> "What would general understanding mean; is it not a reification? Is our system good for System 2? Can it grow with millions of rules, or would we do better with several small models? Does the syntactic formalisation help or get in the way? Would there be another solution, to work only with natural-language text, or does it help that it is typed and well described?" ([UR-25](../UR.md#ur-25-general-understanding-system-2-rules-or-models-typed-wires-or-plain-text))

> "What would be the number of initial tools to reach an intelligence at the level of GPT-2 or GPT-3? Is there any research? The more tools and working memory we have, the slower it gets: is that so?" ([UR-26](../UR.md#ur-26-how-many-tools-and-how-fast))

This page: whether a number of tools leads to the level of GPT-2 or GPT-3; what research says about tools for
kinds of human reasoning; how the cost of a step grows with tools and wires (measured); and how far a strong
engine (Prolog, Z3, sopworld) can carry step-by-step reasoning. Research is cited with links; read the papers
before relying on their numbers.

## 1. How many tools for "GPT-2 or GPT-3 level"?

There is no such number, because tools and those models grow along different axes.

| | GPT-2, GPT-3 | This machine |
| --- | --- | --- |
| What they do | generate text; know a great deal of written language; GPT-3 adapts to a task from examples in its prompt | choose typed steps that code executes |
| Where competence comes from | data and parameters (1.5 billion and 175 billion weights) | the TWires (exact), the KB and engines (exact), the learned choice (per class of problem) |
| What "more" means | more text and weights: broader language | more classes of problems, each with its tools and examples |

Few primitives are enough to compute anything; four arithmetic operations already express every GSM8K
calculation (E2). What limits the machine is not the tool set but two other things: **choosing** the right step
for wording not seen in training, and **knowledge of language and the world** that the choice needs. Both
come from data, not from tools. A fair goal on this machine's axis is: *the number of problem classes solved
reliably, and the cost of adding one*. That cost was measured on the micro-world: 5 to 20 solved examples per
new combination (E1b), none for new rules in an engine (E4).

## 2. Tools for kinds of human reasoning: what research offers

There is no accepted theory that lists the operations of human thought. Three lines of work come close:

| Line | Idea | Relevance |
| --- | --- | --- |
| Cognitive architectures (ACT-R, Soar) | reasoning is a sequence of operators chosen one at a time, on working and long-term memory | the shape of this machine |
| "Cognitive tools" for language models ([Ebouky, Bartezzaghi, Rigotti, 2025](https://arxiv.org/abs/2506.12115)) | a few reasoning operations exposed as tools that a model calls, each executed by the model itself; the paper reports GPT-4.1 on AIME 2024 rising from 32% to 53% pass@1 with them | evidence that modular operations, called one at a time, help; but their tools are run by a large model, not by code |
| Translate, then solve ([Logic-LM, Pan et al., 2023](https://arxiv.org/abs/2305.12295)) | a language model writes the problem in a solver's language; a deterministic solver reasons | evidence for engines as tools; see section 4 |

A proposal for this machine, as families of TWires (each family has many members; none of this is a theory):

| Kind of reasoning | TWire family | State here |
| --- | --- | --- |
| recall | `tool.kb-find`, `tool.ctx-find`, `tool.kb-follow` | first two built |
| compute | arithmetic, then units, rates, percent | built (core and `tool.pct`) |
| deduce | `tool.deduce` over a rule engine | built (sopworld) |
| solve constraints | `tool.solve` over Z3 or a linear solver | not built |
| abduce | an engine's abduction: hypotheses that would explain a fact, marked as hypotheses | not built |
| induce | rules proposed from many solved traces, reviewed, then added to an engine | not built |
| compare, check | `tool.cmp`; the checks of thinking | checks built |
| decompose | a subgoal wire; a sub-run of the machine for it | not built |
| analogy | find a solved problem in CTXT or in a store of traces with a similar circuit, reuse its trace shape | not built |
| backtrack, verify | thinking: variants, checks, vote, abstention | built |

Each family is added the same way: a contract in the schema, code or an engine behind it, a class of problems
that needs it, and a measurement.

## 3. More tools and more wires make a step slower: by how much

Yes. *Measured* (`experiments/e1_toy/scaling.py`, one CPU core): copies of a two-parameter TWire, working
memory with n numbers; the time to build the menu and score it once.

| TWires | 5 numbers | 10 | 20 | 40 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 65 calls, 0.6 ms | 280, 0.7 ms | 1,160, 1.2 ms | 4,720, 3.5 ms |
| 16 | 185, 1.8 ms | 820, 2.3 ms | 3,440, 3.9 ms | 14,080, 10.9 ms |
| 64 | 665, 6.5 ms | 2,980, 8.6 ms | 12,560, 15.7 ms | 51,520, 49.3 ms |
| 256 | 2,585, 26.8 ms | 11,620, 33.1 ms | 49,040, 64.6 ms | 201,280, 235 ms |

The menu has about *(TWires) × (wires)^(parameters)* calls, and the time follows it. A hundred TWires with
two parameters over fifty wires is about a quarter of a million calls per step: too slow for thinking, which
scores many steps. Four remedies, none built yet:

| Remedy | Effect |
| --- | --- |
| **Choose in stages**: the TWire first, then each parameter in turn | 256 TWires and 40 wires: about 256 + 40 + 40 rows instead of 201,280 |
| **Offer only relevant TWires**: a first scoring of TWires by the question's cues, then the top few | the TWire count per step stays small however many exist |
| **Keep working memory relevant**: lookups bring at most k wires; the run time can set aside wires no call can use | the wire count stays small |
| **Move many steps into one call**: an engine applies a thousand rules in one TWire | the menu does not grow with rules |

With these, the cost of a step grows with the size of the stage being chosen, not with the product.

## 4. One strong tool over an engine that reasons step by step

It is feasible, and the machine already has a small instance: `tool.deduce` over sopworld reads the sentences with
rules, chains rules, and returns facts with their proofs (E4). A proof is the step-by-step trace of the
engine's reasoning, kept as data ([Engines](DS09-engines.md)).

Logic-LM measured the same arrangement with large language models as translators: across four logic datasets
(ProofWriter, PrOntoQA, FOLIO, LogicalDeduction) it reports an average gain of 39.2% over the language model
alone and 18.4% over chain-of-thought prompting, and it names the translation of the problem into the solver's
language as the main obstacle ([Pan et al., 2023](https://arxiv.org/abs/2305.12295)).

| What an engine gives | What it does not |
| --- | --- |
| exact deduction, constraint solving, search, with proofs or models | the translation from text to its language: here, reading rules over syntax wires, or the semantic-goal layer |
| as many steps as the problem needs, inside one call | recall by association, analogy, common sense: those need the KB and the learned choice |
| guarantees: a deduced fact follows from its premises | readable steps from every engine: Prolog can give proof trees (with a meta-interpreter), Z3 gives a model or an unsatisfiable core, not a human-like derivation |

So a strong engine tool carries the **formal** part of step-by-step reasoning. The rest of what people call
thinking (what to look up, what is relevant, which approach to try) stays with the learned choice and the
KB. A design that follows from this:

| TWire | Engine | Gives back |
| --- | --- | --- |
| `tool.deduce about=$w` | sopworld or Prolog | derived facts with proofs (built for sopworld) |
| `tool.solve about=$w` | Z3 | the values that satisfy the stated constraints, or that none do and which constraints clash |
| `tool.split goal=$w method=$m` ([DS24](DS24-decomposition.md)) | a planner | a sequence of actions with its preconditions |

Each needs: reading rules from syntax (or semantic) wires into its language, a time budget, at most k results,
and its proof or model kept as wires. The hard part, measured nowhere yet, is the reading rules on real text.
