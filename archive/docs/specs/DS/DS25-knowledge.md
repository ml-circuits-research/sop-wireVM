[Specifications](../README.md) › DS25 Knowledge

# Knowledge: what exists, how it comes in, how complex facts are shaped

> **DS25.** Analysis; one importer by mappings is built and measured.
> **Requirements:** [UR-37](../UR.md#ur-37-the-kb-analysed-in-depth), [UR-38](../UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use), [UR-40](../UR.md#ur-40-take-what-is-useful-from-goal-to-tool-everything-in-main) · **Functions:** [FS-09](../FS.md#fs-09-importing-knowledge-from-ontologies-and-public-sources-without-llms) · **Qualities:** [NFS-01](../NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires)

## Abstract: the request, in the owner's words

> "I think the KB is analysed superficially: the efficiency, the structure of the circuits that involve more complex knowledge, the automation, without LLMs, of the import of knowledge from ontologies and other public sources. Can we use technologies and data from the semantic web that quickly bring us consistent, annotated data?" ([UR-37](../UR.md#ur-37-the-kb-analysed-in-depth))

> "Have we designed the tools that make these imports natural, simple to do? And sop-knowledge-worlds: do you think it contains useful data? It seemed rather empty; how much real data does it have?" ([UR-38](../UR.md#ur-38-import-tools-that-are-natural-and-simple-to-use))

This page goes deeper than [The knowledge base](DS06-kb.md): what the project family already has, a measured
import from it, how facts more complex than a triple are shaped as wires, which semantic-web standards bring
consistent, annotated data quickly, and how importers are made simple. Read on 2026-12-13 from
sop-knowledge-worlds at `bd6f83a`, goal-to-tool at `9ea294d`, soplang-words-lib at `5384940`.

## 1. What already exists

| Asset | Where | Size | What it gives this machine |
| --- | --- | --- | --- |
| **46 knowledge worlds and 19 world schemas**, all SOP Lang, served as shards, with a catalog (`docs/worlds/index.json`) and a vocabulary index (`docs/worlds/vocab.json`: an English word to the shards where it matters, for lazy loading) | sop-knowledge-worlds | 140 MB | number words with values (`w.lang.en.number`: 226), durations (`k.time.duration`: 35), units with conversion factors (`k.units.unit`: 52), WordNet senses (`k.words`), geography, kinds and parts of things, **document genres** (`k.genres`), **procedures as methods with steps** (`k.procedures`), story elements (`k.story`) |
| **YAGO 4.6, fully imported**: facts, taxonomy, schema, metadata, multilingual labels | the RDF importer, now `tools/import/rdf/`; built store kept outside git | 534 million wires, 37 GB of SQLite, built in 5 h 49 min | encyclopedic facts with identities, labels for lookup, a taxonomy for kinds |
| **Wikidata property vocabulary** | builder now in `tools/import/wikidata-property/` | 14,127 properties, 452,521 wires | relation names, aliases, inverses: the vocabulary of `tool.kb-follow` |
| **Wikidata5M** | built in goal-to-tool, store outside git | 21 million triples | a medium graph with aliases |
| **Import rules for RDF, SKOS, OWL, SQL** | [sources](../../knowledge/sources.md), [RDF import](../../knowledge/rdf-import.md), now in this repository | — | keep IRIs and blank-node scope; keep literals' datatype and language; SKOS labels, `broader` and `exactMatch` are not identity; project OWL axiom by axiom; never turn a missing triple into a negative fact |
| **Reasoning over knowledge** in the SOP Lang library | soplang-words-lib | — | rules, deduction, abduction, induction (`induce`, `learnRules`), evidence tiers (told, derived, forced, default, guessed), a hierarchical planner (`std.plan`), composition of text (`std.compose`, `realise`) |

### How much real data the knowledge worlds hold

Counted on `bd6f83a` (every wire of every shard, schema wires apart): **514,106 data wires** in 65 world
directories (40 `k.*`, 25 `w.*`; the catalog lists 46 worlds and 19 schemas). They are not evenly useful:

| Share | Worlds | Wires | Use to this machine |
| --- | --- | ---: | --- |
| geometry for drawing | `k.objects` (points and parts of drawings), `k.faces`, `k.layouts` | 316,378 (62%) | none for problem solving |
| vocabularies | `k.schema-vocabulary` (Schema.org 30.1, complete), `k.words` (WordNet senses, word frequencies) | 87,560 | relation names; word senses for tolerant lookup |
| imported records | `k.city-records` (34,272 cities), `k.biographies` (11,341 people), `k.geo` (6,162 places), `k.people` (given names) | 55,315 | entities with values: population, dates, places |
| hand-written common sense | `k.kinds` (14,449 kind links), `k.attributes`, `k.scenes`, `k.parts`, `k.commonsense`, `k.expect`, `k.actions`, `k.animals`, `k.food`, `k.colours`, … | about 45,000 | kinds, parts, usual sizes, weights, materials, uses |
| language | `w.lang.en` (number words, irregular forms, frames), `w.lang.ro` | 8,914 | numbers, morphology |
| method knowledge | `k.procedures` (845), `k.genres` (230), `k.story` (64), `k.time` (961), `k.units` (654) | about 2,750 | small but the most structured |
| world schemas | most `w.*` worlds (document, diagram, calendar, …) | a few to a few dozen each | types, no data |

The impression that it is nearly empty is right for most `w.*` worlds and wrong for the whole: about 200,000
wires are knowledge rather than drawing. Scale sets its limit: YAGO is a thousand times larger. The worlds are a
curated core of common things, words and methods, not an encyclopedia. Their coverage report says the same for
the 1,500 most frequent nouns of physical things: 65% have parts, 57% a weight, 25% a material, 2% a property
such as sharp or heavy.

The catalog builder brought over from goal-to-tool ([Brought over from goal-to-tool](DS27-from-goal-to-tool.md))
keeps only shards licensed CC0 or public domain and projects their scalar values: run on `bd6f83a`, **32,532
entities, 154,658 values, 21,135 lookup names**, 3.5 MB compressed, in 10 seconds.

**The import of large sources without a language model is already done** in the project family (YAGO in full,
with hash-checked intake and audits). What this repository lacks is the connection: its KB interface reads its
own small SQLite format, not those stores.

## 2. A measured import: the knowledge worlds against GSM8K

`wirevm/importers/skw.py` projects wires of the knowledge worlds into `k.number` wires, driven only by a
mapping written in SOP (`schemas/import/skw-numbers.sop`, section 5). From the worlds: 313 source wires read, 5
skipped (no value, or a unit with an offset such as kelvin), **360 `k.number` wires**, each with `from=` its
source wire. Tested on a fixture (`tests/test_import.py`): the imported KB answers `tool.kb-find` on "3 dozens"
and the machine computes 36.

*Measured* (E2 with `--kb`, `experiments/e2_gsm8k_traces/results/gsm8k-train-skw-kb.json`): the share of GSM8K
training problems whose every operand is written in the question, is an earlier result, or is a value of a KB
word that occurs in the question:

| Constants from | Problems grounded |
| --- | ---: |
| nothing (digits and earlier results only) | 35.0% |
| **the imported knowledge worlds** | **61.7%** |
| the hand-written lexicon of E2 | 72.3% |
| both | 73.6% |

The constants the imported KB lacks most often: 2 (9.7% of problems), 100 (4.5%), 1, 3, 4, 0.01. Two causes,
neither a lack of knowledge:

- **Form, not content.** The worlds hold "half" as 0.5; solutions divide by 2. ×0.5 and ÷2 are the same
  function, and the trace search, which compares functions by fingerprint, treats them alike. This measure
  compares literal values, so it understates what the KB covers.
- **A few missing words.** "percent" is in the worlds only as a WordNet gloss, not as 100. One wire fixes it.

## 3. Shaping knowledge more complex than a triple

A triple (`k.parent who=Ana of=Dan`) is the easy case. The shapes below are what real sources contain; each is
one or more wires with references, and none needs a new mechanism.

| Kind of knowledge | Example | As wires |
| --- | --- | --- |
| a fact with qualifiers | Ana was mayor of Cluj from 2004 to 2008 | one statement wire with its participants and qualifiers: `@s1 kb.statement subject=$ana relation=$mayor-of object=$cluj from="2004" until="2008"` |
| several values of one property, ranked | a city's population at several dates; Wikidata's preferred rank | several statement wires, each with `rank=` and `when=`; lookup returns the preferred first |
| provenance | the source and the reference of a statement | `source=` and `reference=` on the statement; the library's evidence tiers (told, derived, default) for how a value came |
| a statement about a statement (RDF-star) | "according to X, …" | a wire that refers to the statement wire; the statement is not asserted unless the source asserts it (as the RDF importer already keeps it) |
| a quantity with a unit | 3.785 litres | `value=` and `unit=` referring to a `k.units.unit`; conversion by the unit's factor, never by guess |
| time | an event, an interval, an order | `event.*` ([Narratives](DS20-narratives-and-documents.md#3-events-and-their-order)); dates as typed values, partial dates kept partial |
| a class hierarchy | a penguin is a bird | `kind=` chains; the library's `std.know.chain` |
| a rule | a grandparent is a parent's parent | `core.rule` wires, run by an engine ([Engines](DS09-engines.md)) |
| a default with exceptions | birds fly; penguins do not | a soft rule or a default tier, with the exception as a told fact |
| a procedure | how to write an essay | `k.procedures.method` with its steps, read by `std.plan` |

Two consequences for the machine. Lookups must return **statements**, not loose values, so that qualifiers and
provenance arrive with the value. And `tool.kb-follow` must be able to restrict by a qualifier (at a date, with a
rank).

## 4. Semantic-web standards that bring consistent, annotated data

| Standard | What it gives | Into wires |
| --- | --- | --- |
| **RDF, RDF-star** (Turtle, N-Triples) | the common format of Wikidata, YAGO, DBpedia and most open data | the streaming RDF importer (`tools/import/rdf/`): IRIs kept, literals typed, quoted statements kept apart |
| **SPARQL endpoints** (Wikidata Query Service) | bounded, reproducible extracts: "all properties", "all units with a conversion" | a recorded query, its digest and date in the intake; the result imported like a dump |
| **SHACL** shapes | declared constraints on data: which properties, which datatypes, how many | close to `core.type` and `core.slot`: a shape can be projected to a schema, so imported data is checked by the same validator as everything else |
| **SKOS** | labels, alternative labels, broader and narrower concepts, mappings between schemes | labels into the lookup index; `broader` as a directional relation; `exactMatch` as an alignment candidate, never identity |
| **OWL** | classes, properties, axioms | projected axiom by axiom into rules the engine runs; what is not projected is listed |
| **QUDT** | units, quantity kinds, conversion factors (from memory: confirm licence and coverage) | `k.units.unit` wires at a scale the hand-written world does not have |
| **Wikidata lexemes** | words with their forms and senses, linked to items (from memory: confirm) | the bridge from a word of a sentence to an entity: what tolerant lookup needs |

The advantage of these sources is not size alone: their data is typed, identified and often constrained,
which is what makes an import mechanical and checkable.

## 5. Importers that are simple to write: mappings as wires

`wirevm/importers/skw.py` knows nothing about its sources. A mapping file says everything:

```sop
@map.numbers kb.map from="w.lang.en.number" label="text" value="value" mode=value
@map.durations kb.map from="k.time.duration" label="name" value="count" value="count_about" unit="unit" mode=value
@map.units kb.map from="k.units.unit" label="name" value="factor" group="quantity" mode=ratio max=10000
```

Adding a source is adding `kb.map` wires: which type, which key is the label, which keys hold the value and the
unit. The same idea extends to RDF, where `from` is a predicate IRI and the mapping says which statement wire
it becomes; the RDF importer (`tools/import/rdf/`, brought over from goal-to-tool) is the reader, and its rules (identity, literals, SKOS, OWL) are the
constraints the mapping must respect. A mapping is reviewed as data and tested on a fixture, like
`tests/fixtures/skw/`.

| Step to an import | Who does it | Language model? |
| --- | --- | --- |
| choose and record the source (URL, licence, digest, date) | a person, with the intake procedure | no |
| write the mapping (`kb.map` wires) | a person; a language model may propose one | proposal only, reviewed |
| read and project | the importer | no |
| validate against the schema | the SOP Lang validator; SHACL shapes where the source has them | no |
| index for lookup (labels, normal forms, ranks) | `SqliteKB`, or the RDF compact store (`tools/import/rdf/read-store.mjs`) | no |
| measure: recall at k for the problems that need the source | an experiment like E2 with `--kb` | no |

## 6. What has to be built to connect

| Piece | Size |
| --- | --- |
| A `kb.find` adapter over the RDF compact SQLite (its reader is `tools/import/rdf/read-store.mjs`) (term dictionary, label index, forward and reverse statement indexes) | small to medium: read-only queries against a known layout |
| Lazy loading of knowledge worlds by the vocabulary index (`vocab.json`): load the shards a problem's words point to | small |
| `kb.statement`-shaped results (qualifiers, rank, source) and `tool.kb-follow` with qualifier filters | medium |
| The semantic stage of lookup (an embedding index of labels and aliases) | medium; GPU optional |
| Recall at k measured on real questions (gate G4) | an experiment, once the above exist |
