# Remaining references to sop-knowledge-worlds and soplang-words-lib in soplang-nlu

With patch 0001 applied (soplang-nlu cebe683 + 0001). Found with
`git grep -n -I -e sop-knowledge-worlds -e soplang-words-lib`. Archived strategies (code kept, with a folder in
tests/archived/): distilbert, neural-dependencies, neuro-prolog, neuro-selector, neuro-z3, prolog, prolog-example-transfer, selector-distilbert, spacy-beam, spacy-direct, z3.

## Summary

- A. Active code: 2 comments only (provenance of copied words). Nothing requires a checkout.
- B. Archived strategies (z3): comments and error messages only. The code that needed a checkout
  (load-worlds.mjs, verify/check.mjs, and prolog/src/knowledge.mjs) goes through lib/knowledge-dir.mjs with
  patch 0001 and accepts a sop-wireVM checkout. Rewording the messages is optional.
- C. Archived tests: they default to a sibling `../sop-knowledge-worlds` when SOP_KNOWLEDGE_DIR is unset. With
  SOP_KNOWLEDGE_DIR set to a sop-wireVM checkout, check-analysis (16/16) and reader-nlu (2/2) pass; z3-analysis is
  skipped here (no z3-solver installed).
- D. Live tests: guards that forbid such references (keep them), and one README comment.
- E. Experiments (13 files with the names; more read SOP_KNOWLEDGE_DIR): scripts default to `../sop-knowledge-worlds` and import `tools/sopworld/sopworld.mjs` from
  SOP_KNOWLEDGE_DIR directly. Without changing them, set SOP_KNOWLEDGE_DIR to `<sop-wireVM>/tools/knowledge-worlds`
  after `node tools/knowledge-worlds-view.mjs` in sop-wireVM: that folder has the old layout. Those that go through
  createReader or createAnalysisValidator also accept the sop-wireVM root directly.
- F. Docs: descriptions of the old layout; update when the old repository is retired.

## A. active code (lib, live strategies, tools, bin, run-scripts, workflows, schemas): 2 lines in 2 files

```
lib/goal-words.mjs:7://      Irregular forms and number words: lexicon/en.forms (copied from sop-knowledge-worlds). A form that none of these
schemas/core/schema.sop:3:# here, and the naming and namespace rules that follow. The words are those of SOP Lang (soplang-words-lib,
```

## B. strategies of archived strategies (code kept, not live): 9 lines in 6 files

```
strategies/z3/smt/prelude.smt2:2:; Every constructor maps 1-to-1 to sop-knowledge-worlds/docs/worlds/w.request/schema.sop.
strategies/z3/src/contracts.mjs:2:// All enums match sop-knowledge-worlds/docs/worlds/w.request/schema.sop and smt/prelude.smt2 1-to-1.
strategies/z3/src/kb/load-worlds.mjs:2:// Single Source of Truth = sop-knowledge-worlds/*.sop files.
strategies/z3/src/kb/load-worlds.mjs:1689: * Dynamically load ALL knowledge from sop-knowledge-worlds (Single Source of Truth).
strategies/z3/src/kb/load-worlds.mjs:1698:    throw new TypeError('Z3 requires knowledgeDir to point to a sop-knowledge-worlds or sop-wireVM checkout.');
strategies/z3/src/kb/load-worlds.mjs:1702:  if (!existsSync(sopworldPath)) throw new Error(`sop-knowledge-worlds not found at ${kDir}`);
strategies/z3/src/lattice/candidates.mjs:175:  // w.lang.en.determiners, and w.lang.en.lex from sop-knowledge-worlds (Single Source of Truth!).
strategies/z3/src/lattice/frames.mjs:7:// is read dynamically from `sop-knowledge-worlds`.
strategies/z3/src/verify/check.mjs:63:    throw new Error(`sop-knowledge-worlds not found at ${KNOWLEDGE}`);
```

## C. tests/archived (archived tests): 26 lines in 24 files

