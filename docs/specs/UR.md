[Specifications](README.md) › User requirements

# User requirements (UR)

What the owner asked for, in the order asked (the last item is a standing instruction, given early and repeated).
Each item keeps the owner's wording: the messages were written in
Romanian and are translated here as closely as English allows; the original request and the brief were longer and
are condensed item by item. Nothing is added to a requirement here: how it is answered is in the
[functional specification](FS.md), the [non-functional specification](NFS.md) and the design specifications
named under each item.

## UR-01 A self-learning problem-solving system

> "Initialise the repository with clear documentation of a self-learning problem-solving system. The system is a library and a virtual machine."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories) | [DS01](DS/DS01-machine.md) |

## UR-02 Natural language formalised by the syntactic analysis of soplang-nlu

> "Analyse soplang-nlu. The system uses the syntactic analysis of soplang-nlu to formalise natural language into SOP Lang wires."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-05](FS.md#fs-05-reading-natural-language-into-wires) | [DS03](DS/DS03-adapter.md), [DS30](DS/DS30-core-and-tools.md) |

## UR-03 Three memories: KB, CTXT, WMem

> "A virtual machine with three memories: KB (long-term memory), CTXT (context) and WMem (working memory)."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories) | [DS01](DS/DS01-machine.md) |

## UR-04 Instructions are TWires

> "The instructions are TWires: SOP Lang wires with attached semantics (code) and with parameters that are references to wires in WMem."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-02](FS.md#fs-02-twires-instructions-that-are-sop-lang-wires) | [DS02](DS/DS02-twires.md), [DS14](DS/DS14-sop-and-the-model.md) |

## UR-05 A model predicts the next TWire

> "A model predicts the next TWire; the machine executes it, and this repeats until a termination TWire."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-04](FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire), [FS-23](FS.md#fs-23-the-next-call-as-the-nearest-legal-vsa-point), [FS-25](FS.md#fs-25-three-architectures-search-step-plan), [FS-27](FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) | [DS01](DS/DS01-machine.md), [DS05](DS/DS05-model.md), [DS10](DS/DS10-thinking.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS16](DS/DS16-why-this-call.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-06 A minimal set of TWires, and the set is extensible

> "Design the minimal set of TWires; the set must be extensible."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-03](FS.md#fs-03-a-minimal-twire-set-that-can-be-extended), [NFS-06](NFS.md#nfs-06-the-twire-set-is-extensible) | [DS02](DS/DS02-twires.md), [DS09](DS/DS09-engines.md), [DS30](DS/DS30-core-and-tools.md) |

## UR-07 Self-learning from problems and solutions

> "Self-learning: given (problem, solution), find the TWire steps, then train a model."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-06](FS.md#fs-06-finding-the-twire-steps-of-a-solved-problem), [FS-07](FS.md#fs-07-training-the-model-on-verified-steps) | [DS04](DS/DS04-self-learning.md), [DS05](DS/DS05-model.md), [DS12](DS/DS12-training.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS32](DS/DS32-three-architectures.md) |

## UR-08 Feasibility, simulations, an experiment for the DGX Spark

> "Deliver a feasibility analysis, simple simulations, an initialised experiment that I can run on a DGX Spark, data sources, algorithms, training pipelines."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide), [NFS-10](NFS.md#nfs-10-runs-on-a-dgx-spark-cpu-first) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md) |

## UR-09 A KB of millions or billions of wires

> "The KB must scale to millions or billions of wires imported from ontologies."

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant), [NFS-01](NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires) | [DS06](DS/DS06-kb.md), [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md), [DS25](../../archive/docs/specs/DS/DS25-knowledge.md) |

## UR-10 Invalidate the idea quickly, propose something feasible

> "Can you quickly invalidate the proposed idea, so that we do not lose time? Can you propose a feasible improvement and initialise the repository?"

