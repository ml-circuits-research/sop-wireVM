# World schemas and knowledge imported from sop-knowledge-worlds

This directory holds the **schemas** of every world of `ml-circuits-research/sop-knowledge-worlds` (commit `bd6f83a`,
2026-12-10, folder `docs/worlds/`), imported on 2026-12-16 so that the source repository can be retired. Everything
else of each world (fact shards, vocabularies, dictionaries, previews, notes, licence texts) is in `worlds/<world>/`,
next to the existing `worlds/{dialogue,drawing,editor,kin}`. The VM does not load these worlds yet; the engine, the
validator and the other tools of the source repository are now in this repository too (see below).

**Nothing was left out.** All 4,784 files of `docs/worlds/` (135,912,997 bytes, about 136 MB) were copied
byte-identical, without renaming or re-encoding. `MANIFEST.tsv` lists each one: source path (relative to
`docs/worlds/`), destination (relative to the repository root), size and sha256. It was checked after the copy: 4,784
rows, every source file present once, every destination unique, every destination's sha256 equal to its source's,
and the total size equal.

## Where things are

- `schemas/worlds/<world>/schema.sop`: the world's types, slots, rules and limits in SOP Lang (a `core.module`); 65 files,
  0.70 MB. A few schemas also hold small fixed instances (the months of `k.time`, the slots of `w.face`) and rule
  patterns with `?variables`. `w.*` schemas use the `std.schema` format of sopworld (`sopworld/`, formerly soplang-words-lib; kinds with their acts).
