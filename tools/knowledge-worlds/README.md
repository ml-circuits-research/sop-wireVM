# sop-knowledge-worlds

Reusable **knowledge worlds** and **world schemas** for [sopworld](https://github.com/ml-circuits-research/soplang-words-lib):
each a module (types, slots, rules, soft rules) and, for a knowledge world, its facts, written in SOP Lang only,
split into small shards, and served as static files through GitHub Pages.

**Three kinds of worlds** (names used in every repository and in the library's docs): a **world schema** says what
a kind of world is (its kinds of things, attributes, value types, acts, limits, rules and the words for them) and
holds no particular things: `w.seating` (a seating plan: tables, seats, guests). A **knowledge world** holds facts
about the world at large, true for everyone, with no session state: `k.animals` (a rabbit is a mammal; its young is
a kit), and `w.lang.en`, a knowledge world about English. A **live world** is one running instance of a world schema
in a session (the tables a user made, their seats, the focus, the history and undo); a tab shows it through a view.
This repository holds world schemas (`w.*`) and knowledge worlds (`k.*`, `w.lang.en`), never live worlds; the
library's modules (`std.*`: acts, fill, focus, relations, turn, know, grammar) are mechanisms, not worlds.

**Shards hold facts, modules hold rules** (reviewer's answer to Q38). A rule (`core.rule`, a soft rule, a deny) is
written in the world's module (`schema.sop`), never in a shard: `k.commonsense`'s rules (an animal that lives in the
sea is at sea; a drink is a liquid) and `k.time`'s (of two months, the one with the smaller position is before) live
in their schemas, so a host that loads a module gets its rules once, and a host that loads shards gets facts only.
When a module's rules grow, they move to a module of their own that imports the fact worlds (`k.commonsense.rules`),
so a host can take the facts without the rules. What the rules derive is written back as facts, marked: the
generated shards `shards/derived*.sop` (`tools/derive.mjs`) carry `derived=true` and `core.source="rule <rule id>"`,
for tools and hosts that read shards without running rules; they are facts, not rules.

Applications (PSys2 first) do not copy this knowledge into their own worlds. They load a schema as a sopworld
module and load only the instance shards that a conversation needs, when the words of a message point to them.

- **Catalog:** `docs/worlds/index.json` lists every world, its schema, its shards and its sources and licenses.
- **Vocabulary index:** `docs/worlds/vocab.json` maps an English word to the shards where it matters, so a host can load
  knowledge lazily.
- **Documentation:** `docs/index.html` (how to use the catalog from an application) and `docs/worlds/README.md`.

Status: <!--n:worlds-->46<!--/n--> knowledge worlds and <!--n:schemas-->19<!--/n--> world schemas are published (the counts between `<!--n:…-->` markers are written by `tools/counts.mjs`; the rounds below say what each added). Round 7: `k.commonsense`, `k.objects` (<!--n:facts:k.objects.object-->2,221<!--/n--> drawable objects; browse them in
`docs/gallery.html`), `k.words`, `k.geo`, `k.units`, `k.time`, and the hand-written cores `k.space`, `k.animals`,
`k.body`, `k.food`, and `k.faces` (faces built from replaceable parts; previews in
`docs/worlds/k.faces/preview/index.html`), `k.scenes` (the usual place and relative size of drawable things, and 61 typical scenes; previews in
`docs/worlds/k.scenes/preview/index.html`) `k.people` (kinds of person, <!--n:facts:k.people.role-->62<!--/n--> roles and jobs), `k.feelings` (30 feelings and how a face shows them), `k.layouts` (17 named arrangements, anchors on drawable things, what joins what), `k.colours` (33 colours: family, light or dark, mixes, typical things) and `k.shapes` (36 shapes: sides, corners, round or not, typical things). ConceptNet, Quick, Draw! and Wikidata are not imported yet (their hosts are not reachable from
the build network; the import scripts for the first two exist with fixture tests).
Round 8 worlds: `k.actions` (the words of the acts: <!--n:facts:k.actions.act-->19<!--/n--> acts, their roles and markers, <!--n:facts:k.actions.verb-->331<!--/n--> verbs and phrasal verbs; and, from Round 7, 187 everyday actions: who does it, to what, with what, the opposite, what undoes it), `k.values` (the words for values: 170 colour names with RGB, 13 ordered scales and their
comparatives, shapes, directions, positions, set words, number words), `k.attributes` (which attributes kinds of things have, where their values are
found, usual colour, material, wheels, abilities and use of <!--n:facts:k.attributes.thing-->1,074<!--/n--> common things), `k.wearables` (what is worn where: 15 places on the body with their anchor on the
person drawing, 105 wearables joined to drawings and face variants), `k.parts` (usual parts of 541 of the 1,500 common things, from WordNet).
Coverage of the 1,500 common things per attribute and per world, with the gaps: `docs/worlds/COVERAGE.md`; families of things by aspect: `docs/worlds/k.attributes/ASPECTS.md`.
Round 9 (the facts the Talk tab asked for): `k.layouts` has 225 anchors (where a thing sits, stands, lies or is put:
swing, bench, bed, horse, bookcase, branch, roof; the feet and hips of the person); `k.animals` <!--n:facts:k.animals.animal-->314<!--/n--> animals with size
class, group name and what they cannot do; `k.geo` capitals for 232 of 238 countries and territories, 100 lakes, 58
deserts, 72 oceans and seas, river lengths and areas as `_about` values; `k.space` colours and why, days, years,
widths, distances; `k.body` 91 parts with the parts of hand, eye, ear and mouth; `k.food` 229 foods with what dishes
are made of; `k.words` opposites, adjectives and adverbs of the common words and chains of kinds. `k.units.measure`
says in which unit every number of these worlds is given. `node tools/ask-sample.mjs` asks a seeded sample of 100
natural questions per domain and counts those that find a fact by lookup.
Round 11 (the demo's real questions): `node tools/ask-real.mjs` answers the 292 questions of
`sources/psys2-eval` (the Talk tab's failed questions and the demo's lookup set) from the catalog by the words of
each question alone (the thing, the asked key, a value, a scale) and says for each one that finds nothing why:
thing missing, key missing, key of another kind of thing, word not in the vocabulary. Every key of every named
type now has a `core.word` (`tools/key-words.mjs` writes the block at the end of each schema), and `k.units.measure`
says the unit of every number of every world.
Block 03:20 (PSys2's knowledge gaps): `k.music` (the values of music notation: 35 note names, 16 intervals, 30 keys
with signature, relative key and triads, 90 scales, 209 chords, each with its notes; written by rule) and the sounds
of animals from WordNet's glosses in `k.animals`.

## What belongs here, what belongs to the library, what stays in an application

- **Here (this repository):** every world written in SOP Lang alone that more than one application could use,
  loaded by lookup. Two namespaces. `k.*` is **knowledge**: facts and their schemas (animals, places, words, the
  usual place and size of things), the words for values and for the acts, layouts, common-sense rules about kinds.
  `w.*` is **reusable worlds**: schemas of things a user makes and changes (a list, a seating plan, a timeline),
  declared in the library's `std.schema` format, with words, and no rule or function of their own. Both are found
  through `docs/worlds/index.json` (`worlds`, `schemas`) and `vocab.json`. Nothing here names an application.
- **The library ([soplang-words-lib](https://github.com/ml-circuits-research/soplang-words-lib)):** the engine and
  every module that needs a **function**: the acts themselves (`std.acts`), fillers (`std.fill`, `std.know`),
  solvers for space and time, arithmetic on units, anything that computes. A world here may say *that* a rule
  needs a function and name it with `core.function`; the function is written there.
- **An application:** what is true only of it or of one user: its tabs and commands, the wording of its replies,
  translation, the things of a session, what a user taught, its own drawings and styles. If a second application
  would want it, it moves here.

Round 12: `w.lang.en`, English grammar as facts (closed word classes, morphology, clause structure, ellipsis, 84
plain productions of 64 constructions, 233 argument frames of the acts of `k.actions`, phrase groups), imported from
PSys2's hand-over and read by the library's `std.grammar` (`docs/worlds/w.lang.en/WORLD.md`). It is a reusable world
of facts (types and shards, validated like the knowledge worlds), not a `std.schema` world.

Block "09:10" (first worker): `k.procedures`, how goals are reached: 23 methods as facts (goal, steps as acts of `k.actions`
with roles read off the goal, earlier steps, the live world and other knowledge worlds, preconditions, effects, order,
alternatives by world and rank) for the library's planner `std.plan` (format: questions.md Q44; `docs/worlds/k.procedures/WORLD.md`).

Blocks "10:50" and "11:05" (first worker): `k.motion`, how a drawn face moves over time: blinking and glances (ranges from
published measurements), how a reply came out (done, already, refused, not understood, answer, question back,
thinking) as k.faces brows, eyes and mouths with onset, hold and ease back, layers with priorities, and the mouth while
a reply is said: seven classes of mouth shapes joined to k.faces mouths and one rule from written text to them, for the
library's `std.motion` (format: questions.md Q46; `docs/worlds/k.motion/WORLD.md`).

Block "14:45" item 1 (first worker): `k.interest`, what makes a fact or a passage interesting: 21 features over 20
measures a program computes (distance between the worlds a fact links, an exception to what most of its kind do, a
number far from its kind's typical range, a question it opens, concreteness, relevance; and what lowers interest:
repetition, the obvious, a list without a point), with weight ranges, combined as novelty x coping x relevance -
penalty after Silvia's appraisal structure of interest; 23 published works in `docs/worlds/k.interest/WORLD.md`.

Block "15:00" item 1 (third worker): `k.genres`, document types as structure, moves and register: a scientific article
(IMRaD, CARS moves of the introduction), a presentation, an essay (Hyland's stages, Toulmin's rebuttal), a story
(Freytag, Labov and Waletzky) and a report (ANSI/NISO Z39.18) as 26 parts in order with counts and 72 steps over 43
rhetorical moves, and 5 registers (person, tense, voice, sentence length, vocabulary band, what each allows), with 24
published works in `docs/worlds/k.genres/WORLD.md`; read by the library's `std.compose`.

Block "15:00" item 2 (third worker): `k.story`, how a story is built: 11 elements in the order told (setting,
protagonist, goal, target, obstacle, attempts, helper, means, turning point, resolution, ending) joined to Propp's
functions, the story grammars and Freytag's arc; 4 kinds of goals (acts of k.actions) and 16 obstacles (things of
k.scenes as they block a goal, the acts that get past them with their tools, the acts tried in vain); 21 constraints
(17 hard, 4 soft; checked against 40 public-domain tales annotated by hand) between the elements, from 12 published works (`docs/worlds/k.story/WORLD.md`). Characters, places
and things are names of k.people, k.animals, k.scenes and k.objects; 642,752 story plans over the catalog hold every
hard constraint.

Block "15:00" item 3 (third worker): compositions in `k.procedures` (shard `compose`): "write a story", "write a
presentation / an essay / a scientific article about a topic", "write a report of what was done", each a genre of
k.genres written as a `w.document`, whose choices are choice points solved together under their constraints and
sampled by k.interest (six optional keys proposed to the library in questions.md Q57: `choose`, `choose_min`, `about`,
`differs`, `soft`, `n`); a story chosen this way holds every constraint of k.story.

Block "15:15" item 2 (first worker): the register of words in `k.words` for lexical choice by genre: `usage` on a
sense from WordNet's usage domains (informal, slang, archaic, formal, euphemism, disparaging) and
`k.words.frequency` (the Zipf value of 11,278 words in wordfreq's English list and a band 1-5 computed from it), the
latter in 26 shards of their own under CC BY-SA 4.0.

Blocks "16:50", "18:20" item 2 (first worker): `w.lang.ro` on sopworld 0.63 with no exception left (round trip
2,916 / 2,916 cells, exact and without diacritics), the indefinite article in its templates, and a dictionary of
3,466 more lemmas derived from UniMorph Romanian (lemma -> class by the forms each class generates; a folder of its
own under CC BY-SA 3.0): words of PSys2's Romanian meaning set read 81.7% (hand Romanian) and 59.8% (machine), from
75.6% and 51.8%.

Block "13:00" (first worker): `w.lang.ro`, a first draft of Romanian as a language world in the library's `std.morph`
notation: 44 paradigm classes with inheritance, 341 cells, irregulars, folds, clitics, closed classes and three reply
templates (936 wires), with an external dictionary of 255 lemmas (`dictionary/<letter>.tsv`, 14.8 kB) joined to k.words
and k.actions senses (`docs/worlds/w.lang.ro/WORLD.md`). Romanian words are data of that world only.

World schemas so far: `w.list` (version 3, PSys2 Q18 K1: entries with a quantity in a k.units unit, a price in a
k.units currency and a status; a shopping list's budget and the money handed over), `w.tasks` (PSys2 Q18 K2: tasks open
or done, with a due date, an owner and a reminder, on a to-do list of w.list), `w.seating`, `w.timeline`, and (block "06:55" item 3, for the library's case
corpus and the demo) `w.face`, a drawn face whose kinds are the slots of `k.faces`, and `w.map`, a map view over the
places of `k.geo` with its own zoom and layer (each with a `WORLD.md`; sessions in `tests/w.schemas.test.mjs`), and
(block "15:15" item 1) `w.document`, a written document for the library's composition and summary: chapters,
sections, paragraphs, slides and sentences, each sentence with its rhetorical move and the wires of the facts it
states (`tests/w.document.test.mjs`). Block "21:20": `w.chart`, charts of numbers (a chart with its `form`: bar, line, pie, scatter,
area; series; values by category), with the second method of "a chart of the things there" in `k.procedures`.

Block "21:05" item 1 (selectional restrictions): `k.kinds.argument` (18 classes of arguments: the `holds` of every role of
`k.actions` and the objects of relations, with the types and senses that fill each) and `k.kinds.relation` (every key of
every knowledge type as a relation with typed subject and object, computed by `tools/relations-core.mjs`), for the
library's type-driven reader (`docs/worlds/k.kinds/WORLD.md`). Item 4: `k.kinds.structure`, `form` and `cast`: each world schema and
the knowledge worlds with live use say which structures they are (assignment, whole with parts, sequence, graph,
placement, values by category) and which types, keys and acts play each role, so analogies are computed. A
world schema may hold denies (`w.timeline`: an event is inside its timeline; `w.face`: one part of each kind on a
face) but no function. Every world, `k.*` and `w.*`, is validated with one sopworld build, 0.144.0 at
commit 94cffa2 (`tools/sopworld/VERSION`).

Agents working here start with [AGENTS.md](AGENTS.md).
