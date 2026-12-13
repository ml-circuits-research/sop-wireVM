[Vision](README.md) › Teaching a TWire

# Teaching a TWire: from a small spec to a fine-tuned model and benchmark examples

This page: how a coding agent teaches the machine one new TWire with the skill `teach-twire` and the package
`wirevm/teach/`; the pipeline step by step; the spec format, with the real example; the data-quality gates and
their thresholds; what was measured on two new TWires (`tw.rem`, `tw.max`): learning curves, regression on the
old families, ablations; where a language model or an agent is needed and where not; and the limits. Code:
`wirevm/teach/`; skill: `.claude/skills/teach-twire/SKILL.md`; results: `experiments/e6_teach/results/`.

## In one paragraph

The agent writes two things: the TWire (a plugin of about 20 lines and its contract wires) and a teaching spec
(about 60 lines of SOP wires: templates whose sentences need the TWire, contrast templates that look alike and
must not use it, word slots, number ranges, an answer formula and a twin rule per template, and a few problems
worked out by hand). One command then generates problems in the micro-world's circuit form, finds each one's
trace with the existing search, keeps only traces that replay to the answer and to the twins' answers, runs
20 data gates, fine-tunes the existing model with a replay of old examples, evaluates it in closed loop before
and after, draws a learning curve on two seeds with ablations, and appends verified held-out examples to
`benchmarks/teach/`. No language model is called; the run takes about two minutes on one CPU core.

## The skill

| What | Where |
| --- | --- |
| The procedure an agent follows | `.claude/skills/teach-twire/SKILL.md` (Claude Code project skill; `AGENTS.md` points other agents to it) |
| The tooling | `wirevm/teach/`: `spec.py` (spec, generation), `formula.py` (answers), `data.py` (discovery, data gates), `train.py` (base model, fine-tuning, evaluation), `bench.py` (benchmark), `pipeline.py` (steps, curve, `run`), `__main__.py` (command line) |
| The spec's wire types | `schemas/teach/teach.sop` |
| Two worked examples | `schemas/teach/rem.sop` with `wirevm/plugins/remainder.py`; `schemas/teach/max.sop` with `wirevm/plugins/maximum.py` |
| Test | `tests/test_teach.py`: a small run of the whole pipeline for both TWires (about 30 seconds), a wrong hand answer and a wrong TWire stopping it, the committed benchmark replaying |

What it can teach today: a TWire with two number parameters that computes a number. M0 offers such a TWire on
every pair of numbers; `Featurizer.add` gives it a feature number after all existing ones, so the trained
weights stay valid. A TWire with other parameters needs work in `wirevm/policy.py` first.

## The pipeline

| # | Step | Command | Reads → writes (work directory, `runs/teach/<spec>/` by default, ignored by git) |
| ---: | --- | --- | --- |
| 1 | Write the TWire and its contract | (the agent) | `wirevm/plugins/<name>.py`, `schemas/plugins/<name>.sop` |
| 2 | Write the spec | (the agent) | `schemas/teach/<name>.sop` |
| 3 | Generate | `python3 -m wirevm.teach generate schemas/teach/rem.sop` | spec → `data.json`: problems of five splits, each with three twins |
| 4 | Discover | `python3 -m wirevm.teach discover --work runs/teach/rem` | `data.json` → traces in `data.json`, `discover.json` (kept, dropped by reason and template) |
| 5 | Check | `python3 -m wirevm.teach check --work runs/teach/rem` | → `gates.json`; a failing gate stops with what to look at |
| 6 | Base model | `python3 -m wirevm.teach base --work runs/teach/rem` | → `base-seed1.npz`: M0 trained on the 13 micro-world families; stands for "the model that exists" |
| 7 | Fine-tune | `python3 -m wirevm.teach finetune --work runs/teach/rem` | base + new examples + as many old ones (replay) → `model.npz` |
| 8 | Evaluate | `python3 -m wirevm.teach evaluate --work runs/teach/rem` | → `evaluate.json`: before and after, evaluation gates |
| 9 | Learning curve | `python3 -m wirevm.teach curve schemas/teach/rem.sop` | → `curve.json`: 10 to 500 new problems, two seeds, three variants |
| 10 | Benchmark | `python3 -m wirevm.teach bench-add --work runs/teach/rem` | → `benchmarks/teach/tw-rem.jsonl`, `manifest.json` |
| all | Run everything | `python3 -m wirevm.teach run schemas/teach/rem.sop --report experiments/e6_teach/results/rem.json` | one JSON report; stops at the first failing gate |

`show --split test_wording` lists held-out problems the fine-tuned model gets wrong, with the calls it made;
`bench-check` replays every benchmark example.