*Original request, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide), [NFS-09](NFS.md#nfs-09-fail-fast-validate-small-design-for-large) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md) |

## UR-11 WMem append-only, with provenance

> "WMem is append-only, with provenance; promotion to CTXT is done deterministically by the run time."

*The brief for a coding agent, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-01](FS.md#fs-01-a-virtual-machine-with-three-memories), [NFS-07](NFS.md#nfs-07-everything-in-memory-can-be-traced-to-where-it-came-from) | [DS01](DS/DS01-machine.md) |

## UR-12 No blind search

> "No blind search: typed arguments, deduplication of equivalent results, anti-shortcut checks, bootstrap."

*The brief for a coding agent, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-06](FS.md#fs-06-finding-the-twire-steps-of-a-solved-problem) | [DS04](DS/DS04-self-learning.md) |

## UR-13 Tolerant KB lookup

> "KB lookup is tolerant: hybrid or semantic."

*The brief for a coding agent, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant), [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md), [DS28](../../archive/docs/specs/DS/DS28-meaning.md) |

## UR-14 Validate small, design for large

> "Validate small, design for large: two or three fail-fast gates, a runnable prototype with simulations and a small self-learning experiment."

*The brief for a coding agent, 2026-12-12.*

| Specified by | Designed in |
| --- | --- |
| [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide), [NFS-09](NFS.md#nfs-09-fail-fast-validate-small-design-for-large) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md) |

## UR-15 Discovering combinations; hundreds of tools

> "What does it mean that the model does not compose steps it has not seen together? Is it a real limitation? Can there be a workaround? I said we want a kind of self-learning: can it not discover the combinations at training? Would the system scale if I had hundreds of tools: logical syllogisms, induction, abduction, deduction? Can it learn to solve combinations of problems?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-10](FS.md#fs-10-instructions-that-call-an-engine), [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination), [NFS-05](NFS.md#nfs-05-hundreds-of-examples-for-a-new-tool-not-tens-of-thousands) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS09](DS/DS09-engines.md), [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md), [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md), [DS23](../../archive/docs/specs/DS/DS23-step-datasets.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md), [DS29](DS/DS29-teaching-a-twire.md) |

## UR-16 A small, fast, efficient model; not necessarily an LLM

> "Do you see a kind of LLM that can be made this way: small, fast, efficient, to solve known problems? Must our student be an LLM? Can it not be something smaller? Is this what you say is the most feasible?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-07](FS.md#fs-07-training-the-model-on-verified-steps), [NFS-03](NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time) | [DS05](DS/DS05-model.md), [DS12](DS/DS12-training.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS32](DS/DS32-three-architectures.md) |

## UR-17 Choosing the parameters of a call without an LLM

> "Without an LLM, how is the decision made about which parameters must be given to a TWire call?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-04](FS.md#fs-04-the-loop-predict-the-next-twire-execute-it-repeat-until-a-termination-twire), [NFS-03](NFS.md#nfs-03-a-small-fast-efficient-model-no-llm-at-run-time) | [DS01](DS/DS01-machine.md), [DS05](DS/DS05-model.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS16](DS/DS16-why-this-call.md), [DS32](DS/DS32-three-architectures.md) |

## UR-18 Instructions that call an engine: Prolog, Z3

> "If I have many rules and complexity, can I have instructions that call, say, Prolog or another engine? Would it be feasible? Do you see the possibility of creating a very powerful tool that uses an optimised engine such as Prolog or Z3?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-10](FS.md#fs-10-instructions-that-call-an-engine), [NFS-06](NFS.md#nfs-06-the-twire-set-is-extensible) | [DS02](DS/DS02-twires.md), [DS09](DS/DS09-engines.md), [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) |

## UR-19 Thinking: looking for variants, verifying, consolidating

> "Sometimes the solutions do not come out at the first try: you have to think, to look for variants. Will our system be able to do this? Commit the method or methods to verify and to consolidate how it can do this."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-11](FS.md#fs-11-thinking-when-the-first-try-is-not-enough), [FS-25](FS.md#fs-25-three-architectures-search-step-plan), [NFS-08](NFS.md#nfs-08-reliability-does-not-drop-on-long-problems) | [DS10](DS/DS10-thinking.md), [DS17](DS/DS17-why-it-works.md), [DS24](../../archive/docs/specs/DS/DS24-decomposition.md), [DS30](DS/DS30-core-and-tools.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md) |

## UR-20 Context: rules, information, preferences

> "Is the relation with the memory of the context clear, and with the different rules, information or preferences expressed in the context? (Such information can also exist in the KB.)"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-12](FS.md#fs-12-context-what-was-said-and-what-is-in-force) | [DS11](DS/DS11-context.md) |

## UR-21 Training and operation explained for programmers

> "Is the training and the operation explained well? The audience is programmers, not ML researchers. Write these things in separate pages, and explain them to me too. Is it a kind of SOP Lang modality, or how?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen), [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-22 In SOP Lang terms: wire types, wire ids, typed keys, values

> "I did not quite understand. SOP Lang has wire types, wire ids, typed keys and values. Say in these terms how they get into the model and how they are decoded. The tool wires have an associated schema that describes what wires they receive. Is this your understanding too?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen), [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-23 The why and the basis of a decision, without metaphors

> "I did not understand how it is contextual: is it based on WMem? And honestly I still have not understood how you get the wire out of the prediction. Also, how was the size of the model chosen? I would prefer that you try the explanation once more, as an engineer, without skipping steps. The eternal question is 'why' and 'how, on what basis'. Leave the kitchen metaphors; we can speak in terms of architecture and components."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-21](FS.md#fs-21-saying-why-a-call-was-chosen), [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-24 Why it works, and how far it generalises

> "And how much can this generalise, why does it work? Does it really work? Can it be argued from first principles? How does it learn to predict valid steps? Why?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [NFS-15](NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS17](DS/DS17-why-it-works.md), [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md) |

## UR-25 General understanding, System 2, rules or models, typed wires or plain text

> "What would general understanding mean; is it not a reification? Is our system good for System 2? Can it grow with millions of rules, or would we do better with several small models? Does the syntactic formalisation help or get in the way? Would there be another solution, to work only with natural-language text, or does it help that it is typed and well described?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [NFS-15](NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS17](DS/DS17-why-it-works.md), [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md) |

## UR-26 How many tools, and how fast

> "What would be the number of initial tools to reach an intelligence at the level of GPT-2 or GPT-3? Is there any research? The more tools and working memory we have, the slower it gets: is that so?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [NFS-02](NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory) | [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md), [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md) |

## UR-27 Working memory in practice: filling, removing, going back, searching

> "In the literature, the nuances of natural language were the main barrier to obtaining a formalisation; small LLMs have problems here too, is that so? Populating WMem from the context and from the KB. Eliminating from WMem the things that are not relevant; backtracking; layers, somehow the way Docker does it. Are the searches in the long-term memory (KB) and in the context also tools?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-08](FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant), [FS-13](FS.md#fs-13-working-memory-in-practice), [NFS-02](NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory), [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS18](../../archive/docs/specs/DS/DS18-scale-and-kinds-of-thinking.md), [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md), [DS28](../../archive/docs/specs/DS/DS28-meaning.md) |

## UR-28 Sequences of facts in time

> "The sequences of facts in time. Put in the proposal a tool that creates wires which can represent the order explicitly."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-14](FS.md#fs-14-the-order-of-facts-in-time) | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) |

## UR-29 Ingesting a large document, a book

> "The ingestion of a large document, of a book: summarising it and keeping it hierarchically."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-15](FS.md#fs-15-ingesting-a-large-document-or-a-book) | [DS19](../../archive/docs/specs/DS/DS19-memory-in-practice.md), [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-30 Summaries, stories, text out of WMem, the structure of documents

> "Put in the proposal a tool for summarising; a wire that composes stories; the capacity to take text out of WMem; the structure of documents, with special collection wires (document, title, chapter, chapter title, paragraphs, etc.)."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-16](FS.md#fs-16-summaries-stories-text-out-of-memory-the-structure-of-documents) | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md) |

## UR-31 Related work, as a separate page

> "Put in the documentation, as a separate document or page, the examples with RAPTOR and QuALITY, and whatever else we know that is similar."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-32 Writing a book or an article; we complement the LLMs

> "But if I asked it to write a book, or an article with a certain structure, could we train the system to do this? I think I tend to ask for magic tools, but I believe things must be combined more granularly. We do not want to beat the LLMs; we complement them. At writing, it should be disciplined about plan, structure, grounding. The fluency can be done by LLMs."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-16](FS.md#fs-16-summaries-stories-text-out-of-memory-the-structure-of-documents), [NFS-14](NFS.md#nfs-14-reuse-what-exists-complement-the-llms) | [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) |

## UR-33 Training on as many types of tasks as possible, and on their combination

> "In general, insist on describing clearly how we do the training on as many types of tasks as possible, and for combining them. The LLMs are allowed to help, but ideally, where it is possible, the labelling is done symbolically, by searches, on CPU."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination), [FS-24](FS.md#fs-24-one-shared-verified-dataset), [NFS-04](NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu) | [DS04](DS/DS04-self-learning.md), [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md), [DS23](../../archive/docs/specs/DS/DS23-step-datasets.md), [DS29](DS/DS29-teaching-a-twire.md), [DS32](DS/DS32-three-architectures.md) |

## UR-34 Datasets of step-by-step thinking

> "Where we find datasets of step-by-step thinking that could be translated into tools: it would be ideal to have as many of them as possible."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-20](FS.md#fs-20-training-on-many-types-of-tasks-and-on-their-combination) | [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md), [DS23](../../archive/docs/specs/DS/DS23-step-datasets.md) |

## UR-35 Hierarchical decomposition into subproblems, from the beginning

> "Our model is vulnerable to a drop in reliability if the problem is very long. Could we have a set of instructions whose purpose is to learn the hierarchical decomposition into subproblems? Do you see a strategy that we should apply from the beginning? Is this breaking into tasks a general skill, or is it too dependent on the tools and on the pattern of the problem?"

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [FS-17](FS.md#fs-17-hierarchical-decomposition-into-subproblems), [NFS-08](NFS.md#nfs-08-reliability-does-not-drop-on-long-problems) | [DS10](DS/DS10-thinking.md), [DS17](DS/DS17-why-it-works.md), [DS24](../../archive/docs/specs/DS/DS24-decomposition.md) |

## UR-36 Tools that isolate subproblems, and the initial WMem of each

> "About decomposition: intuitively, it seems to me that some special tools would be good, which isolate the subproblems and give them to execution threads; but in each domain their use will have to be trained, and so will the way of gathering the initial WMem (working memory) context as well as possible. Am I wrong?"

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-17](FS.md#fs-17-hierarchical-decomposition-into-subproblems) | [DS24](../../archive/docs/specs/DS/DS24-decomposition.md) |

## UR-37 The KB, analysed in depth

> "I think the KB is analysed superficially: the efficiency, the structure of the circuits that involve more complex knowledge, the automation, without LLMs, of the import of knowledge from ontologies and other public sources. Can we use technologies and data from the semantic web that quickly bring us consistent, annotated data?"

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms), [NFS-01](NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires) | [DS06](DS/DS06-kb.md), [DS25](../../archive/docs/specs/DS/DS25-knowledge.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) |

## UR-38 Import tools that are natural and simple to use

> "Have we designed the tools that make these imports natural, simple to do? And sop-knowledge-worlds: do you think it contains useful data? It seemed rather empty; how much real data does it have?"

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms) | [DS25](../../archive/docs/specs/DS/DS25-knowledge.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) |

