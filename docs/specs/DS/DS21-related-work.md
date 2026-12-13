[Specifications](../README.md) › DS21 Related work

# Related work to learn from

> **DS21.** Reference.
> **Requirements:** [UR-31](../UR.md#ur-31-related-work-as-a-separate-page), [UR-29](../UR.md#ur-29-ingesting-a-large-document-a-book) · **Functions:** [FS-15](../FS.md#fs-15-ingesting-a-large-document-or-a-book) · **Qualities:** [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "Put in the documentation, as a separate document or page, the examples with RAPTOR and QuALITY, and whatever else we know that is similar." ([UR-31](../UR.md#ur-31-related-work-as-a-separate-page))

This page: published work close to parts of this project, what each did and measured, and which idea could be
taken. Facts marked *checked* were read from the paper's abstract or page on 2026-12-12; the rest is from
memory and must be checked before it is relied on. Read the papers themselves before borrowing numbers.

## 1. Long documents: retrieval and summaries in a tree

| Work | What it does | Reported | Idea for us |
| --- | --- | --- | --- |
| **RAPTOR** ([Sarthi et al., ICLR 2024](https://arxiv.org/abs/2401.18059)) | recursively embeds, clusters and summarises chunks of text into a tree of summaries, bottom up; retrieves from the tree at several levels of abstraction *(checked)* | with GPT-4, +20 points absolute on QuALITY over the previous best *(checked)*; the authors found no discernible effect of hallucinated summaries on question answering *(checked)* | a tree of `summary.point` wires per level; retrieval top-down; our levels can be exact (extract, aggregate) where theirs are generated |
| **GraphRAG** ([Edge et al., 2024](https://arxiv.org/abs/2404.16130)) | a language model builds an entity graph from the corpus, partitions it into a hierarchy of communities, writes a summary per community; a question is answered map-reduce over community summaries *(checked)* | better comprehensiveness and diversity than plain retrieval on global questions over corpora of about a million tokens *(checked)* | entities and their relations as KB wires; communities as summary levels; "global" questions answered from summaries, not from passages |
| **MemGPT** ([Packer et al., 2023](https://arxiv.org/abs/2310.08560)) | virtual context management: like an operating system pages memory, the model moves information between its limited context and external storage through function calls *(checked)* | evaluated on document analysis beyond the context window and on multi-session chat *(checked)* | the same split as WMem / CTXT / KB; their model manages memory itself, which this project defers ([The machine](DS01-machine.md#decisions-taken-and-why)) |

## 2. Benchmarks for long texts and narratives

| Benchmark | What it is | Use for us |
| --- | --- | --- |
| **QuALITY** ([Pang et al., NAACL 2022](https://arxiv.org/abs/2112.08608)) | multiple-choice questions on English passages of about 5,000 tokens on average; questions written by people who read the whole passage; only half answerable by annotators under time pressure, so skimming is not enough *(checked)* | baseline models 55.4%, humans 93.5% *(checked)*: a measure for top-down retrieval and summaries |
| **NarrativeQA** (Kočiský et al., 2018) | free-text questions on books and movie scripts, about 63,000 tokens of input per question on average *(checked, as described in the QuALITY paper)* | questions about whole stories; answers are free text |
| **BookSum** ([Kryściński et al., 2021](https://arxiv.org/abs/2105.08209)) | summaries of novels, plays and stories written by people at three levels of granularity; the authors name long documents, causal and temporal dependencies and rich discourse as the difficulties *(checked)* | reference summaries per level, to compare symbolic summaries against |
| **MATRES** ([Ning, Wu, Roth, ACL 2018](https://github.com/qiangning/MATRES)) | temporal relations between verb events, by their start points, on several axes (main, intention, opinion, hypothesis); 13,577 event pairs in 256 English documents, labelled before, after, equal or vague *(checked)* | a measure for `tool.events` and `event.before` |

## 3. Reasoning with tools and engines

| Work | What it does | Reported | Idea for us |
| --- | --- | --- | --- |
| **Logic-LM** ([Pan et al., 2023](https://arxiv.org/abs/2305.12295)) | a language model translates a problem into a solver's language; a deterministic solver reasons; solver error messages are used to revise the translation *(checked)* | average +39.2% over the model alone, +18.4% over chain-of-thought, on ProofWriter, PrOntoQA, FOLIO, LogicalDeduction; translation named as the main obstacle *(checked)* | the engine TWire; use engine errors as feedback for reading rules |
| **Cognitive tools** ([Ebouky et al., 2025](https://arxiv.org/abs/2506.12115)) | a few reasoning operations exposed as tools, each executed by the model itself, in a tool-calling loop *(checked)* | GPT-4.1 on AIME 2024 from 32% to 53% pass@1 *(checked)* | operations as named, separate steps; a list of reasoning kinds ([Scale](DS18-scale-and-kinds-of-thinking.md#2-tools-for-kinds-of-human-reasoning-what-research-offers)) |
| **FunctionGemma** ([model card](https://ai.google.dev/gemma/docs/functiongemma/model_card)) | a 270-million-weight model for function calling, meant to be fine-tuned per task *(checked)* | — | a candidate student; distillation from a teacher |
| Neural Symbolic Machines, MAPO (Liang et al., 2017, 2018) | programs for a symbolic executor, learned from answers; pseudo-gold programs found by search *(from memory)* | — | the discovery loop of [Self-learning](DS04-self-learning.md) |
| Spurious programs (Pasupat and Liang, 2016) | programs that reach the right answer for the wrong reason; fictitious worlds to filter them *(from memory)* | — | the twin check |
| DreamCoder (Ellis et al., 2021) | new primitives from the compression of solutions *(from memory)* | — | macro TWires |

## 4. Writing text from structured content

| Work | What it does | Idea for us |
| --- | --- | --- |
| **Reiter and Dale, *Building Natural Language Generation Systems*** (Cambridge University Press, 2000) *(checked, as a reference)* | the classical pipeline: what to say, how to organise it, how to phrase each sentence, the words | the stages of `tool.compose` and `tool.realize` ([Narratives](DS20-narratives-and-documents.md#6-composition-from-content-and-instructions)) |
| **SimpleNLG** ([Gatt and Reiter, ENLG 2009](https://aclanthology.org/W09-0613/)) | a realisation engine for English: builds syntactic structures and turns them into text; canned and built parts can be mixed *(checked)* | a realiser for `tool.realize`; or the model for writing one for SOP wires |
| **Re3** ([Yang et al., EMNLP 2022](https://arxiv.org/abs/2210.06774)) | stories over two thousand words: a plan (setting, characters, outline), then drafting from the plan and the story so far, reranking continuations for coherence and relevance, editing for consistency *(checked)* | human judges found more coherent plots (+14 points) and more relevant stories (+20) than direct generation from the same model *(checked)*; the plan as wires, consistency checked against them |

## 5. Already cited elsewhere

Cognitive architectures (ACT-R, Soar), expert iteration, observational-equivalence synthesis, GSM8K, SVAMP and
GSM-Symbolic are in [Feasibility](DS07-feasibility.md#related-work). Small models for tool calling are in
[The model](DS05-model.md#which-student).

## What to take, in short

- **Trees of summaries** work for long documents (RAPTOR, GraphRAG). Ours can be exact where theirs are
  generated, and can point down to the wires they rest on.
- **Translate, then solve** works for logic (Logic-LM); the bottleneck is translation, as for us.
- **Plan, then write, then check against the plan** improves long stories (Re3); with a plan in wires the check
  can be exact.
- **The classical generation pipeline** (Reiter and Dale, SimpleNLG) is the natural shape for text output from
  wires.
- **Benchmarks** to measure against when the corresponding parts exist: QuALITY and NarrativeQA (long texts),
  BookSum (summaries by level), MATRES (event order).