### Splits

| Split | Templates | Words | What it measures |
| --- | --- | --- | --- |
| `train` | `split=train`, both roles | training items | the examples |
| `test_numbers` | `split=train` | training items | other numbers only |
| `test_words` | `split=train` | `test=` items only (names, things, containers never in a training problem) | other word choices |
| `test_wording` | `split=test` | training items | a wording never trained on |
| `probe` | `split=probe` | training items | problems written to break a suspected shortcut; answered only, no twins, never gated |

## The spec

SOP wires, parsed with `wirevm/sop.py`; the types are declared in `schemas/teach/teach.sop` like any other
contract. SOP was chosen over JSON because a sentence's circuit is itself a list of wire fields (verb,
subject, complement, relation), the repository's other declarative files are wires (`schemas/import/skw-numbers.sop`),
and one line per template or sentence stayed readable. Excerpt of `schemas/teach/rem.sop`:

```sop
@rem teach.spec twire="tw.rem" plugin="wirevm.plugins.remainder" max_ops=2 twins=3 contrast=0.4 distractor=0.3
@rem.w.things teach.words of=$rem slot="things" from=ITEMS test="shells beads pebbles"
@rem.w.box teach.words of=$rem slot="box" from=BOXES test="tin/tins basket/baskets"

# needs tw.rem: "Ana has 24 apples. Each box holds 5 apples. Ana fills as many boxes as possible. How many apples are left over?"
@rem.box teach.template of=$rem use=true split=train numbers="x=10..99 y=3..9" answer="x - y * floor(x / y)"
@rem.box.1 teach.sentence of=$rem.box text="{A} has {x} {things}." verb="has" subject="{A}" complement="{x} {things}"
@rem.box.2 teach.sentence of=$rem.box text="Each {box} holds {y} {things}." verb="holds" subject="Each {box}" complement="{y} {things}"
@rem.box.3 teach.sentence of=$rem.box text="{A} fills as many {box.2} as possible." verb="fills" subject="{A}" complement="as many {box.2}" modifier="as possible"
@rem.box.q teach.sentence of=$rem.box text="How many {things} are left over?" verb="are" subject="How many {things}" modifier="left over"

# contrast, "left over" without groups: a subtraction; x > 2y, or x - y is also x left over y
@rem.sell teach.template of=$rem use=false split=train numbers="x=10..99 y=2..45" require="x > 2 * y" answer="x - y"

# a seed: written out and worked by hand
@rem.seed.1 teach.seed of=$rem.box words="A=Ana things=apples box=box/boxes" numbers="x=24 y=5" answer=4 text="Ana has 24 apples. Each box holds 5 apples. Ana fills as many boxes as possible. How many apples are left over?"
```

| Wire | Holds |
| --- | --- |
| `teach.spec` | the TWire, its plugin, the longest trace searched, twins per problem, the contrast share, the distractor share |
| `teach.words` | a word slot: items from a micro-world list or written out; `box/boxes` gives `{box}` and `{box.2}`; `test=` items never trained on |
| `teach.template` | role (`use`), split, number ranges, `require` (a condition), `answer` (a formula), the twin rule: `vary` (which numbers a twin draws again; all by default) and `flip` (a condition the first twin must invert, e.g. `x > y` for a maximum); `like` reuses another template's sentences |
| `teach.sentence` | the text with slots, and its circuit: one clause (`verb`, `subject`, `complement`, `modifier`, `auxiliary`, `before`) and relations (`rel="among: {y} friends"` from the clause, `crel` from the complement). A phrase's last word is its head, the words before it its dependents, as `wirevm/toy.py` writes them |
| `teach.seed` | a problem written out in full with its answer worked by hand; the template must render exactly this text, the formula must give this answer, the search must find a trace |

**The answer never comes from the TWire's code.** It comes from the template's formula, evaluated by
`wirevm/teach/formula.py` (numbers, slots, arithmetic, comparisons, `floor`, `max`, …; nothing else). The
trace comes from the search with the TWire. A bug in either shows up as a mismatch, and the data gates stop:
`test_a_wrong_twire_cannot_label_its_own_data` registers a wrong `tw.rem` (integer division) and checks that
the seeds and most problems then have no trace.

Problems are circuits of the same form as the micro-world's, built with `toy.nom`, `toy.clause`, `toy.rel`,
`toy.assemble` and its distractor sentences (`toy.s_age`, `toy.s_weighs`); generation is deterministic by seed.

## Discovery