- `worlds/<world>/...`: every other file of the world, at the same relative path as in the source:
  `WORLD.md` (what the world knows, its sources, how to load it), `shards/*.sop` (facts; each shard starts with
  `# sources:` and `# license:` lines, and `shards/words.sop` is the world's English vocabulary as `core.word` facts),
  `inventory.sop`, TSV dictionaries (`w.lang.en`, `w.lang.ro`), `preview/` renders (SVG, HTML, JSON), reports
  (`MISSING.md`, `JOINS-REPORT.md` ...) and licence texts (`LICENSE`, `LICENSE.*`).
- `worlds/index.json`, `worlds/vocab.json`, `worlds/vocab-kinds.json`: the generated catalog, the English lemma ->
  shard index and the same grouped by kind. They sit next to the world folders so that their relative paths
  (`k.people/shards/given-names-a`, `k.objects/schema.sop` ...) resolve **from `worlds/`**. One caveat: paths to
  schemas in them (`<world>/schema.sop`) now resolve from `schemas/worlds/`, not from `worlds/`.
- `worlds/README.md`: the source catalog's own README (file formats, the three kinds of world, the catalog files).
  It goes with the catalog files it describes, because this README takes the name `schemas/worlds/README.md`.
- `schemas/worlds/LICENSES.md`, `COVERAGE.md`, `JOINS.md`, `FROM-PSYS2.md`: the source catalog's global documents.
  `LICENSES.md` holds the terms and attribution text of every source; its paths read `docs/worlds/...`.
- `worlds/.gitkeep`: an empty file of the source folder, kept for completeness.

Rule used for every file: `<world>/schema.sop` goes to `schemas/worlds/`; every other file inside a world folder goes
to `worlds/` (including notes that are hard to classify, such as `ASPECTS.md`, `PARENTS.md`, `IMPORT.md`); top-level
`.md` files go to `schemas/worlds/` except the source `README.md`; other top-level files go to `worlds/`.

The schemas were validated in the source with sopworld 0.225.1 (soplang-words-lib commit `747b51e`); that pinned
build is now in `tools/knowledge-worlds/tools/sopworld/sopworld.mjs`.

## Engine, validator and tools

- **Engine**: `sopworld/` is the whole of soplang-words-lib (commit `5384940`, sopworld 0.250.0), byte-identical
  (`sopworld/MANIFEST.tsv`, `sopworld/IMPORTED.md`). Its own build and tests: `cd sopworld && npm test`. The tools of
  this repository (`tools/check-*.mjs`, `tools/sopworld-engine.mjs`, `tests/test_engine.py`) use it by default;
  `SOPWORLD_ROOT` or a path argument selects another checkout.
- **Load every world schema in the engine**: `node tools/check-world-schemas.mjs [engine]` (all schemas in the
  World's library, then `world.use(<world>)` per world; std.schema worlds after `core.use world=std.acts`). On import:
  65 of 65 load cleanly in sopworld 0.250.0 and in the pinned 0.225.1.
- **Read them in Python**: `wirevm.sop.parse(text, variables=True)` reads the rule patterns (`?variables`) of the
  schemas; `parse(text)` still refuses a variable in a fact. `tests/test_world_schemas.py` parses all 65 schemas and a
  sample of shards.
- **Validator, catalog and the other tools of sop-knowledge-worlds**: `tools/knowledge-worlds/` is the rest of the
  source repository (commit `bd6f83a`), byte-identical (`tools/knowledge-worlds/MANIFEST.tsv`, `IMPORTED.md`). Its
  tools expect `docs/worlds/<world>/`; `tools/knowledge-worlds-view.mjs` keeps that view
  (`tools/knowledge-worlds/docs/worlds/`, git-ignored, hard links to `schemas/worlds/` and `worlds/`) up to date and
  runs a command there:

      node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs
      node tools/knowledge-worlds-view.mjs -- node tools/build-catalog.mjs --check
      node tools/knowledge-worlds-view.mjs -- npm test

  They use the pinned engine 0.225.1, as in the source. On import: `validate.mjs` ok, 1552 files, 0 errors;
  `build-catalog.mjs --check` 46 worlds, 1506 shards, 46657 words, version f0b777f3c9fe, not stale; `npm test`
  3290 tests, 3259 pass, 1 fail, 30 skipped; all identical to the source checkout. A tool that writes a file in
  place writes through the hard link into `schemas/worlds/` or `worlds/`; a file it creates anew stays in the view.
- **soplang-nlu** can take a checkout of this repository as its knowledge directory once its patch
  `lib/knowledge-dir.mjs` is applied; it reads the view `tools/knowledge-worlds/`.

## Licences (information)

Every shard keeps its source's terms in its `# license:` header; `LICENSES.md` has the full attribution texts.
The schemas and hand-written facts are CC0-1.0. Counts below are shards (or TSV files) per licence, from `worlds/index.json`.

**Worlds with share-alike data** (CC BY-SA or ODbL), 10:
- `k.attributes`: Apache-2.0 AND Unicode-3.0 (1), CC-BY-4.0 (1), CC-BY-SA-4.0 (3), ODbL-1.0 (1), WordNet-3.0 (3)
- `k.biographies`: CC-BY-SA-4.0 (51)
- `k.diagrams`: Apache-2.0 AND Unicode-3.0 (1), CC-BY-4.0 (1), CC-BY-SA-4.0 (1), ODbL-1.0 (1), WordNet-3.0 (1)
- `k.geo`: CC-BY-4.0 (8), ODbL-1.0 (8), WordNet-3.0 (1)
- `k.kinds`: Apache-2.0 AND Unicode-3.0 (1), CC-BY-SA-4.0 (4), WordNet-3.0 (9)
- `k.layouts`: Apache-2.0 AND Unicode-3.0 (1), CC-BY-SA-4.0 (1)
- `k.objects`: Apache-2.0 AND Unicode-3.0 (124), CC-BY-SA-4.0 (167), WordNet-3.0 (3)
- `k.schema-vocabulary`: CC-BY-SA-3.0 (76)
- `k.words`: CC-BY-SA-4.0 (26), WordNet-3.0 (321)
- `w.lang.ro`: CC-BY-SA-3.0 (TSV) (23), CC0-1.0 (TSV) (21), Unicode-3.0 (1)

**Worlds with attribution or notice terms only** (CC BY, Apache/Unicode, MIT, WordNet), 9:
- `k.actions`: WordNet-3.0 (19)
- `k.animals`: WordNet-3.0 (1)
- `k.city-records`: CC-BY-4.0 (98)
- `k.colours`: MIT (2)
- `k.faces`: CC-BY-4.0 (44)
- `k.parts`: WordNet-3.0 (24)
- `k.time`: WordNet-3.0 (2)
- `k.units`: Unicode-3.0 (1)
- `w.lang.en`: Unicode-3.0 (1), WordNet-3.0 (2), WordNet-3.0 (TSV) (26)

Emoji-derived drawings: `k.objects` holds drawings from Noto Emoji (Apache-2.0 with Unicode CLDR names, Unicode-3.0),
OpenMoji (CC BY-SA 4.0) and Mulberry Symbols (CC BY-SA 4.0); their licence texts are `worlds/k.objects/LICENSE.*`,
and the SVGs in `worlds/k.objects/preview/` are renders of those drawings. `k.faces` uses DiceBear styles (CC BY 4.0
and CC0; `worlds/k.faces/LICENSE.dicebear`). The UniMorph dictionary `worlds/w.lang.ro/dictionary-unimorph/` is
CC BY-SA 3.0. All other worlds are CC0-1.0 and public domain only.

## Worlds

| world | kind | description | schema | in `worlds/<world>/` | licences of its data |
|---|---|---|---|---|---|
| `k.actions` | k | the acts a person asks for (make, remove, place, connect ...), their roles, prepositions and verbs | `schema.sop` (13 kB) | 28 files, 0.23 MB | CC0-1.0, WordNet-3.0 |
| `k.animals` | k | common animals: class, legs, covering, sound, habitat, diet, young, abilities | `schema.sop` (6 kB) | 10 files, 0.13 MB | CC0-1.0, WordNet-3.0 |
| `k.attributes` | k | which attributes kinds of things have, usual values, numbers, ranges, same-name joins | `schema.sop` (24 kB) | 57 files, 1.97 MB | Apache-2.0 AND Unicode-3.0, CC-BY-4.0, CC-BY-SA-4.0, CC0-1.0, ODbL-1.0, WordNet-3.0 |
| `k.biographies` | k | Pantheon 1.0 historical biography records | `schema.sop` (4 kB) | 53 files, 9.45 MB | CC-BY-SA-4.0 |
| `k.body` | k | the human body: parts, counts, functions, the five senses | `schema.sop` (4 kB) | 3 files, 29 kB | CC0-1.0 |
| `k.charts` | k | which chart fits which data: chart kinds, axis data types, measures | `schema.sop` (10 kB) | 5 files, 54 kB | CC0-1.0 |
| `k.city-records` | k | GeoNames city and country tables | `schema.sop` (6 kB) | 100 files, 26.65 MB | CC-BY-4.0 |
| `k.colours` | k | colour names (CSS and common) with RGB, family, tone, temperature, mixes, complements | `schema.sop` (6 kB) | 8 files, 63 kB | CC0-1.0, MIT |
| `k.commonsense` | k | where things usually are, what they can do, are used for and made of | `schema.sop` (9 kB) | 7 files, 0.18 MB | CC0-1.0 |
| `k.composition2d` | k | candidate regions for omitted positions in a 2D composition | `schema.sop` (6 kB) | 2 files, 4 kB | CC0-1.0 |
| `k.diagrams` | k | kinds of diagram: structure, layout, arrangement, shape conventions, topics | `schema.sop` (10 kB) | 11 files, 0.62 MB | Apache-2.0 AND Unicode-3.0, CC-BY-4.0, CC-BY-SA-4.0, CC0-1.0, CC0-1.0 AND public-domain, ODbL-1.0, WordNet-3.0, public-domain |
| `k.drawing` | k | drawing primitives shared by k.objects and k.faces (parts, boxes, points) | `schema.sop` (3 kB) | 2 files, 3 kB | CC0-1.0 |
| `k.expect` | k | what a person expects when a request leaves things unsaid (amounts, scale, makes) | `schema.sop` (9 kB) | 5 files, 0.23 MB | CC0-1.0 |
| `k.faces` | k | faces from replaceable parts: slots, variants, presets, expressions, colours | `schema.sop` (23 kB) | 833 files, 3.31 MB (previews 1.37 MB) | CC-BY-4.0, CC0-1.0 |
| `k.feelings` | k | feelings: how a face shows them, causes, opposites, a kind reply | `schema.sop` (3 kB) | 3 files, 16 kB | CC0-1.0 |
| `k.food` | k | common foods: kind, colours, origin, raw or cooked | `schema.sop` (3 kB) | 8 files, 56 kB | CC0-1.0 |
| `k.genres` | k | document genres: structure, rhetorical moves, register | `schema.sop` (13 kB) | 15 files, 92 kB | CC0-1.0 |
| `k.geo` | k | continents, countries, cities, rivers, mountains, seas, islands, regions | `schema.sop` (18 kB) | 39 files, 1.19 MB | CC-BY-4.0, CC0-1.0, ODbL-1.0, WordNet-3.0, public-domain |
| `k.interest` | k | what makes a fact or passage interesting, as measurable features | `schema.sop` (8 kB) | 4 files, 41 kB | CC0-1.0 |
| `k.kinds` | k | kind-of (is_a) graph and its upward rule, shared by many worlds | `schema.sop` (15 kB) | 73 files, 2.89 MB | Apache-2.0 AND Unicode-3.0, CC-BY-SA-4.0, CC0-1.0, WordNet-3.0 |
| `k.layouts` | k | named arrangements (row, grid, ring ...), anchors, outlines, joins | `schema.sop` (19 kB) | 11 files, 0.24 MB | Apache-2.0 AND Unicode-3.0, CC-BY-SA-4.0, CC0-1.0 |
| `k.motion` | k | how a drawn face moves over time (blinks, glances, mouth while speaking) | `schema.sop` (13 kB) | 4 files, 37 kB | CC0-1.0 |
| `k.music` | k | music notation values: notes, intervals, keys, scales, chords | `schema.sop` (8 kB) | 5 files, 0.20 MB | CC0-1.0 |
| `k.named` | k | shared slot `named=model` for facts labelled by a language model | `schema.sop` (1 kB) | 2 files, 1 kB | CC0-1.0 |
| `k.objects` | k | drawable objects as parts with boxes, shapes, draw order and colours | `schema.sop` (8 kB) | 2569 files, 43.38 MB (previews 6.35 MB) | Apache-2.0 AND Unicode-3.0, CC-BY-SA-4.0, CC0-1.0, WordNet-3.0 |
| `k.parts` | k | usual parts of common things (WordNet meronyms and hand-written) | `schema.sop` (6 kB) | 29 files, 0.23 MB | CC0-1.0, WordNet-3.0 |
| `k.people` | k | kinds of person, given names, roles and jobs | `schema.sop` (7 kB) | 34 files, 0.55 MB | CC0-1.0 |
| `k.procedures` | k | methods: how goals are reached by steps of acts | `schema.sop` (19 kB) | 6 files, 0.19 MB | CC0-1.0, CC0-1.0 AND public-domain |
| `k.scenes` | k | typical scenes, what is in them and where; usual place and size of things | `schema.sop` (10 kB) | 97 files, 2.85 MB (previews 2.35 MB) | CC0-1.0 |
| `k.schema-vocabulary` | k | schema.org vocabulary terms and source values | `schema.sop` (4 kB) | 78 files, 15.43 MB | CC-BY-SA-3.0 |
| `k.shapes` | k | flat shapes and solids: sides, corners, roundness, typical things | `schema.sop` (3 kB) | 5 files, 22 kB | CC0-1.0 |
| `k.space` | k | the solar system, stars and galaxies | `schema.sop` (5 kB) | 5 files, 19 kB | CC0-1.0 |
| `k.spatial2d` | k | measuring proposed 2D placements against geometry and declared relations | `schema.sop` (39 kB) | 3 files, 26 kB | CC0-1.0 |
| `k.story` | k | how a story is built: elements, goals, obstacles, structure | `schema.sop` (10 kB) | 5 files, 51 kB | CC0-1.0 |
| `k.styles` | k | visual styles: colour themes, typefaces, fills, effects, materials | `schema.sop` (13 kB) | 5 files, 31 kB | CC0-1.0 |
| `k.time` | k | calendar and clock: months, weekdays, seasons, parts of day, time zones | `schema.sop` (21 kB) | 13 files, 0.18 MB | CC0-1.0, WordNet-3.0, public-domain |
| `k.units` | k | units of measure and conversion, currencies, the unit of every number | `schema.sop` (7 kB) | 7 files, 0.12 MB | CC0-1.0, Unicode-3.0 |
| `k.values` | k | value words: ordered scales, comparatives, directions, positions, set words | `schema.sop` (9 kB) | 7 files, 51 kB | CC0-1.0 |
| `k.wearables` | k | what is worn where, layers, drawings | `schema.sop` (5 kB) | 4 files, 46 kB | CC0-1.0 |
| `k.words` | k | English word senses (WordNet): glosses, synonyms, opposites, is-a | `schema.sop` (6 kB) | 351 files, 9.32 MB | CC-BY-SA-4.0, CC0-1.0, WordNet-3.0 |
| `w.calendar` | w | calendars: events on the days of a month | `schema.sop` (8 kB) | 2 files, 6 kB | CC0-1.0 |
| `w.chart` | w | charts of numbers: series of values by category | `schema.sop` (4 kB) | 2 files, 5 kB | CC0-1.0 |
| `w.diagram` | w | diagrams of nodes joined by edges, in groups, laid out by the diagram's kind | `schema.sop` (30 kB) | 2 files, 28 kB | CC0-1.0 |
| `w.dialogue` | w | conversation state: last request and result per tab, reactions, assumptions, open questions | `schema.sop` (13 kB) | 2 files, 9 kB | CC0-1.0 |
| `w.document` | w | documents: chapters, sections, paragraphs, slides, sentences | `schema.sop` (18 kB) | 2 files, 16 kB | CC0-1.0 |
| `w.drawing` | w | a drawing of placed objects with sizes, colours, labels, groups and edited parts | `schema.sop` (14 kB) | 2 files, 11 kB | CC0-1.0 |
| `w.face` | w | a drawn face: parts with variant, colour, size, place; an expression | `schema.sop` (20 kB) | 2 files, 12 kB | CC0-1.0 |
| `w.lang.en` | w | English grammar as facts: closed classes, morphology, frames, templates, replies | `schema.sop` (75 kB) | 86 files, 1.60 MB | CC0-1.0, Unicode-3.0, WordNet-3.0, WordNet-3.0 (TSV) |
| `w.lang.ro` | w | Romanian morphology, frames and dictionaries | `schema.sop` (23 kB) | 71 files, 0.39 MB | CC-BY-SA-3.0 (TSV), CC0-1.0, CC0-1.0 (TSV), Unicode-3.0 |
| `w.list` | w | lists of entries in order, which can be ticked off | `schema.sop` (6 kB) | 2 files, 7 kB | CC0-1.0 |
| `w.map` | w | a world map: k.geo places shown, highlighted, pinned; zoom and layer | `schema.sop` (5 kB) | 2 files, 6 kB | CC0-1.0 |
| `w.meetings` | w | meetings at exact times, with people, rooms and calendars | `schema.sop` (7 kB) | 2 files, 4 kB | CC0-1.0 |
| `w.person` | w | who a person is: name, age, occupation, languages, family, likes | `schema.sop` (6 kB) | 2 files, 8 kB | CC0-1.0 |
| `w.picture` | w | depictions with background, scene and depicted parts | `schema.sop` (2 kB) | 2 files, 2 kB | CC0-1.0 |
| `w.preferences` | w | standing preferences: key, value, scope, source, time | `schema.sop` (6 kB) | 2 files, 5 kB | CC0-1.0 |
| `w.reader.en` | w | English reader overlay: category bindings and mapping declarations | `schema.sop` (5 kB) | 2 files, 30 kB | CC0-1.0 |
| `w.reader.en.frames` | w | frame licences and role paths for the English reader | `schema.sop` (2 kB) | 2 files, 13 kB | CC0-1.0 |
| `w.reader.en.phrases` | w | English phrase composition: NPs and frame-independent arguments | `schema.sop` (1 kB) | 2 files, 51 kB | CC0-1.0 |
| `w.reader.en.requests` | w | frame-to-request graph interpretations | `schema.sop` (4 kB) | 2 files, 16 kB | CC0-1.0 |
| `w.request` | w | the meaning of one request: an act, a target and constraints; reader keys per tab | `schema.sop` (29 kB) | 3 files, 0.14 MB | CC0-1.0 |
| `w.room` | w | rooms with names and seating capacities | `schema.sop` (1 kB) | 2 files, 2 kB | CC0-1.0 |
| `w.seating` | w | a seating plan: tables, seats, guests | `schema.sop` (6 kB) | 2 files, 6 kB | CC0-1.0 |
| `w.tasks` | w | tasks: open or done, due date, owner, reminder | `schema.sop` (3 kB) | 2 files, 5 kB | CC0-1.0 |
| `w.text` | w | retained text sources and anchored formatting spans | `schema.sop` (5 kB) | 2 files, 4 kB | CC0-1.0 |
| `w.timeline` | w | timelines: events in order of time | `schema.sop` (6 kB) | 2 files, 5 kB | CC0-1.0 |

## Most relevant worlds

- **Diagrams and drawing** (the editor tools): `w.diagram`, `w.drawing`, `w.chart` (live-world schemas), `k.diagrams`
  (kinds of diagram and their conventions), `k.layouts` (arrangements, anchors, outlines), `k.charts` (which chart
  fits which data), `k.shapes`, `k.colours`, `k.styles`, `k.values` (sizes, directions, positions), `k.spatial2d`,
  `k.composition2d`, `k.expect` (defaults for what a request leaves unsaid), `k.objects` (drawable objects).
- **Conversation**: `w.dialogue` (session, tabs, turns, results, assumptions, open questions), `w.request` (act,
  target, constraints), `w.preferences`, `w.person`, `w.lang.en` (grammar facts, frames, reply templates),
  `w.reader.en*`, `k.actions` (acts and their verbs), `k.feelings` (kind replies), `k.time`, `k.units`.
