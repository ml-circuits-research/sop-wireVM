---
name: teach-twire
description: Teach the wirevm machine a new TWire (a typed tool call) end to end - write the TWire as a tool module and a small teaching spec of templates, then generate problems, discover and verify traces, check data quality, fine-tune the existing model, evaluate it and add verified examples to the benchmark, all on CPU with no LLM. Use when asked to add a TWire, teach the model a new tool or operation, or make training data for one.
---

# Teach the machine a new TWire

Your creative work is two files: the TWire (step 1) and its teaching spec (step 2). Everything after is
commands. Do not write problems, traces or training code by hand; do not edit `wirevm/teach/` to make a gate
pass; never lower a threshold. Background: `docs/specs/DS/DS29-teaching-a-twire.md`. Worked examples:
`schemas/teach/rem.sop` (remainder) and `schemas/teach/max.sop` (maximum).

What the tooling can teach: a TWire whose contract the machine can offer (`vm.candidates`). The model
(`wirevm/model.py`) is generic: a new TWire is one more symbol, nothing is written for it. Do not add hints,
features or checks for the new TWire anywhere; if the model cannot learn it from the data, the data or the
generic model must change, and that is a separate task: stop and say so.

## 1. Write the TWire (tool module and contract)

1. `schemas/tools/<short>.sop`: the contract, copied from `schemas/tools/rem.sop` with the name changed:
   `core.type`, one `core.slot` and one `tool.param` wire per parameter (`accepts=num`). `tool.param` is a closed
   type: no other keys.
2. `wirevm/tools/<name>.py`, as `wirevm/tools/remainder.py`:
   - `schema.add_file(...)` on the contract, then `register('tool.<name>', None, pure=..., fp=..., tier=3)`.
   - `pure(a, b)`: the value, or `None` where it is undefined (refuse rather than return nonsense; the search
     tries every pair of numbers).
   - `fp(a, b)`: the same in the field Z_P if the operation is a polynomial; otherwise a hash of the two
     arguments (`uninterpreted` in remainder.py), sorted first if the operation is symmetric.
   - `commutative=True` only if `pure(a, b) == pure(b, a)` always. `solve` only if b is unique given a and
     the result.
3. Check it loads: `python3 -c "from wirevm.twires import load_tools, TWIRES; load_tools('wirevm.tools.<name>'); print(TWIRES['tool.<name>'].params)"`.

## 2. Write the teaching spec (`schemas/teach/<short>.sop`)

Copy `schemas/teach/rem.sop` and replace its content. The wire types and every key are documented in
`schemas/teach/teach.sop`; read it once. A spec has:

| Part | How many | Rules |
| --- | --- | --- |
| `teach.spec` | 1 | `twire`, `plugin`, `max_ops=2` (longest trace searched; 3 is slow without `solve`), `twins=3`, `contrast=0.4`, `distractor=0.3` |
| `teach.words` | one per word slot | `from=NAMES/ITEMS/BOXES` (wirevm/toy.py) or `values=`; `test=` two or three items never used in training (at least for names and things) |
| `use=true split=train` templates | 2 to 4 | different wordings; at least one with two steps (the TWire applied to a computed number) |
| `use=false split=train` contrast templates | 2 to 4 | the same sentences with another question, or the TWire's cue words where the TWire is wrong; each must be solvable with `tool.add/sub/mul/div` or by halting on a number |
| `split=test` templates | 1 use, 1 contrast | a wording never trained on |
| `split=probe` templates | 0 to 3 | problems that break a shortcut you suspect (see 2.4); answered only, never trained, never gated |
| `teach.seed` | 3 to 6 | written out in full by hand, answer worked out by hand; of train templates; cover both roles |

Rules that the gates will otherwise teach you the hard way:

1. **The answer formula must not use the TWire's code.** Write it from the meaning: `x - y * floor(x / y)`,
   not a call. The pipeline labels problems with the formula and finds traces with the TWire, so a bug in
   either shows up as a mismatch.
2. **Ranges decide whether twins can separate.** Twins draw the numbers again from the same ranges. Use wide
   ranges (two-digit numbers). If the TWire returns one of its arguments (max, min) or the result can equal a
   simple combination on some numbers, add `flip=` (a condition the first twin must invert, e.g.
   `flip="x > y"`) or a `require=` that excludes the coincidence.
3. **A contrast's answer must differ from the TWire's answer** on every allowed number set (`require=`),
   or the twins cannot tell them apart and the problem is dropped (`rem.sell` needs `x > 2 * y`).
4. **Do not let one number property separate the roles.** If every use problem has a property no contrast
   has (rem: "b does not divide a"), the model learns the property, not the question. Let the property vary
   inside each role, and write a probe that holds it fixed.
5. A sentence is its text only (`text=`, with slots). Its circuit is what soplang-nlu reads from the text;
   you write no clause, no nominal. Write plain sentences the reader can read, and put each number next to
   the thing it counts (`{x} {things}`): the machine lifts numbers from nominals. Texts with no valid circuit
   are dropped and counted (gate `read_by_soplang_nlu`, at least 95%).