For each problem: the existing search (`search.discover`, up to `max_ops` operations over the core TWires and
the new one), plus traces that halt on a number already in memory; then only the traces that give every
twin's answer on the twin's numbers. A problem is kept when exactly one cheapest trace is left, that trace
agrees with the template's role (uses the TWire for `use=true`, not for a contrast), and, compiled to calls,
it replays on a fresh machine to the answer and on each twin's machine to the twin's answer. Everything else is
dropped and counted by reason.

A TWire that is not a polynomial (remainder, maximum) has no exact counterpart in the field of the
fingerprints; its `fp` is a hash of its two arguments (an unknown function). The search then keeps some equal
traces twice, never merges two different ones. Without `solve`, the last level of the search is enumerated
instead of looked up; at `max_ops=2` that costs about 4 ms per problem (*measured*: 2.3 s for 1,050 problems).

## The gates

Data gates (`wirevm/teach/data.py`), on the training split unless said otherwise. The thresholds are round
numbers chosen when each gate was written and not changed after. Not every gate existed from the start: the two
"solvable with / without the TWire" gates replaced a stricter check that failed whenever a single problem's
twins happened to agree with a shortcut (those problems are now dropped and counted), and the evaluation gates
on `test_words` and on `contrast_called` were added after the first measurements; all reported runs used the
gates as listed here.

| Gate | Needs | Guards against |
| --- | --- | --- |
| `seeds_agree` | = 1.0 | a template or formula that does not say what the agent meant |
| `seeds_traced` | = 1.0 | a TWire or formula that cannot reach a hand-worked answer |
| `seeds_written` | ≥ 3 | no hand-checked anchor |
| `circuit_in_text` | = 1.0 (all splits) | a circuit holding a word its text does not |
| `duplicate_texts` | = 0 (all splits) | the same problem twice, or in train and test |
| `held_out_words_in_train` | = 0 | a `test=` word leaking into training |
| `held_out_wording_problems` | ≥ 1 | no wording held out |
| `traces_kept` | ≥ 0.95 | many problems without one verified trace |
| `kept_traces_replay` | = 1.0 (all splits) | a trace that no longer replays to the answer and to every twin's answer |
| `use_problems_solvable_without_the_twire` | ≤ 0.05 | twins too alike to rule out a trace without the TWire |
| `contrast_problems_solvable_with_the_twire` | ≤ 0.05 | a contrast that is in fact a problem for the TWire |
| `twire_in_kept_use_traces`, `twire_in_kept_contrast_traces` | = 1.0, = 0 | a kept trace contradicting its role (a bug in the tooling) |
| `contrast_share_off_by` | ≤ 0.1 | contrasts lost in discovery |
| `smallest_template_share` | ≥ 0.5 / number of train templates | a template that contributes nothing |
| `twire_calls_in_train` | ≥ 10 | too few uses |
| `top_argument_pattern_share` | ≤ 0.8 | the TWire always called on the same positions (first and second number) |
| `fewest_distinct_values_of_a_parameter` | ≥ 5 | a parameter that is almost always the same value |
| `top_value_pair_share` | ≤ 0.1 | the same arguments recurring |
| `answer_at_one_position_share` | ≤ 0.75 | the answer mostly being the n-th number of the text (a model could learn to halt there) |

Evaluation gates (`wirevm/teach/pipeline.py`), closed loop, on `test_numbers` and on `test_words`: problems
that need the TWire solved ≥ 90%, contrast problems solved ≥ 90%, contrast runs that call the TWire ≤ 5%; and
the old families lose at most 2 points. Held-out wording and probes are reported, not gated: M0 gives an unseen
word no weight, so they measure the model's limits more than the data.

## What was measured

Commands (each about two minutes; numbers below are from these files):

```sh
python3 -m wirevm.teach run schemas/teach/rem.sop --report experiments/e6_teach/results/rem.json
python3 -m wirevm.teach run schemas/teach/max.sop --report experiments/e6_teach/results/max.json
```

Each run: 600 generated training problems, 150 per held-out split, 100 probes, seed 1 for the final model;
the curve uses seeds 1 and 2 (data, base model and fine-tuning all drawn again). "Examples" below are
problems; each gives about 2.2 training steps; the first five of any count are the seeds written by hand.

### Data

*Measured* (`rem.json`, `max.json`):

| | tw.rem | tw.max |
| --- | ---: | ---: |
| Training problems kept / generated | 590 / 600 | 598 / 600 |
| Dropped, all for "the twins leave several cheapest traces" | 10 (9 of them the two-step template) | 2 |
| Problems where another function, no more expensive, reached the answer (removed by the twins) | 163 | 374 |
| All 20 data gates | pass | pass |
| Generate + discover + check | 3.9 s | 3.7 s |