## UR-39 What would prevent an iteration of implementation

> "What would prevent an iteration of implementation?"

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md) |

## UR-40 Take what is useful from goal-to-tool; everything in main

> "From goal-to-tool I would take what is useful, and I would mark it obsolete. Give up the branch and put everything in main, including the import tools and the verification tools. Do not start the implementation; only take from goal-to-tool what you think can be taken over as tools for us, import scripts and so on: what could become useful."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-09](FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms), [NFS-13](NFS.md#nfs-13-measured-reproducible-committed), [NFS-14](NFS.md#nfs-14-reuse-what-exists-complement-the-llms) | [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS20](../../archive/docs/specs/DS/DS20-narratives-and-documents.md), [DS25](../../archive/docs/specs/DS/DS25-knowledge.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md), [DS27](../../archive/docs/specs/DS/DS27-from-goal-to-tool.md) |

## UR-41 More semantics in memory: pronouns, linking words, goals

> "In goal-to-tool I tried, and I think I failed, to make the semantic-goal formalisation executable. We are trying to do this directly from the syntax formalisation. The aim would be to reduce the ambiguity of natural language further. A problem that we could still have is that we do not have the resolution of pronouns and of the linking words between sentences. The question is whether, in the syntax formalisation and in the examples, we keep enough information for the system to learn by itself to make these links. It seems useful to have tool wires that link the pronouns and the linking words, that rewrite WMem towards wires with a schema like that of knowledge, a schema of preference and schemas to express goals, maybe even towards semantic-goal, so that we eliminate the less informative syntax wires from which we start; but it should happen naturally, step by step. Now the focus is on how we can help the virtual machine bring into memory more semantics and more clarity about goals, with the relations between the parts clearer and more complete. We will no longer measure the performance of this phase individually, because it is difficult and expensive. Maybe a core of the use of these aspects will exist in the base training, perhaps so that we can answer questions about a text: what something refers to, what the reference is, what the goal is."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-18](FS.md#fs-18-more-semantics-in-memory-step-by-step), [NFS-11](NFS.md#nfs-11-robust-to-the-nuances-of-natural-language) | [DS06](DS/DS06-kb.md), [DS28](../../archive/docs/specs/DS/DS28-meaning.md) |

## UR-42 The experiments to do at the beginning, where there are several choices

> "Do one more review; fix in the plan and in the documentation what seems evidently wrong; mark clearly which experiments must be done at the beginning, to decide better where there are several choices."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-22](FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) | [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS08](../../archive/docs/specs/DS/DS08-plan.md), [DS26](../../archive/docs/specs/DS/DS26-blockers.md) |

