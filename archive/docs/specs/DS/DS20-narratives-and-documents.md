[Specifications](../README.md) › DS20 Narratives and documents

# Proposal: stories, symbolic summaries, composition and text output

> **DS20.** Proposed; the contracts are accepted by the SOP Lang engine.
> **Requirements:** [UR-28](../UR.md#ur-28-sequences-of-facts-in-time), [UR-30](../UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents), [UR-32](../UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms), [UR-29](../UR.md#ur-29-ingesting-a-large-document-a-book) · **Functions:** [FS-14](../FS.md#fs-14-the-order-of-facts-in-time), [FS-15](../FS.md#fs-15-ingesting-a-large-document-or-a-book), [FS-16](../FS.md#fs-16-summaries-stories-text-out-of-memory-the-structure-of-documents) · **Qualities:** [NFS-14](../NFS.md#nfs-14-reuse-what-exists-complement-the-llms)

## Abstract: the request, in the owner's words

> "The sequences of facts in time. Put in the proposal a tool that creates wires which can represent the order explicitly." ([UR-28](../UR.md#ur-28-sequences-of-facts-in-time))

> "Put in the proposal a tool for summarising; a wire that composes stories; the capacity to take text out of WMem; the structure of documents, with special collection wires (document, title, chapter, chapter title, paragraphs, etc.)." ([UR-30](../UR.md#ur-30-summaries-stories-text-out-of-wmem-the-structure-of-documents))

> "But if I asked it to write a book, or an article with a certain structure, could we train the system to do this? I think I tend to ask for magic tools, but I believe things must be combined more granularly. We do not want to beat the LLMs; we complement them. At writing, it should be disciplined about plan, structure, grounding. The fluency can be done by LLMs." ([UR-32](../UR.md#ur-32-writing-a-book-or-an-article-we-complement-the-llms))

**Status: proposed, not built.** The contracts exist as SOP Lang schema, `schemas/proposed/narrative.sop`, and
an example run under them is accepted by sopworld (`schemas/proposed/narrative-example.sop`,
`tools/check-schemas.mjs`, tested). No TWire of this page has code yet.

This page: the wires and TWires that would let the machine read a story as events in order, summarise it
symbolically at several levels, compose a new text from content and instructions, and give text back.
Related work to learn from: [Related work](DS21-related-work.md).

**What is reused.** The SOP Lang library already composes, summarises and realises text from knowledge
(`std.compose`, `summarize`, `realise`, after Reiter and Dale; every sentence cites its wire), and the knowledge
worlds hold document genres with their parts (`k.genres`) and story elements (`k.story`). So `tool.summarize`,
`tool.compose` and `tool.realize` are engine TWires over the library, in the pattern of `tool.deduce`; the kinds of a
`doc.spec` are the genres of `k.genres`; an event is a `meaning.fact` wire of [Meaning in memory](DS28-meaning.md).
What this design adds is the machine side: the document tree as wires in memory, the order of events, the
contracts of the calls, and what is checked.

## Why these are needed

| Today | Missing |
| --- | --- |
| an answer is a number, a head word or one fact wire | a text as an answer, and its structure |
| WMem keeps text order through ids, nothing more | events, their order, and states that change over time |
| summaries were only discussed ([Memory in practice](DS19-memory-in-practice.md#6-a-large-document-ingestion-and-a-hierarchy)) | wires for them, and a TWire that writes them |

## 1. One set of document wires, for reading in and for writing out

A document is a tree of `doc.*` wires. Every part refers to its parent (`part=`) and has its place among its
siblings (`position=`). The same types serve a book being ingested and a text being composed.

| Type | Holds |
| --- | --- |
| `doc.document` | `title`, `language` |
| `doc.chapter`, `doc.section` | `title`, `part`, `position` |
| `doc.paragraph`, `doc.list`, `doc.item` | `part`, `position` (an item may hold `text`) |
| `doc.sentence` | read in: `circuit=` its syntax circuit. Written out: `says=` its content, then `text` once realised |

```sop
@out doc.document title="Summary"
@out.c1 doc.chapter part=$out position=1 title="The market"
@out.c1.p1 doc.paragraph part=$out.c1 position=1
@out.c1.p1.s1 doc.sentence part=$out.c1.p1 position=1 says=$p1 text="Natalia sold 48 clips, then bought a book."
```

Order among siblings is explicit (`position`), so a document is never a bag of wires.

## 2. Instructions are wires too: `doc.spec`

Style, length and structure are not free arguments: the model still only points at wires. A `doc.spec` holds
them, and can come from the user's request (through the semantic-goal layer), from CTXT (a preference in force)
or from the KB (a house style):

```sop
@spec doc.spec kind=summary audience="a child" tense=past person=third words=20 parts=1 language="en"
```

Its keys: `kind` (story, summary, report, answer), `audience`, `tone`, `person`, `tense`, `words`, `parts`,
`outline` (a `doc.*` tree to follow), `language`.

## 3. Events and their order

```sop
@e1 meaning.fact concept="sell" agent=$w2 theme=$w3 source=$w1
@e2 meaning.fact concept="buy" agent=$w5 theme=$w6 source=$w4
@o1 event.before a=$e1 b=$e2 basis=marker marker="then"
@tl event.timeline of=$w2 event=$e1 event=$e2
@h1 event.holds fact=$k7 from=$e1 until=$e2
```

| Wire | Meaning |
| --- | --- |
| an event | something happened. **Not a type of this design:** a `meaning.fact` wire of [Meaning in memory](DS28-meaning.md) (concept, agent, theme, location, time, the clause it was read from) |
| `event.before` | one event starts before another, with the reason: `text-order`, `marker` ("then", "after"), `date`, `rule` |
| `event.holds` | a state (a fact wire) is true from one event until another |
| `event.timeline` | the events of one participant, in order (a key that repeats: `many=true`) |

Order is explicit and has a basis, so it can be checked and corrected: a `marker` overrides `text-order` ("Before
he left, he had paid" puts paying first).

## 4. The proposed TWires

| TWire | Parameters | Writes into WMem | Implementation, first version |
| --- | --- | --- | --- |
| `tool.events about=$part` | a sentence, paragraph or chapter | a `meaning.fact` per clause (as `tool.fact` writes it), `event.before` between them | reading rules in sopworld over syntax wires; text order by default, markers and dates override |
| `tool.timeline of=$who` | a nominal | `event.timeline` of that participant's events, ordered | a rule: events whose agent or object refers to the same entity, sorted by `event.before` |
| `tool.at event=$e` | an event | the facts that hold at it | event-calculus rules in sopworld over `event.holds` |
| `tool.summarize about=$part spec=$spec` | a document part, a spec | `summary.point` wires that extract or aggregate | see section 5 |
| `tool.compose content=$c spec=$spec` | content wires, a spec | a `doc.*` tree whose sentences `say=` their content; no text yet | see section 6 |
| `tool.realize doc=$d` | a document | `text` on each `doc.sentence` | see section 7 |

Each follows the rules of every TWire: references only, bounded output, a refused call changes nothing.

## 5. Symbolic summaries

A summary point says something about a part and **refers to what it rests on**:

```sop
@p1 summary.point about=$chapter3 kind=aggregate rests=$e4 rests=$e7 rests=$e9 weight=0.8
```

| `kind` | Made by | Exact? |
| --- | --- | --- |
| `extract` | choosing the sentences of the part that best represent it: centrality in the graph of shared entities, TF-IDF | yes: the text's own sentences |
| `aggregate` | rules over events: the participants that occur most, the chain of events of the main participant, the states at the end of the part, counts | where the reading was right |
| `generated` | a language model's text for the part, kept apart, marked as generated | no |

Applied level by level (paragraphs, then chapters, then the book), the points form a tree: the large picture
on top, each point pointing down to the points and events below it. A question is answered top-down:
`tool.summarize` or `tool.kb-find` at chapter level, then down along `rests` and `part`.

## 6. Composition from content and instructions

`tool.compose` follows the classical pipeline of natural-language generation (Reiter and Dale; see
[Related work](DS21-related-work.md#4-writing-text-from-structured-content)):

| Stage | What it decides | Here |
| --- | --- | --- |
| content selection | what to say | the content wires passed in, plus what lookups bring (the model decides the lookups) |
| document planning | the order and grouping: chapters, paragraphs | from `spec.kind`, `spec.parts`, `spec.outline`; events in `event.before` order for a story |
| microplanning | sentences: which facts share one, how entities are referred to ("Natalia", then "she") | rules |
| realisation | the words | `tool.realize`, section 7 |

For a story from scratch, the content comes first: a plan of characters, places and events as wires (from the
KB, the context, or the user), then composition. The plan is checkable: every sentence says which wire it
expresses.

## 7. Text output

`tool.realize doc=$d` gives every `doc.sentence` its `text`, then the document can be printed by walking the tree
in `position` order. Two ways, and both can exist:

| Way | How | Trust |
| --- | --- | --- |
| Templates and grammar | per wire type, a sentence pattern; a realiser for agreement, tense and word order (SimpleNLG does this for English) | exact: the text says what the wire says |
| A small language model | rewrites the template sentence in the spec's style | the text may drift from the wire; mark it, check it by reading it back with soplang-nlu and comparing |

The second is where "style" lives. The check by reading back is the same idea as everywhere in this project:
what is produced is verified against the wires it should express.

## 8. Writing a book or an article: granular, disciplined, trainable

**The position.** The aim is not to beat language models at writing. It is to complement them: the machine
keeps the **plan, the structure and the grounding** (every sentence rests on a wire, the structure follows the
spec, nothing contradicts the KB), and a language model may give the **fluency**, inside that frame and checked
against it. A single "write a book" tool would be exactly the kind of opaque step this design avoids; writing
is a sequence of small, checkable decisions.

**The steps of an article with a given structure:**

| # | Step | Made by | Checked by |
| --- | --- | --- | --- |
| 1 | the request becomes a `doc.spec` (kind, audience, length, outline) | meaning steps (`tool.ask`, [DS28](DS28-meaning.md)), or a form | the spec's schema |
| 2 | material is gathered: facts, events, claims | `tool.kb-find`, `tool.ctx-find`, engines; the model chooses | provenance of every wire |
| 3 | material is selected under the length | the learned choice, among scored candidates | length budget |
| 4 | the outline: material grouped into sections | the spec's outline, or grouping by shared entities and topics (rules); the model chooses among groupings | every section has material; every chosen wire is placed once |
| 5 | order inside a section: chronological (`event.before`) or argumentative (claim, support, example) | rules; the model chooses the order type | no `event.before` is broken |
| 6 | paragraphs: a main point and its supporting wires | rules for grouping; the model chooses the main point | each support rests on a wire |
| 7 | sentences: which facts share one; how an entity is named the second time | microplanning rules | every fact is said exactly once |
| 8 | words | templates and a realiser; a language model for style | read back with soplang-nlu and compared with the wires |
| 9 | revision | thinking: variants on forks of the machine; the failing ones are dropped | all the checks above |

A book is the same, recursively: book, chapters, scenes, paragraphs, with the plan (characters, places, events,
their order) kept as wires and checked at every level.

**Where the training signal comes from.** A text has no single right answer, so the loop of arithmetic
(discover the steps that reach the answer) needs another source. Existing documents provide it, **read
backwards**:

1. Read a well-written document of the wanted kind into wires: its `doc.*` tree; the events, facts and claims
   of each paragraph (`tool.events`, reading rules).
2. Its content wires are the material; its tree is the outline; its order is the order. That is the
   "solution".
3. **Discovery**, as for problems: given this material and a spec with this kind, length and outline, which
   choices of selection, grouping and order reproduce this document's plan? A search over the choices of
   steps 3 to 7, on CPU, checked against the document.
4. The model is trained on those choices. It learns how documents of that kind are organised, not their
   words.

**What can be checked exactly, and what cannot.** Structure against the spec, grounding of every sentence,
length, absence of contradictions, coverage of the material: exactly, by rules. Whether the text is
interesting or reads well: by people, or by a large language model used as a judge, kept apart from the exact
checks.

| Kind of text | Fits? | Why |
| --- | --- | --- |
| reports, technical articles, documentation, summaries of existing knowledge | yes | the content already exists as wires; the machine's strengths are structure, consistency, and a checkable source for every sentence |
| argumentative articles | partly | the structure of an argument can be modelled; the ideas must come from somewhere |
| fiction, a book | as a skeleton | the machine keeps characters, chronology and plot consistent as checkable wires; inventing a good story and living prose do not come from rules: a language model writes, bound by the plan and checked against it (as Re3 does with a plan, see [Related work](DS21-related-work.md#4-writing-text-from-structured-content)) |

None of this is built or measured; it is the proposal.

## 9. What would be learned, and what would not

The model would learn **when** to call these TWires and **about which wire**: summarise this chapter, then follow
down; build the timeline of the person the question names. The events, orders, summaries and documents are made
by rules and engines, and can be checked. The hard part is the same as in the rest of the project: reading
rules that turn real sentences into correct events.

## 10. Order of work, when this is taken up

1. `doc.*` wires for ingestion, and text output by templates: smallest, no reading needed.
2. `tool.events` with text order and a few markers, on simple stories; measure against a temporal-order dataset.
3. `tool.summarize` extractive, then aggregate; measure on a long-document question set.
4. `tool.compose` for summaries and reports; stories later.
5. A style layer by a small model, with the read-back check.
6. Training of composition on documents read backwards (section 8).
