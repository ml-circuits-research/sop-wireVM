[Specifications](../README.md) › DS19 Memory in practice

# Memory in practice: filling, relevance, backtracking, search, time, documents

> **DS19.** Partly built (`tool.drop`, `tool.save`, forks; E1f); the rest proposed.
> **Requirements:** [UR-27](../UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching), [UR-29](../UR.md#ur-29-ingesting-a-large-document-a-book), [UR-09](../UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-13](../UR.md#ur-13-tolerant-kb-lookup) · **Functions:** [FS-08](../FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant), [FS-13](../FS.md#fs-13-working-memory-in-practice), [FS-15](../FS.md#fs-15-ingesting-a-large-document-or-a-book) · **Qualities:** [NFS-02](../NFS.md#nfs-02-a-step-stays-fast-with-more-tools-and-more-working-memory)

## Abstract: the request, in the owner's words

> "In the literature, the nuances of natural language were the main barrier to obtaining a formalisation; small LLMs have problems here too, is that so? Populating WMem from the context and from the KB. Eliminating from WMem the things that are not relevant; backtracking; layers, somehow the way Docker does it. Are the searches in the long-term memory (KB) and in the context also tools?" ([UR-27](../UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching))

> "The ingestion of a large document, of a book: summarising it and keeping it hierarchically." ([UR-29](../UR.md#ur-29-ingesting-a-large-document-a-book))

This page: exactly how working memory is filled from context and from the KB; what happens to irrelevant
wires; how the machine goes back to an earlier state; whether searches are tools; how order in time can be
represented; and how a large document could enter the KB. Built parts are named with their code; the rest is
design, marked as such.

## 1. How WMem is filled

Working memory gets wires in exactly four ways. Every wire records how it came (`vm.origin[id]`).

| When | What enters | Decided by | Code | Origin |
| --- | --- | --- | --- | --- |
| Load | the problem's circuit; one `vm.num` per number word | fixed rule | `VM.load`, the loader in `wirevm/tools/perceive.py` | `problem` |
| Load | every CTXT statement whose type is in force (`vm.bound`, `meaning.prefer`), whole | fixed rule | `VM.load`, `VM.IN_FORCE` | `context` |
| A step | KB wires about one wire of WMem | the model chooses `tool.kb-find about=$w` | `tools/core.py` (`_kb_find`), `kb.py` | the call's id |
| A step | CTXT statements about one wire of WMem | the model chooses `tool.ctx-find about=$w` | `twires._ctx_find` | the call's id |
| A step | wires a TWire computes or an engine derives | the model chooses the call | the TWire's code | the call's id |

**`tool.kb-find about=$w`**, step by step:

1. The words are the string values of wire `w`: for `@w6 syntax.nominal dependent="half" dependent="as" dependent="many" head="clips"`, the words *half, as, many, clips*.
2. For each word in that order, the lookup tries the stages exact, normal form, near spelling, semantic, and
   stops at the first stage that finds labels ([KB](DS06-kb.md#tolerant-lookup)).
3. For each label found, the KB's wires with that label, best rank first.
4. Wires already in WMem are skipped; the lookup stops at k wires (k = 4 by default) or when WMem is full.
5. Each wire enters WMem unchanged, with the call as its origin: `@k.half k.number word="half" value=0.5`.

**`tool.ctx-find about=$w`**, step by step:

1. The words are again the string values of `w`.
2. CTXT is scanned from the most recent wire back. A wire matches if one of its string values is one of the
   words.
3. For a match, its whole statement is taken: all CTXT wires connected to it through references (a sentence
   of an earlier turn, or an earlier answer with the calls and numbers it rests on).
4. Up to k statements, each whole, if there is room.

What goes **into** CTXT is decided by the run time, not the model: after `tool.halt`, the answer and everything it
rests on (`VM.promote`); for a turn that only states something, its circuit (`VM.remember`). Ids get the turn's
name in front (`p1.r2`).

## 2. Irrelevant wires

Within one problem, WMem only grows: nothing removes a wire ([The machine](DS01-machine.md#decisions-taken-and-why)).
Irrelevant wires cost in two ways, and each has its own answer:

| Cost | Size | Answer |
| --- | --- | --- |
| They mislead the model | small so far: half of the micro-world's problems carry an unrelated sentence with a number, and 99.5% are solved (E1) | the model learns to give them low scores; thinking checks catch some misuse |
| They enlarge the menu | quadratic: 40 number wires give 4,720 arithmetic calls (E1e) | not built: the run time sets aside wires no remaining call can use; lookups bring at most k |

Removal by the model (`tool.drop`) exists as a tool module and is kept for a later experiment with a small capacity:
nothing in a solution says when to drop, so it has no training signal yet.

## 3. Going back to an earlier state

Needed, and built: two mechanisms.

| Mechanism | When | How |
| --- | --- | --- |
| A refused call changes nothing | a call fails halfway (an engine error, no room) | `VM.step` keeps the dictionaries before the call and restores them |
| A fork per branch | thinking and discovery try several continuations | `VM.fork` makes an independent copy; each branch goes on in its own copy; a dead branch is simply dropped |

`fork` copies the dictionaries of WMem, origin, proofs and the trace. The wires themselves are **not** copied:
a wire is never changed after it is made, so branches share them. *Measured* (`experiments/e1_toy/fork_cost.py`):

| Wires in WMem | One fork |
| ---: | ---: |
| 50 | 1 µs |
| 500 | 5 µs |
| 5,000 | 48 µs |
| 50,000 | 1.9 ms |

**Layers, as Docker does for file systems?** That is a known pattern: an overlay, or copy-on-write. A branch is
a new layer that holds only its own new wires and points to its parent; a lookup walks down the layers. Python's
`collections.ChainMap` does this for dictionaries; persistent data structures (hash array mapped tries, as in
Clojure) do it with fast lookups at any depth; git does it for files. It fits this machine well because WMem
only grows within a problem: a layer never has to hide a wire of its parent.

**Worth it now? No.** Problems have tens of wires and a fork costs about a microsecond. It becomes worth it at
thousands of wires with many branches (a book in WMem, a wide beam): at 50,000 wires a fork costs 1.9 ms, and a
beam of 6 with 3 branches over 8 steps makes about 150 forks per problem. The change is local to `VM.fork` and
the WMem dictionary, and nothing else depends on how they are stored.

## 4. Searching KB and context: tools, with any algorithm inside

Yes, they are TWires like any other. The contract is fixed: one or more parameters that refer to wires of WMem;
at most k wires brought, each with its origin. Inside, any search algorithm fits:

| Algorithm | Gives | As a TWire |
| --- | --- | --- |
| inverted index by label, ranked (built) | exact and tolerant word lookup | `tool.kb-find` |
| BM25 or TF-IDF ranking | best wires for several words at once, rare words weigh more | a ranking inside `tool.kb-find`, or `tool.kb-search` |
| nearest neighbours over embeddings | wires near in meaning | the semantic stage of `tool.kb-find` |
| graph traversal: breadth-first, bidirectional, shortest path | the relations between two entities, several hops | `tool.kb-follow from=$x rel=$r`, `tool.kb-path a=$x b=$y` |
| spreading activation | wires strongly connected to several wires at once | `tool.kb-around about=$x` |
| best-first or A* over the KB | a chain of facts toward a goal | `tool.kb-path` with a cost |

Two levels of choice: the algorithm ranks candidates inside the tool and returns the top k; the model decides
when to search, with which tool, about which wire, and which of the brought wires to use. Each new search tool
adds rows to the menu and needs training problems in which it matters.

## 5. Order in time

Today the machine has no notion of time. What it has:

| Present | Not present |
| --- | --- |
| the order of the text: ids `w1, w2, …` follow the sentences; the model's features know which sentence a number is in | events as wires, and a relation "before" between them |
| marker words, when the reader keeps them: "then" as a modifier, "after" as a relation marker | tense: the syntax layer keeps the verb and its auxiliary, not a time |
| the micro-world's sequences ("has 9, then loses 4") work because the arithmetic follows the text order | a state that changes: who owns what *after* the third chapter |

A design in wires, not built:

```sop
@e3 meaning.fact concept="sell" agent=$w2 theme=$w5 source=$w1      # an event, tied to its sentence
@e4 meaning.fact concept="lose" agent=$w9 theme=$w10 source=$w8
@o1 event.before a=$e3 b=$e4 basis="text-order"                   # or basis="then", basis="date"
@f1 event.holds fact=$k7 from=$e3 until=$e4                       # a fact true between two events
```

- **Writing** the events and their order: reading rules over the syntax wires (text order by default, changed
  by markers: "then", "after", "before", dates).
- **Reasoning** over them: an engine with temporal rules (what holds at an event; the event calculus is the
  classical formalism; Allen's interval relations for durations).
- **Looking up** by time: `tool.ctx-find` restricted to what holds at a given event.

The hard part, again, is reading: text order is not event order ("Before he left, he had paid").

## 6. A large document: ingestion and a hierarchy

Ingesting a book is a pipeline that writes wires, run once, not a step the model chooses inside a problem. It
uses the same parts:

```text
text ─▶ sections, paragraphs, sentences ─▶ soplang-nlu: a circuit per sentence ─▶ wires with their place
                                                                                 ─▶ summaries per level ─▶ KB of the document
```

Wires of structure, each with a `part-of` reference: `doc.book`, `doc.chapter`, `doc.paragraph`,
`doc.sentence`; each sentence's circuit refers to its `doc.sentence`. Cost, as an estimate: a book of 100,000
words is about 5,000 sentences; at soplang-nlu's median of 654 ms per text that is about 55 minutes on one
thread, less with workers.

**Summaries per level** (from large to small) can be made three ways:

| Way | How | Trust |
| --- | --- | --- |
| Extractive | choose the sentences of a paragraph or chapter that best represent it (centrality, TF-IDF) and point to them | exact: only the text's own sentences |
| Symbolic | rules aggregate the wires of a level: the entities, who did what, counts, the events in order | exact where the reading was right |
| Abstractive | a language model writes a summary of each level, stored as a text wire marked as generated | not verified: kept apart from facts |

The abstractive version is what RAPTOR does for retrieval: it recursively embeds, clusters and summarises chunks
of text into a tree of summaries, and retrieves from that tree at several levels of abstraction
([Sarthi et al., 2024](https://arxiv.org/abs/2401.18059)). Here the tree would be wires, and the symbolic and
extractive levels would carry exact references down to sentences.

**Retrieval top-down**, as TWires: find at the level of chapter summaries (`tool.kb-find` restricted to a level),
then follow `part-of` downward to the paragraphs and sentences (`tool.kb-follow`). WMem then holds a few
summaries and the few sentences that matter, not the book. None of this is built; it is the natural use of the
KB interface and of the tools above. The wires and TWires are proposed in
[Narratives and documents](DS20-narratives-and-documents.md).