## UR-43 Quality training data, cheap and fast, on CPU; a skill for teaching tools

> "My main worry now is the quality of the training data, and finding cheap and fast ways to produce it on CPU, with as little need as possible for LLMs used through APIs or run locally. Ideally we have some skills that call tools, and when we need to teach the system to use tools, we have a coding agent that uses the skill, designs the data, fine-tunes the existing model, and adds verified examples to the benchmark. So, something as automated as possible, cheap to run, because we have templates and a well-established method, so that from a few examples generated by the coding agent for a tool, it knows how to generate the rest of the data quickly, and a new tool needs hundreds of examples, let us say, not tens of thousands."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-19](FS.md#fs-19-teaching-the-system-to-use-a-new-tool), [FS-24](FS.md#fs-24-one-shared-verified-dataset), [NFS-04](NFS.md#nfs-04-training-data-of-quality-cheap-and-fast-on-cpu), [NFS-05](NFS.md#nfs-05-hundreds-of-examples-for-a-new-tool-not-tens-of-thousands) | [DS04](DS/DS04-self-learning.md), [DS07](../../archive/docs/specs/DS/DS07-feasibility.md), [DS22](../../archive/docs/specs/DS/DS22-training-across-tasks.md), [DS29](DS/DS29-teaching-a-twire.md), [DS32](DS/DS32-three-architectures.md) |

## UR-44 The documentation on the GAMP model

> "I want a review and a refactoring of the documentation and of the proposals on the GAMP model: in docs, a folder specs; in its root FS.md, NFS.md, UR.md (user requirements), and a folder DS (design specifications) where you move the current content; give each a number, DS01-short-title.md, and link them to the functional, non-functional and user requirements. Take care to keep, especially in the DSs, my way of speaking; where it was not rigorous enough, use it in the abstract and make the link. The same for the three documents: the title of each item and its short description must be as close as possible to how I asked. Everything in English."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-45 The syntactic analysis comes from outside

> "Do it to the end. Make the syntactic analysis of the text come from outside, from the soplang-nlu library."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-05](FS.md#fs-05-reading-natural-language-into-wires), [FS-26](FS.md#fs-26-text-to-text-data-read-by-soplang-nlu), [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS03](DS/DS03-adapter.md), [DS05](DS/DS05-model.md), [DS30](DS/DS30-core-and-tools.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-46 All the processing code stays in tools; nothing hardcoded

> "Enforce that all the processing code stays in tools, apart from the logic of backtracking and of managing the VM and the querying of the trained model, so that we do not somehow hardcode the logic of solving requests: everything must come from the solving knowledge in the model and from very generic code."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [FS-23](FS.md#fs-23-the-next-call-as-the-nearest-legal-vsa-point), [FS-28](FS.md#fs-28-the-core-and-the-tools), [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS02](DS/DS02-twires.md), [DS05](DS/DS05-model.md), [DS30](DS/DS30-core-and-tools.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md) |

## UR-47 Everything coherent

> "Is everything completely coherent, or is one more iteration needed? See that everything is coherent. Resolve all the incoherences."

*Follow-up, 2026-12-13.*

| Specified by | Designed in |
| --- | --- |
| [NFS-12](NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model) | [DS12](DS/DS12-training.md), [DS13](../../archive/docs/specs/DS/DS13-solving.md), [DS14](DS/DS14-sop-and-the-model.md), [DS15](DS/DS15-model-in-sop-terms.md), [DS16](DS/DS16-why-this-call.md), [DS21](../../archive/docs/specs/DS/DS21-related-work.md) |

## UR-48 Everything as the prediction of the next VSA point, as the first experiment

> "Our wires and even our circuits can easily be translated into VSA points. We could simplify the whole system and do everything as the prediction of the next VSA point. The syntactic analysis helps us. We generate tool-call plans with LLMs; the plans are then turned into VSA points. Do we have any chance to learn how this passage is made, that is next wire or next circuit plan and that is all, so as to simplify the architecture? We should perhaps try this as the first experiment; the other architecture seems to me to have become rather complex."

*Follow-up, 2026-12-13 and 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-23](FS.md#fs-23-the-next-call-as-the-nearest-legal-vsa-point), [FS-25](FS.md#fs-25-three-architectures-search-step-plan), [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS05](DS/DS05-model.md), [DS10](DS/DS10-thinking.md), [DS30](DS/DS30-core-and-tools.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md) |

## UR-49 No rules and no hardcoding; three architectures compared on diverse, reusable data

> "Take out any rules and hardcoding and compare the three architectures. In my mind we have: 1. a rather complex architecture of next-wire prediction with backtracking, 2. next-wire prediction with VSA, 3. next-circuit prediction (more wires at once) with VSA. I would prefer that the initial training and testing have more diverse tools and, in general, kinds of wires. Are you starting to have a discipline in managing the training data? Can they be reused for the three architectures?"

*Follow-up, 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-24](FS.md#fs-24-one-shared-verified-dataset), [FS-25](FS.md#fs-25-three-architectures-search-step-plan), [NFS-16](NFS.md#nfs-16-no-logic-for-solving-a-request-in-the-core-very-generic-code) | [DS05](DS/DS05-model.md), [DS10](DS/DS10-thinking.md), [DS30](DS/DS30-core-and-tools.md), [DS31](DS/DS31-vsa-points.md), [DS32](DS/DS32-three-architectures.md) |

## UR-50 Text out, as a pure LLM: syntax wires in, syntax wires out, beside the tool wires

> "I would train the system to also produce only text, like a pure LLM, so not only planning: practically, syntax wires go in and syntax wires come out, besides the tool wires. Do you see a problem? You can use soplang-nlu to generate the test data from text to text; prepare the specifications and the infrastructure, we will move to my DGX Spark machine. Do you see a limit? From syntax wires back to text one can go easily, even if it will not be as elegant as an LLM. How do you estimate?"

*Follow-up, 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-26](FS.md#fs-26-text-to-text-data-read-by-soplang-nlu), [FS-27](FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) | [DS31](DS/DS31-vsa-points.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-51 A small assistant: general simple talk from a base model, the domain from tools, in a browser

> "Is everything committed; if I start a session there, will it know what it has to do? How big must the dataset be to reach the level of GPT-2 or GPT-3, an estimate? The idea would be that for text, simple talk, I have something decent; for solving specific problems I have the tools. So do not start from TinyStories: take a dataset of general talk, common sense, to have a base, and then train it (a kind of fine-tuning on using tools in a certain domain). The aim is to be able to make, for example, a small assistant on a web page or in a game. It will be limited but far above a classic chatbot, somewhere in the middle. How big will the models be, can they run in a browser?"

*Follow-up, 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-26](FS.md#fs-26-text-to-text-data-read-by-soplang-nlu), [FS-27](FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) | [DS31](DS/DS31-vsa-points.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-52 Language first, then tools on the same model; a 25M model; estimates per strategy

> "I would like a small model that can run in the browser, 25M would be ideal. Which of the 3 strategies do you think we should start with first, could we do all 3? We will have two models, one that predicts and one that makes text from wires, you say. Cannot the one that predicts wires from text be small, I also have the schemas, can they not help? I would change the plan, so that first we make language models that hold some conversations, and then on the same model we put the calling of tools, given that for us the tools are wires. Are there no chances that a small model on wires is better than one on texts? Our models will not hold tokens or strings, at least the VSA ones will hold VSA vectors, is that not so? The search-based strategy is more complicated. Why do you not make me the estimates per each strategy, something seems off in what you say."

*Follow-up, 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-27](FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) | [DS31](DS/DS31-vsa-points.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-53 Where a word gets its meaning; keeping fluency when fine-tuning on tools

> "Rename that CLAUDE.md and call it START-GUIDE.md, so that I know how to start the session. I want to analyse this: a random vector says nothing about meaning (cat is no nearer to dog than to tax); it can be solved by binding the word to its kinds, taken from the knowledge base. I did not understand whether this is a real problem, why it does not learn from use when it is trained, what exactly you want to do. If on these general-talk models I do fine-tuning on tool use, do I not risk that it loses its fluency in talking? Can I do something?"

*Follow-up, 2026-12-14.*

| Specified by | Designed in |
| --- | --- |
| [FS-27](FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) | [DS31](DS/DS31-vsa-points.md), [DS33](../../archive/docs/specs/DS/DS33-text-out.md) |

## UR-54 The answers go into the documentation; commit and push

> "Yes, the questions are justified, so they must get into the documentation. Commit and push the experiments and the constructions based on the discussion, so that we have a generic and powerful system."

*Follow-up.*

| Specified by | Designed in |
| --- | --- |
| [NFS-13](NFS.md#nfs-13-measured-reproducible-committed) | [DS08](../../archive/docs/specs/DS/DS08-plan.md) |

## UR-55 Chat through points

> "scopul principal e sa invete sa planifice si sa apeleze tooluri, dar intai trebuie sa fie plauzibil ca un chatbot de primeste fire SOP Lang syntax, le face puncte VSA, preice alte pouncte VSA , le decodeaza in circuite si apoi in text."

*Follow-up, 2026-12-14.* Compare wireVSS, circuitVSS and searchVSS with a shared decodeNL.
Check typed keys, references, vector dimension and recovery. Keep formalized data in modular CSVs
of up to 1,000 lines. Keep raw data external and distribute milestone models in compact archives.

| Specified by | Designed in |
| --- | --- |
| [FS-29](FS.md#fs-29-dialogue-through-vsa-points) | [DS34](../../archive/docs/specs/DS/DS34-chat.md), [DS35](../../archive/docs/specs/DS/DS35-assistant.md) |

*Follow-up, 2026-12-14.* Evaluate meaning and compliance. Accept changes in punctuation and word
order if the meaning and the requested format survive. Locate the stage responsible for a failure.
Compare memorization on training turns with transfer to unseen requests.

## UR-56 Dialogue through tools

> "as prefera s anu el gernam cu LLM-uri ci a fie un fel de invatare din exemple."
>
> "saicnepem sa pregatim datele si sa antrenam modele de dialog pe tooluri, nu va conversa liber despr eorcei, dar sa fie un chatbot foarte bun si elegant"
>
> "ok, pare rezonabil acest dialog.turn, cu informatiie legate de provenienta, secnenta de ordine, sa nu mai existe confuzii majore. dar e suficient, ajugna la un dialog de chat, dar daca am text mai lung cu diferite afirmatii,cu cunoastere sau dialog despre dialog?"

*2026-12-15.* Prioritize executable, grounded dialogue. Keep the browser demo
frozen after E29. Close free generation at E36 stage 12. See [FS-30](FS.md#fs-30-dialogue-planning)
and [DS36](../../archive/docs/specs/DS/DS36-dialogue.md).

*Interface decision, 2026-12-15.*

> "dece nu facem o staregie separata sa zicem toolVSS"
> "vrem un inlocuitor practic, nu?"

Expose toolVSS as a peer to wireVSS. Internal planning methods belong in
technical experiment notes and implementation code only.
