[Specifications](../README.md) › DS06 The knowledge base

# The knowledge base

> **DS06.** The interface and tolerant lookup are built and measured (E3); large stores are not connected.
> **Requirements:** [UR-09](../UR.md#ur-09-a-kb-of-millions-or-billions-of-wires), [UR-13](../UR.md#ur-13-tolerant-kb-lookup), [UR-27](../UR.md#ur-27-working-memory-in-practice-filling-removing-going-back-searching) · **Functions:** [FS-08](../FS.md#fs-08-the-kb-is-read-by-twires-and-lookup-is-tolerant) · **Qualities:** [NFS-01](../NFS.md#nfs-01-the-kb-scales-to-millions-or-billions-of-wires), [NFS-11](../NFS.md#nfs-11-robust-to-the-nuances-of-natural-language)

## Abstract: the request, in the owner's words

> "The KB must scale to millions or billions of wires imported from ontologies." ([UR-09](../UR.md#ur-09-a-kb-of-millions-or-billions-of-wires))

> "KB lookup is tolerant: hybrid or semantic." ([UR-13](../UR.md#ur-13-tolerant-kb-lookup))

What the project family already has, a measured import, complex facts and semantic-web sources:
[Knowledge](../../../archive/docs/specs/DS/DS25-knowledge.md).

This page: how the machine reads the KB, why the lookup is tolerant, how the same interface goes from thousands
to billions of wires, and where the wires come from. Code: `wirevm/kb.py`.

## The interface

```python
kb.find(words, k) -> [Wire]        # at most k wires, best first
```

One call, bounded output. `tool.kb-find about=$w` passes the words of the referred wire. The model sees only what
comes back. Whatever the store behind it, a KB wire in WMem is an ordinary wire:

```sop
@k.dozen k.number word="dozen" value=12
```

**Virtual wires.** A large KB is not kept as SOP text. It stays in its store (rows, triples, an index) and a
wire is written when it is fetched, by a fixed mapping (id scheme, type per relation). The machine cannot tell
the difference, and billions of facts need no conversion pass.

## Tolerant lookup

Words from a sentence seldom equal the labels of an ontology. A lookup goes through stages and stops at the
first that finds something:

| Stage | Finds | Example |
| --- | --- | --- |
| 1 exact | the word as written, lower case | "Dozen" → dozen |
| 2 normal | the word without a plural or verb ending | "dozens" → dozen, "berries" → berry |
| 3 near | labels that share most letter trigrams with the word | "dozzen" → dozen |
| 4 semantic | labels near in meaning: a function the host supplies (an embedding index, an alias table) | "twelve-pack" → dozen |

*Measured* (E3) on 38 inflected forms written by hand and 40 typing variants made by rule, against the base
labels:

| Words | exact | + normal | + near |
| --- | ---: | ---: | ---: |
| Inflected forms (weeks, halves, berries, feet, weekly, …) | 0% | 65.8% | 84.2% |
| Typing variants (a doubled or a dropped letter) | 0% | 0% | 62.5% |

No wrong label was returned in these cases. What the string stages miss is what stage 4 is for: irregular
forms ("feet", "children"), derived words ("weekly", "twice") and synonyms. Stage 4 has an interface and no
implementation yet. On the DGX Spark: a sentence-embedding model over labels and descriptions, with an
approximate nearest-neighbour index, plus the alias tables that sources such as Wikidata already carry.

The lookup returns candidates, not the answer. The model chooses among them, and the anti-shortcut check
judges the trace. A plausible wrong wire costs one row in WMem.

## Scale

Lookup cost does not depend on the size of the store when the index is ordered by (label, rank): a lookup reads
k index rows.

*Measured* (E3), one SQLite file, synthetic wires, labels drawn from a Zipf law, k = 8:

| Wires | File | Build | Lookup, median | Lookup, 99th percentile | The label with most wires: its wires, lookup |
| ---: | ---: | ---: | ---: | ---: | --- |
| 100,000 | 8 MB | 0.3 s | 32 µs | 115 µs | 10,130 wires, 63 µs |
| 1,000,000 | 79 MB | 3.8 s | 31 µs | 117 µs | 83,067 wires, 64 µs |
| 5,000,000 | 407 MB | 26 s | 33 µs | 123 µs | 364,028 wires, 65 µs |

So the engine is a choice by size, behind the one interface:

| Size | Engine | Note |
| --- | --- | --- |
| up to ~10^5 | `MemoryKB` | tests, micro-worlds, lexicons |
| 10^5 to ~10^8 | `SqliteKB` (one file) | measured above to 5·10^6; the owner's YAGO 4.6 build (143 million wires for its facts, 534 million for the full release, 37 GB) is already SQLite |
| 10^9 and more | a triple store built for it | QLever indexes all of Wikidata, about 17 to 20 billion triples, on one machine with tens of GB of memory ([QLever](https://github.com/ad-freiburg/qlever), [its use cases](https://docs.qlever.dev/use-cases/)). Check its Arm build on the Spark. |

**What does not scale by itself is choice.** A common word names many entities; a hub entity has hundreds of
thousands of wires; a source has thousands of relations. Top-k by a fixed rank will often miss the needed
wire. This is the real risk of a large KB, and the reason for the rule below.

## Validate small

Start with a small clean KB (10^4 to 10^5 wires) in which the needed wire is known for every problem, and
measure **recall at k**: how often the wire a reference trace needs is among the k returned. Only when that is
high does a larger store make sense; a larger store can only lower it. This is gate G4
([Feasibility](../../../archive/docs/specs/DS/DS07-feasibility.md#fail-fast-gates)).

## Sources

What the project family already has (soplang-nlu `docs/handoffs/goal-to-tool-knowledge.md`, 2026-12-11):

| Source | Size | Use here |
| --- | --- | --- |
| sop-knowledge-worlds (46 worlds: `w.lang.en` number words, time frames, arithmetic words; `k.words` WordNet glosses; `k.values.comparative`; …) | small | **The first KB.** It holds the number words and units that E2 shows are needed, already as SOP wires. |
| Wikidata property vocabulary | 14,127 properties, 452,521 wires | Relation labels and aliases for `tool.kb-follow` |
| YAGO 4.6, built | facts: 74.5 million, 143 million wires; the full release with taxonomy, schema, metadata and labels: 534 million wires, 37 GB of SQLite ([RDF import](../../../archive/docs/knowledge/rdf-import.md)) | The first large store |
| Wikidata5M | 21.4 million triples, 828 relations | Medium store with aliases |

To add, by need (sizes and licences from memory: confirm each at intake, with the source-intake procedure the
handoff describes):

| Source | What it adds | Licence to confirm |
| --- | --- | --- |
| QUDT, Wikidata units | units and conversion factors | CC BY 4.0, CC0 |
| Open English WordNet | synonyms, hypernyms: material for stage 4 and for aliases | CC BY 4.0 |
| ConceptNet 5 | common-sense relations between words | CC BY-SA 4.0 |
| Wikidata, full | the billion-wire target | CC0 |
| GeoNames, Schema.org | places, a general type vocabulary (partly in sop-knowledge-worlds) | CC BY 4.0, CC BY-SA 3.0 |

## Import pipeline

```text
source dump ─▶ intake record (URL, digest, licence) ─▶ store (rows or triples, indexes by label and by subject)
            ─▶ label table (label, normal form, trigrams, aliases) ─▶ optional embedding index of labels
            ─▶ wire mapping (id scheme, type per relation), applied when a row is fetched
```

Ranks are set at import (a popularity count, the source's own order) so that top-k is an index scan.