### Before and after, final model (590 or 598 new problems, as many old ones replayed)

*Measured*, closed loop, solved %:

| Split | tw.rem before | tw.rem after | tw.max before | tw.max after |
| --- | ---: | ---: | ---: | ---: |
| test_numbers, needs the TWire | 1.2 | 100 | 0 | 100 |
| test_numbers, contrast | 20.9 | 100 | 78.1 | 100 |
| test_words, needs the TWire | 0 | 100 | 0 | 100 |
| test_words, contrast | 17.3 | 100 | 55.0 | 100 |
| test_wording, needs the TWire | 0 | **74.4** | 0 | **0** |
| test_wording, contrast | 0 | 100 | 100 | 100 |
| old families (13, 400 problems) | 99.8 | 99.8 | 99.8 | 99.8 |
| old-family runs that call the new TWire | — | 0 | — | 0 |

### Learning curve

*Measured* (`curve` in the same files), held-out numbers, problems that need the TWire / contrast problems,
seed 1 · seed 2:

| New problems | tw.rem | tw.max |
| ---: | --- | --- |
| 10 | 94.0 / 92.5 · 94.9 / 94.1 | 100 / 100 · 100 / 100 |
| 20 | 94.0 / 100 · 92.9 / 100 | 100 / 100 · 100 / 100 |
| 50 | 100 / 100 · 99.0 / 100 | 100 / 100 · 100 / 100 |
| 100 | 100 / 100 · 100 / 100 | 100 / 100 · 100 / 100 |
| 200 | 100 / 100 · 100 / 100 | 100 / 100 · 100 / 100 |
| 500 | 100 / 100 · 100 / 100 | 100 / 100 · 100 / 100 |

Held-out word choices follow the same curve (tw.rem: 88.8 · 98.9 at 10, 100 from 50 on; tw.max 100 from 10
on). Held-out wording does not:

| New problems | 10 | 20 | 50 | 100 | 200 | 500 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| tw.rem, test_wording, needs the TWire (seed 1 · 2) | 54.4 · 64.4 | 62.2 · 57.5 | 76.7 · 58.6 | 68.9 · 71.3 | 64.4 · 77.0 | 68.9 · 73.6 |
| tw.max, the same | 22.2 · 60.4 | 22.2 · 40.7 | 15.6 · 14.3 | 0 · 2.2 | 0 · 0 | 0 · 0 |

On the tw.max held-out wording ("How many shells are in the bigger collection?") the fine-tuned model never
calls tw.max from 100 examples on: more examples of the trained wordings make it surer of them, not of a new
one.

### Ablations

*Measured*, same files, held-out numbers:

| Variant | tw.rem | tw.max |
| --- | --- | --- |
| Without replay of old examples: old families solved (base 99.8), at 10 → 500 new problems | seed 1: 98.2, 97.2, 93.5, 95.8, 94.0, 92.5; seed 2: 99.0 … 93.5 | seed 1: 97.0 … 98.0; seed 2: 98.8 … 94.5 |
| With replay (1 old per new) | 99.5 to 99.8 at every size, both seeds | 99.5 to 99.8 |
| Without contrast problems: contrast solved | 0 to 13.4%; the TWire is called in 67 to 100% of contrast runs | 0 to 6.1%; called in 83 to 100% |
| With contrast problems | 92.5 to 100% from 10 problems on; called in 0 to 7.5% | 100%, called 0% |

Without replay, old problems are lost although the new TWire is never called on them (0%): the loss is drift of
shared weights, not misuse. Without contrast problems, the model calls the new TWire on everything that looks
like its problems.

### Two findings that changed the specs