```
tests/archived/README.md:17:sop-knowledge-worlds checkout beside soplang-nlu (or `SOP_KNOWLEDGE_DIR`); soplang-nlu now depends only on
tests/archived/distilbert/distilbert-graph.test.mjs:8:const knowledgeDir=process.env.SOP_KNOWLEDGE_DIR ?? fileURLToPath(new URL('../../../../sop-knowledge-worlds',import.meta.url))
tests/archived/distilbert/distilbert-strategy.test.mjs:12:  fileURLToPath(new URL('../../../../sop-knowledge-worlds',import.meta.url))
tests/archived/neuro-selector/neuro-selector-pool.test.mjs:7:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/neuro-selector/neuro-selector.test.mjs:13:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/neuro-selector/proposal-selection.test.mjs:8:const knowledge=process.env.SOP_KNOWLEDGE_DIR ?? fileURLToPath(new URL('../../../../sop-knowledge-worlds',import.meta.url))
tests/archived/neuro-z3/neuro-z3-analysis.test.mjs:12:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/nlu-analysis/analysis-breadth.mjs:165:      join(workspace, 'sop-knowledge-worlds')),
tests/archived/nlu-analysis/analysis-breadth.test.mjs:8:const knowledge = resolve(process.env.SOP_KNOWLEDGE_DIR ?? fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url)))
tests/archived/nlu-analysis/check-analysis.test.mjs:10:const knowledgeDir = process.env.SOP_KNOWLEDGE_DIR ?? fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/nlu-analysis/convert-nlu-run.mjs:1:// Archived 2026-12-07 (it needs the old checker and the sop-knowledge-worlds checkout); the rules it applies stay live
tests/archived/nlu-analysis/convert-nlu-run.mjs:28:  const knowledgeDir = resolve(named.knowledge ?? join(packageRoot, '../sop-knowledge-worlds'))
tests/archived/nlu-analysis/fresh-eval.mjs:20:  join(workspace,'sop-knowledge-worlds'))
tests/archived/nlu-analysis/grade.mjs:16:const verifier = await createVerifier({knowledgeDir: process.env.KNOWLEDGE_DIR ?? join(workspace, 'sop-knowledge-worlds')})
tests/archived/nlu-analysis/model-matrix.mjs:17:const knowledgeDir = resolve(process.env.SOP_KNOWLEDGE_DIR ?? '../sop-knowledge-worlds')
tests/archived/nlu-analysis/port-run.mjs:234:  join(workspace, 'sop-knowledge-worlds'))
tests/archived/nlu-analysis/reader-nlu.test.mjs:1:// The old `nlu` schema checks of the reader (archived 2026-12-07): they need the sop-knowledge-worlds checkout beside
tests/archived/nlu-analysis/reader-nlu.test.mjs:25:    fileURLToPath(new URL('../../../../sop-knowledge-worlds',import.meta.url))
tests/archived/prolog/prolog-syntax.test.mjs:71:    assert.doesNotMatch(text, /knowledgeDir|SOP_KNOWLEDGE_DIR|sop-knowledge-worlds|loadWorlds|openKnowledge|nlu\./u, source)
tests/archived/spacy-beam/spacy-beam.test.mjs:10:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/spacy-direct/spacy-direct-clauses.test.mjs:8:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/spacy-direct/spacy-direct-nominals.test.mjs:7:const directory = fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/spacy-direct/spacy-direct.test.mjs:10:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/spacy-direct/spacy-syntax.test.mjs:1826:    assert.doesNotMatch(source, /knowledgeDir|sop-knowledge-worlds|SOP_KNOWLEDGE_DIR|check-analysis|schemaPaths|worldPaths/u, file)
tests/archived/z3/z3-analysis.test.mjs:11:  fileURLToPath(new URL('../../../../sop-knowledge-worlds', import.meta.url))
tests/archived/z3/z3-syntax.test.mjs:66:    assert.doesNotMatch(source, /knowledgeDir|sop-knowledge-worlds|SOP_KNOWLEDGE_DIR|sopworld|nlu\.|w\.request|worlds\//u, file)
```

