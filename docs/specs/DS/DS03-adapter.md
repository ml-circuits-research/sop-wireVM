[Specifications](../README.md) › DS03 The adapter

# The adapter: from soplang-nlu to working memory

> **DS03.** The adapter and the reading client are built; circuits come from the `spacy-direct` strategy of soplang-nlu; its trained readers were not run here.
> **Requirements:** [UR-02](../UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu), [UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside) · **Functions:** [FS-05](../FS.md#fs-05-reading-natural-language-into-wires) · **Qualities:** —

## Abstract: the request, in the owner's words

> "Analyse soplang-nlu. The system uses the syntactic analysis of soplang-nlu to formalise natural language into SOP Lang wires." ([UR-02](../UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu))

> "Do it to the end. Make the syntactic analysis of the text come from outside, from the soplang-nlu library." ([UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside))

This page: what soplang-nlu returns, exactly; how it becomes WMem; what is missing; and what had to be found
out to run it elsewhere. Read from soplang-nlu at commit cebe683 (2026-12-11). Code: `tools/read-problems.mjs`,
`VM.load` in `wirevm/vm.py`, `wirevm/reading.py`.

## What soplang-nlu returns

The reader is `createReader({strategy, readings})` in `lib/reader.mjs`; `await reader.propose(text)` returns:

| Field | Content |
| --- | --- |
| `engine`, `schema`, `text` | the strategy's name, `'syntax'`, the text |
| `candidates` | `[{sop, check}]`: up to `readings` circuits (1 to 3), best first, **only those that pass `validateSyntax`** |
| `rejected` | circuits that failed the check |
| `error` | null, or why there is no candidate |

A circuit (`sop`) is text, one wire per line. For a text of several sentences the reader cuts it, reads each
part and joins the circuits with the ids renamed `w1`, `w2`, … (`lib/segmented-reader.mjs`). Four wire types
(`schemas/syntax/schema.sop`, version 3):

| Type | Keys |
| --- | --- |
| `syntax.clause` | `form` (imperative, declarative, interrogative, fragment, nonfinite), `verb`, `auxiliary`, `negation`, `subject`, `complement`, `modifier`, `discourse`, `ellipsis` |
| `syntax.nominal` | `head`, `dependent` |
| `syntax.relation` | `from`, `to`, `marker`, `negation`, `attachment` |
| `syntax.coordination` | `conjunct`, `conjunction` |

Three properties matter for the machine:

1. **Every word of the text stands in the circuit exactly once** (Rule 1, checked by `validateSyntax`). A valid
   circuit therefore never loses a number or a word. Punctuation is not in the circuit.
2. **Values are the words as written.** "48" is the string `"48"` under `dependent`; "half" is the string
   `"half"`. Nothing is interpreted.
3. **No reference is decided.** "she" stays `head="she"`. Which wire a pronoun means is left to a later layer.

## Which layer feeds the machine

soplang-nlu has two layers. Their own figures, from its README and `docs/semantic-goal/status-and-next.md`:

| Layer | Accepted by the judge | Note |
| --- | --- | --- |
| Syntax, brainVSS (default) | 97.4% of application messages, 87.9% of normal-text pieces; 78.6% at 21-40 words, 63.6% at 41 words or more | benchmark v4 of 2026-12-07; 654 ms median per text on one CPU thread |
| Semantic goal (rules) | flexible 90.3%, normal 56.0%, perfect 37.2%; references right 53.8% | paired total of 2026-12-11; a draft under work |

**Decision: WMem is fed by the syntax layer.** It is the measured, checked layer, and it is lossless. The
semantic-goal layer decides more (roles, references) but is right at the level an agent needs for about half
of the goals; its wires can be added to WMem later as extra evidence, not as the only input. The model learns
the step from syntax to operations itself, from traces.

## What the adapter does

```text
text ──wirevm/reading.py──▶ tools/read-problems.mjs ──▶ soplang-nlu (a strategy reads, validateSyntax accepts)
                │                                                   │
                └──── readings store ◀──── circuit, or none ◀───────┘ ──VM.load──▶ WMem
```

- `tools/read-problems.mjs` calls the reader of soplang-nlu for every text and writes the first valid circuit.
- `wirevm/reading.py` carries texts to it in batches and keeps each circuit with the name of its reader, so a
  text is read once: `readings/` in the repository for what the tests need, `runs/readings/` on a machine. The
  reader is chosen by `WIREVM_READER`; the checkout by `SOPLANG_NLU_ROOT`.
- `VM.load(sop)` puts the wires into WMem; a loader (`wirevm/tools/perceive.py`) then lifts every number word of
  a nominal into a `vm.num` wire with the nominal's head as unit.

Nothing in this repository writes syntax wires or analyses text: the micro-world and the teaching specs write
text, and their circuits are readings ([Core and tools](DS30-core-and-tools.md)).

*Measured* with the `spacy-direct` strategy of soplang-nlu (a dependency parse by spaCy, corrected by the
library and written as a circuit; it needs none of the library's trained models): 2,000 of 2,000 micro-world
texts read, every number lifted in the order of the text; 7,471 of 7,473 GSM8K training questions with a valid
circuit, every digit operand of the reference present in 93.4% of problems
([experiments](../../../experiments/README.md#g1-with-a-reader-of-soplang-nlu)). The tokeniser cuts "20,000" into
two words and keeps "22kg", "3rd" and "10:45" as one; `quantities()` in `wirevm/tools/perceive.py` handles these.

What this reader gets wrong is real: in "Dan gives Zoe 4 more cookies" it makes "Zoe" a dependent of "cookies";
in "There are 7 pencils" it makes "There" the subject. The model is trained on such circuits as they are.

**Not run:** the trained readers (brainVSS, rVSS, combVSS). Their models are outside the repository
(`SOP_NLU_LOCAL_DATA`) and were not available here. They are selected the same way
([Feasibility](../../../archive/docs/specs/DS/DS07-feasibility.md#fail-fast-gates)).

## What is missing between a circuit and a solvable problem

| Gap | Size | How it is closed |
| --- | --- | --- |
| Number words and implied numbers ("half", "twice", "a dozen", "per week") are words, not numbers | 65% of GSM8K solutions use one (*measured*, E2); the most frequent are 2 (26% of problems), 3, 4, 1, 100, 12, 60, 7 | `tool.kb-find` on a lexicon of number words and units ([KB](DS06-kb.md)) |
| Pronouns and repeated mentions are not tied | not measured here | Proposed: `tool.refer` and the other meaning steps ([Meaning in memory](../../../archive/docs/specs/DS/DS28-meaning.md)) |
| Sentence boundaries are not marked in the joined circuit | none lost | The model follows references between wires (`wirevm/model.py`) |
| A sentence read wrongly, or with no valid circuit | The judge rejects 12% of brainVSS's normal-text pieces and 36% of its pieces of 41 words or more (its README); how many of these have no valid circuit at all is not stated there | A wrong but valid circuit still holds every word: the model has to tolerate wrong structure. With no valid circuit, fall back to a flat circuit for that sentence (every word in one nominal): numbers stay usable, structure is lost |
| Long problems | GSM8K questions are several sentences; each is read alone | The reader already cuts; coverage per problem is what G1 measures |

## Found while wiring it

- **Import `lib/reader.mjs`, not the package root.** `lib/index.mjs` also loads the semantic-goal rules, which
  stop when the installed lexicon is absent.
- **Absolute paths.** 103 files under `strategies/` hold the path
  `/home/salboaie/work/sopworlds/soplang-nlu/`. Some are on the import path of brainVSS
  (`strategies/rvss/hierarchy-checks/v2/oracle2.mjs` imports `tests/benchmark/syntax/lib.mjs` by that path), so
  the trained readers start only in a checkout at exactly that location. On the DGX Spark: clone to the same
  path, or make these imports relative.
- **Models and Python.** brainVSS needs its model folder (49 MB) and a Python with PyTorch; the reader starts a
  Python worker.