| What | How it was found | Change | Files |
| --- | --- | --- | --- |
| In the first tw.rem spec every remainder problem had `x % y != 0` and every division contrast came out even; M0 has a "b divides a" feature. Held-out wording was 97.3% solved; the probe "held-out wording, comes out even, answer 0" was 0%. The 97.3% rested on divisibility | the probes `rem.even`, `rem.rowseven` | divisibility now varies inside the remainder templates. Held-out wording fell to 74.4%, the honest number; the probe on held-out wording is still 0%, on the trained wording 100% | `experiments/e6_teach/rem-v1-confounded.sop`, `results/rem-v1-confounded.json` |
| The contrast "How many marbles does Max have?" (halt on the named person's number) was solved 0% after training: M0 has no feature that ties a name in the question to a sentence's subject, so both numbers look the same to it. The run stopped at the evaluation gate (contrast solved 74.3%; the TWire was called on 0% of contrasts) | the evaluation gate, then `show` | the template moved to `split=probe` with a comment; not trained, still measured (0%) | `experiments/e6_teach/max-v1-named-contrast.sop`, `results/max-v1-stopped.json` |

The data gates caught three spec errors while the specs were written, before any training: twins drawn from
narrow ranges that all agreed with `z - x` (rem, two-step template); a subtraction contrast whose answer
equalled the remainder when y > x / 2; and a maximum template where the third number was nearly always the
larger, so "halt on it" fitted every twin (fixed with `flip=`).

### Time

*Measured* on one core: data steps 4 s; base model 2.3 s; fine-tuning on 590 + 590 problems 4.4 s; evaluation
before and after (1,250 closed-loop runs) 5.5 s; the curve (36 fine-tunings with evaluation) about 110 s. The
unit test runs a small version of everything in about 30 s.

## So: hundreds, not tens of thousands?

On this micro-world, yes, and fewer: 20 to 50 problems (45 to 110 steps) with contrasts reach 93 to 100% on
held-out numbers and word choices for both TWires. But that answers only "same wording, other numbers and
words". For a wording the model never saw, more examples of the same templates did not help (tw.rem stayed
at 55 to 77%; tw.max fell to 0). With M0 the count that matters is the number of wordings covered, not the
number of examples per wording.

## Where a language model or an agent is needed

| Step | Who | Why |
| --- | --- | --- |
| The TWire's code and contract | coding agent (or a person) | it is new code |
| The spec: templates, contrasts, ranges, formulas, twin rules, seeds | coding agent | the only creative part; also the part whose mistakes the gates catch |
| Fixing a spec after a gate | coding agent | reading `discover.json`, `show` |
| Generation, discovery, verification, gates, fine-tuning, evaluation, curve, benchmark | nobody: commands, CPU, numpy | deterministic by seed |

No language model is called by anything here. An LLM could propose more wordings for the templates (the
limit found above); each would still enter as a template, so its problems are labelled by the formula and
its traces verified by replay.

## Limits

- **Template data is narrow.** Every problem is one of a few sentence frames with names, things and numbers
  swapped. The gates check the data's internal consistency (traces, twins, splits, argument variety); they
  cannot check that the frames resemble the problems real users write.
- **M0 knows only words it saw.** An unseen word has no weight, so a new wording is solved only as far as the
  remaining features happen to fit (74.4% and 0% above). M0 also sees no names: it cannot answer "how many
  does Max have?" when two people have numbers.
- **The circuits are written by the templates, not read.** Nothing here was run on circuits that soplang-nlu
  read from text, nor on text written by anyone but the spec's author. The damage test of E1 does not cover
  this either.
- **Probes found one shortcut; others may remain.** The contrast templates are what the agent thought of. A
  feature that separates the roles in all generated data (as divisibility did) is invisible to the data gates;
  only a probe written for it shows it.
- **Only two-number TWires that compute a number.** Other signatures need M0's featurizer extended.
- **The benchmark is small** (24 held-out examples per TWire) and drawn from the same templates.

## What follows from this (review, 2026-12-13)

The measured limit is wordings, not examples. Three ways to get more wordings, cheapest first, none tried yet:

| Source of wordings | Cost | How it stays honest |
| --- | --- | --- |
| The English language world of sop-knowledge-worlds (`w.lang.en`: 513 frames, 421 alternations) and the library's realiser: the same content said in the ways the grammar allows | CPU | each variant is a template: formula, twins, gates as above |
| Wordings mined from real problems (GSM8K questions whose steps use the same operation), turned into templates by the coding agent | the agent's time, once per TWire | the same; and the real problem itself is a held-out test |
| A language model proposing paraphrases of a template | an LLM call per template, not per example | the same |

And two changes to the model, each an experiment of [the plan](08-plan.md#decide-first-experiments-that-choose-between-alternatives): word vectors or a small
encoder, so that an unseen word is near a seen one (D10, measured by this page's held-out-wording column); and the
owner of a number as an explicit wire (`tw.refer`, `m.fact`, D2), since M0's features leave out whose number a
quantity is (the 0% on "how many does Max have").

For "hundreds of examples" to hold on real text, these would have to be true: the reader turns real phrasings
into circuits close enough to the templates' circuits; the model knows words it did not see in the new
examples (word vectors or a pretrained encoder, [The model](05-model.md#which-student)), or the templates
cover the wordings users write, perhaps proposed by an LLM from real problems and verified as above; contrasts
cover the near misses that occur in real data, and probes are written for the features that could separate the
roles; and the evaluation includes problems written by other people, read by soplang-nlu.