## D. tests (live tests, benchmark tools): 7 lines in 4 files

```
tests/benchmark/semantic-goal/README.md:37:irregular forms and number words of `lexicon/en.forms` (copied from sop-knowledge-worlds by `import.mjs` there).
tests/no-external-repos.test.mjs:2:// fails when live code names a path into another repository beside it (sop-to-action, sop-knowledge-worlds, ...).
tests/no-external-repos.test.mjs:22:const KNOWN = ['sop-to-action', 'sop-knowledge-worlds', 'soplang-words-lib', 'symbolic-spell', 'pb-head', 'st-head',
tests/no-external-repos.test.mjs:66:  assert.match("NLU.parent / 'sop-knowledge-worlds'", pathTo('sop-knowledge-worlds'))
tests/no-external-repos.test.mjs:67:  assert.doesNotMatch('copied from sop-knowledge-worlds once', pathTo('sop-knowledge-worlds'))
tests/syntax-benchmark.test.mjs:536:    assert.doesNotMatch(source, /check-analysis|sop-knowledge-worlds|sopworld|schemas\/nlu|annotations\/nlu/u, name)
tests/syntax-contract.test.mjs:108:    assert.doesNotMatch(source, /knowledgeDir|sop-knowledge-worlds|sopworld|SOP_KNOWLEDGE_DIR/u)
```

## E. experiments: 14 lines in 13 files

```
experiments/distilbert/compare-heads.mjs:20:const knowledgeDir=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/distilbert/expansion/choose.mjs:13:const knowledgeDir=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/distilbert/expansion/from-curation.mjs:15:const knowledgeDir=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/distilbert/expansion/merge.mjs:14:const knowledgeDir=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/distilbert/prepare.mjs:16:const knowledge=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/distilbert/repair/README.md:16:SOP_NLU_DISTILBERT_PYTHON="$PYTHON" SOP_KNOWLEDGE_DIR=../sop-knowledge-worlds \
experiments/distilbert/repair/prepare-hints.mjs:21:const knowledgeDir=resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))
experiments/native-curation/plan.mjs:25:const {parse}=await import(pathToFileURL(resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'),'tools/sopworld/sopworld.mjs')))
experiments/native-curation/publish-reviewed.mjs:31:const validate=await createAnalysisValidator({knowledgeDir:resolve(process.env.SOP_KNOWLEDGE_DIR ?? join(root,'../sop-knowledge-worlds'))})
experiments/native-teacher/README.md:10:knowledge=/absolute/path/to/sop-knowledge-worlds
experiments/native-teacher/README.md:27:knowledge=/absolute/path/to/sop-knowledge-worlds
experiments/proposal-selection/prepare-ranker.mjs:12:const {parse}=await import(pathToFileURL(join(resolve(process.env.SOP_KNOWLEDGE_DIR ?? '../sop-knowledge-worlds'),'tools/sopworld/sopworld.mjs')))
experiments/proposal-selection/verifier/prepare.mjs:13:const kd=resolve(process.env.SOP_KNOWLEDGE_DIR??join(root,'../sop-knowledge-worlds'))
experiments/spacy-adaptation/README.md:37:export SOP_KNOWLEDGE_DIR="$workspace/sop-knowledge-worlds"
```

## F. docs and other text: 46 lines in 23 files