6. Questions the model cannot answer for reasons unrelated to the TWire do not belong in training. The model
   has learned nothing about a word it never saw, so an unseen word in a use template mostly fails. Put such
   templates under `split=probe` with a comment saying why.

## 3. Run

Use a work directory under `runs/` (ignored by git). The whole pipeline, with the learning curve on two seeds
and the benchmark update, in about two minutes on one core. Texts are read by soplang-nlu the first time
(`SOPLANG_NLU_ROOT` must name a checkout; Python needs spaCy and `en_core_web_sm` for the default reader) and
kept under `runs/readings/`:

```sh
python3 -m wirevm.teach run schemas/teach/<short>.sop --report experiments/e6_teach/results/<short>.json
```

Step by step (same work directory, `runs/teach/<short>` by default), when you are iterating on the spec:

```sh
python3 -m wirevm.teach generate schemas/teach/<short>.sop     # problems, twins; fails on a spec error
python3 -m wirevm.teach discover --work runs/teach/<short>     # traces; prints dropped, by reason and template
python3 -m wirevm.teach check --work runs/teach/<short>        # data gates
python3 -m wirevm.teach finetune --work runs/teach/<short>     # from the saved base model, with replay
python3 -m wirevm.teach evaluate --work runs/teach/<short>     # before/after, evaluation gates
python3 -m wirevm.teach show --work runs/teach/<short> --split test_words   # what the model got wrong
python3 -m wirevm.teach curve schemas/teach/<short>.sop        # learning curve and ablations, two seeds
python3 -m wirevm.teach bench-add --work runs/teach/<short>    # verified held-out examples into benchmarks/teach/
python3 -m wirevm.teach bench-check                            # every benchmark example replays
python3 -m unittest discover -s tests -p 'test_*.py'
```

Iterate with `generate`, `discover`, `check` until the data gates pass (seconds each); only then `run`.

## 4. When a gate fails

Read the gate's `if_it_fails` text, then `discover.json` (`dropped`, `dropped_by_template`) or the failures
(`show`). Fix the spec (or the TWire), never the threshold.

| Gate | Usual cause | Fix |
| --- | --- | --- |
| `seeds_agree` | a template renders other words than your seed, or the formula is wrong | compare the seed text with `generate`'s output; fix template, formula or seed |
| `seeds_traced`, `traces_kept` | formula not reachable in `max_ops` steps; the TWire's `pure` refuses valid inputs; the TWire is wrong | run the seed by hand: `python3 -c "from wirevm.twires import TWIRES; ..."`; fix the TWire |
| `use_problems_solvable_without_the_twire` | twins too similar (narrow ranges, the larger number always first) | widen ranges, add `flip=` |
| `contrast_problems_solvable_with_the_twire` | the contrast's answer equals the TWire's answer on some numbers | `require=` that excludes them |
| `held_out_words_in_train` | a `test=` item is also in a fixed text or a `from=` list used by another slot | choose other test items |
| `contrast_share_off_by`, `smallest_template_share` | a template drops most of its problems | see `dropped_by_template` |
| `top_argument_pattern_share`, `answer_at_one_position_share` | the TWire is always called on the same positions, or the answer is always the n-th number | add a template with another order, a two-step template, or keep `distractor` |
| `*_use_solved` low | too few examples, or the cue is a word the model has not seen | add a use template whose wording is closer to the test wording; look at `show` |
| `*_contrast_solved` low with `contrast_called` 0 | the model does not misuse the TWire but cannot answer the contrast for another reason | rule 2.6: move it to `split=probe`, say why in a comment, record the stopped report |
| `*_contrast_called` high | the model calls the TWire where it should not | more or closer contrast templates |
| `old_families_lost_points` | old skills lost | keep `--replay 1` (default); never fine-tune without replay |
| `bench-add` refuses | an example's trace does not replay | the TWire changed after `discover`; run from `generate` again |

If two fixes of the spec do not make a gate pass, stop and report the gate, its value and what you tried.

## 5. Finish

1. All tests pass (`python3 -m unittest discover -s tests -p 'test_*.py'`); add the new TWire to
   `tests/test_teach.py` in the same way as tool.max (a small `run_small` call), and to `forget_plugins`. The tests run on
   readings kept in the repository: after adding yours, run `python3 -m wirevm.reading` with `SOPLANG_NLU_ROOT`
   set, which runs the tests and keeps the readings they asked for in `readings/tests.jsonl.gz`.
2. Commit: the tool module, the contract, the spec, the report under `experiments/e6_teach/results/`, and
   `benchmarks/teach/` (small: at most 60 examples per TWire). Not `runs/`.
3. Report, from the JSON report: the data gates, `evaluate.after` against `evaluate.before`, the curve at
   10/50/200 for both seeds, the held-out wording and probe numbers (they are the honest limits), and every
   spec change you made because of a gate.
