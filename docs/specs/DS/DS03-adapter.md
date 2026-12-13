[Specifications](../README.md) › DS03 The adapter

# The adapter: from soplang-nlu to working memory

> **DS03.** The adapter is built; the trained readers of soplang-nlu were not run here.
> **Requirements:** [UR-02](../UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu) · **Functions:** [FS-05](../FS.md#fs-05-reading-natural-language-into-wires) · **Qualities:** —

## Abstract: the request, in the owner's words

> "Analyse soplang-nlu. The system uses the syntactic analysis of soplang-nlu to formalise natural language into SOP Lang wires." ([UR-02](../UR.md#ur-02-natural-language-formalised-by-the-syntactic-analysis-of-soplang-nlu))

This page: what soplang-nlu returns, exactly; how it becomes WMem; what is missing; and what had to be found
out to run it elsewhere. Read from soplang-nlu at commit cebe683 (2026-12-11). Code: `tools/read-problems.mjs`,
`VM.load` in `wirevm/vm.py`.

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
problems.jsonl ──tools/read-problems.mjs──▶ circuits.jsonl ──VM.load──▶ WMem
   {id, question, ...}        (Node, soplang-nlu's reader)      {..., sop, reader: {valid, error, ms}}
```

- `tools/read-problems.mjs` calls the reader for every text and writes the first valid circuit.
- `VM.load(sop)` puts the wires into WMem and lifts every number word of a nominal into a `vm.num` wire with
  the nominal's head as unit.

*Checked:* the adapter runs through soplang-nlu's real `createReader` (sentence cutting, renaming,
`validateSyntax`) with a stand-in strategy that writes a flat circuit from soplang-nlu's own tokeniser
(`tools/flat-reader.mjs`): all 7,473 GSM8K training questions come back with a valid circuit, and in 99.7% of
them every operand that the question writes in digits becomes a `vm.num` wire
([experiments](../../../experiments/README.md#g1-script-with-the-stand-in-reader)). The tokeniser cuts "20,000"
into two words and keeps "22kg", "3rd" and "10:45" as one; `quantities()` in `wirevm/vm.py` handles these.

**Not run:** the trained readers. Their models are outside the repository (`SOP_NLU_LOCAL_DATA`) and were not
available here, so no number on this page comes from a real reading of a problem by brainVSS. That is gate G1
([Feasibility](DS07-feasibility.md#fail-fast-gates)).

## What is missing between a circuit and a solvable problem

| Gap | Size | How it is closed |
| --- | --- | --- |
| Number words and implied numbers ("half", "twice", "a dozen", "per week") are words, not numbers | 65% of GSM8K solutions use one (*measured*, E2); the most frequent are 2 (26% of problems), 3, 4, 1, 100, 12, 60, 7 | `tw.kb-find` on a lexicon of number words and units ([KB](DS06-kb.md)) |
| Pronouns and repeated mentions are not tied | not measured here | Proposed: `tw.refer` and the other meaning steps ([Meaning in memory](DS28-meaning.md)) |
| Sentence boundaries are not marked in the joined circuit | none lost | The model groups wires by their references (`Featurizer.static`) |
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