```
docs/README.md:163:Outside this repository: `soplang-words-lib/docs/language.md` (the definition of SOP Lang),
docs/README.md:164:`sop-knowledge-worlds/README.md` (the worlds), `webmeet-dataset/README.md` (the data).
docs/concepts/schemas.md:18:`soplang-words-lib/docs/reference.md`. Below, only the attributes this project uses.
docs/concepts/schemas.md:83:The two flags differ, as `soplang-words-lib/docs/reference.md` (core.slot) defines them:
docs/concepts/schemas.md:107:- **`w.request`**, in the sibling repository `sop-knowledge-worlds`: what a request asks of the WebMeet
docs/concepts/sop-lang.md:21:The normative definition is SOP Lang v1.1, in the sibling repository `soplang-words-lib`, file
docs/concepts/sop-lang.md:105:**Particular.** SOP Lang is the project family's own notation, defined in `soplang-words-lib`; it is not a
docs/concepts/worlds.md:13:- The worlds are kept in the sibling repository `sop-knowledge-worlds`.
docs/concepts/worlds.md:14:- They are run by **sopworld**, the library of the sibling repository `soplang-words-lib`.
docs/concepts/worlds.md:46:- **The library** (`soplang-words-lib`) holds the engine and every module that needs a function: the acts
docs/evaluation/dataset.md:110:`sop-knowledge-worlds`: what the message asks the application to do. A row may hold alternative
docs/guides/run-tests.md:15:`npm test` runs `node --test tests/*.test.mjs`, every test file of the package. `env -u` unsets `SOP_KNOWLEDGE_DIR` for the same reason `run.mjs` does: nothing in the syntax work may depend on
docs/guides/run-tests.md:73:- **The `nlu`-period benchmark is archived.** `port-run.mjs` and its tools are in `tests/archived/nlu-analysis/` (they need the sop-knowledge-worlds checkout); there is no `npm run benchmark` 
docs/handoffs/goal-to-tool-knowledge.md:3:Knowledge handoff inventory, written 2026-12-11. It lists what general knowledge the goal-to-tool experiment holds, so that sop-knowledge-worlds can import it later. goal-to-tool
docs/handoffs/goal-to-tool-knowledge.md:12:| Import into sop-knowledge-worlds | 4 items, about 125 MB of source data in `external-data/wikidata-schema` plus small tracked files |
docs/handoffs/goal-to-tool-knowledge.md:14:| Leave: already in sop-knowledge-worlds | 9 items (copies built from sop-knowledge-worlds) |
docs/handoffs/goal-to-tool-knowledge.md:16:| Checked in sop-knowledge-worlds | `d60d7e18`, read only: `docs/worlds/index.json` (46 worlds), `sources/`, `PLAN.md`, `CHANGELOG.md`, `docs/worlds/LICENSES.md` |
docs/handoffs/goal-to-tool-knowledge.md:23:- **SKW**: sop-knowledge-worlds.
docs/handoffs/goal-to-tool-knowledge.md:168:## Leave: already in sop-knowledge-worlds
docs/history/syntax-and-w-request.md:70:`w.request` is declared in the sibling repository `sop-knowledge-worlds`, file
docs/project/decisions.md:61:| Decision | Each strategy reads the text and writes one syntax circuit: without building an nlu circuit first, without the repository sop-knowledge-worlds, and without the old annotated data
docs/project/nlu-period.md:60:| nlu tools | `strategies/hmm-rules/evaluate.mjs`, `judged.mjs` and `triage.mjs` need the sop-knowledge-worlds checkout and measure the nlu output; `strategies/hmm-rules/judging-rules.md` ho
docs/reference/analysis-tools.md:53:sop-knowledge-worlds checkout and is archived (2026-12-07):
docs/reference/analysis-tools.md:63:| `--knowledge` | the knowledge repository; default `../sop-knowledge-worlds` |
docs/reference/folders.md:38:In `tests/`: `tests/benchmark/syntax/` holds the evaluation and labelling tools ([Benchmark tools](run-tools.md), [Conversion tools](conversion-tools.md)). The other files of `tests/benchmark
docs/reference/folders.md:125:- `soplang-words-lib/`: SOP Lang's definition (`docs/language.md`) and the sopworld library that runs worlds; not read by soplang-nlu.
docs/reference/folders.md:126:- `sop-knowledge-worlds/`: worlds of knowledge in SOP Lang; only archived code reads it (`tests/archived/nlu-analysis/`, the archived Z3 strategy).
docs/reference/glossary.md:40:| knowledge repository | `sop-knowledge-worlds`, the sibling repository of world schemas and knowledge worlds written in SOP Lang, named by the environment variable `SOP_KNOWLEDGE_DIR`. Unti
docs/reference/glossary.md:85:| SOP Lang | The project's declarative notation: one statement per wire, `@id type key=value …`. Defined in `soplang-words-lib/docs/language.md` (v1.1). Pages: [SOP Lang](../concepts/sop-lan
docs/reference/schemas.md:17:| `w.request` | **Outside this repository.** What a request asks of the WebMeet application, in its own vocabulary. In `sop-knowledge-worlds`. |
docs/reference/schemas.md:72:Declared in `sop-knowledge-worlds`, file `docs/worlds/w.request/schema.sop`. The older semantic labels of the WebMeet dataset (`legacy/semantic/`) use it ([Worlds of knowledge](../concepts/wo
docs/reference/sop-lang.md:11:- `soplang-words-lib/docs/language.md` is normative: "where another document disagrees with it, this one holds". It is SOP Lang v1.1. It stands in the sibling repository soplang-words-lib.
docs/reference/sop-lang.md:12:- `soplang-words-lib/docs/reference.md` describes the built-in wire types, such as `core.slot`, `core.type` and `core.module`.
docs/reference/sop-lang.md:149:The kinds of `core.slot`: `integer`, `number`, `boolean`, `string`, `atom`, `quantity.<name>`, `time.<name>`, `any`, `ref`, `blob`, `json`. `required`: a wire without the key has an open ke
docs/results/2026-11-26-distilbert-expanded-study-100/DATA-AND-REPLAY.md:13:export SOP_KNOWLEDGE_DIR=/path/to/frozen/sop-knowledge-worlds
docs/results/2026-11-26-native-draft-edit-audit/README.md:46:  /tmp/sop-distilbert-extra-6000/votes.jsonl.gz "$stage" ../sop-knowledge-worlds
docs/results/2026-11-26-native-nlu-paired/environment.json:23:      "knowledgeDir": "/home/salboaie/work/sopworlds/sop-knowledge-worlds",
docs/results/2026-11-26-native-nlu-paired/environment.json:27:      "knowledgeDir": "/home/salboaie/work/sopworlds/sop-knowledge-worlds",
docs/results/2026-11-26-native-nlu-paired/environment.json:32:      "knowledgeDir": "/home/salboaie/work/sopworlds/sop-knowledge-worlds",
docs/results/2026-11-26-native-nlu-paired/symbolic-agreement.md:169:  $SOP_NLU_RUNS/2026-11-26-native-nlu-paired ../sop-knowledge-worlds \
docs/results/2026-11-26-symbolic-z3-adjuncts-genitives/README.md:14:export SOP_KNOWLEDGE_DIR=/path/to/sop-knowledge-worlds
docs/syntax-evaluation-and-conversion.html:239:<tr><td>knowledge repository</td><td><code>sop-knowledge-worlds</code>, a separate repository of hand-written world knowledge that strategies used before, named by the envir
docs/syntax-work-2026-11-27.html:274:<p>Until the morning of 2026-11-27 the formalizers wrote the <code>nlu</code> schema (<code>schemas/nlu/schema.sop</code>), which has more than 50 keys and needed the knowledge reposi
docs/syntax-work-2026-11-27.html:411:<dt>Decision</dt><dd>Each strategy reads the text and writes one <code>syntax</code> circuit, without building an <code>nlu</code> circuit first, without the <code>sop-knowledge-world
docs/vss-architecture.html:285:<tr><td><code>core.mjs</code>, <code>compare.mjs</code>, <code>evaluate.mjs</code>, <code>judged.mjs</code>, <code>triage.mjs</code></td><td class="num">—</td><td>tools</td><td>Measurement 
docs/vss-architecture.html:1135:<p>The procedure, the levels and the conversion rounds (<code>round.mjs</code>) are described in <code>tests/benchmark/syntax/README.md</code>; the judges' rules are in <code>tests/benchma
```
