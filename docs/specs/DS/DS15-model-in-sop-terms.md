[Specifications](../README.md) › DS15 The model in SOP terms

# The model, step by step, in SOP terms

> **DS15.** Explains M0, now archived, in SOP terms.
> **Requirements:** [UR-22](../UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values), [UR-07](../UR.md#ur-07-self-learning-from-problems-and-solutions), [UR-16](../UR.md#ur-16-a-small-fast-efficient-model-not-necessarily-an-llm), [UR-23](../UR.md#ur-23-the-why-and-the-basis-of-a-decision-without-metaphors), [UR-21](../UR.md#ur-21-training-and-operation-explained-for-programmers) · **Functions:** [FS-07](../FS.md#fs-07-training-the-model-on-verified-steps), [FS-21](../FS.md#fs-21-saying-why-a-call-was-chosen) · **Qualities:** [NFS-12](../NFS.md#nfs-12-documentation-for-programmers-in-sop-lang-terms-with-the-why-in-english-on-the-gamp-model)

## Abstract: the request, in the owner's words

> "I did not quite understand. SOP Lang has wire types, wire ids, typed keys and values. Say in these terms how they get into the model and how they are decoded. The tool wires have an associated schema that describes what wires they receive. Is this your understanding too?" ([UR-22](../UR.md#ur-22-in-sop-lang-terms-wire-types-wire-ids-typed-keys-values))

> **About the model on this page.** This page explains M0, the first model, which looked at a list of hints written by hand. M0 is no longer part of the machine: it is kept in `experiments/baseline_m0/policy_m0.py` only to reproduce experiments E1 to E7. The machine's model is now `wirevm/model.py`, which looks at whole wires as vectors and knows no key or wire type ([Three architectures](DS32-three-architectures.md)). What this page says about the machine, the list of legal calls and training on verified steps still holds; what it says about features and hints describes M0.

This page: exactly how wires (types, ids, keys, values, references) become the model's input, how a score
becomes a call with wire references, and how large the model is and why. No step is skipped. Code:
`experiments/baseline_m0/policy_m0.py` (`Featurizer.static`, `describe`, `featurize`; `Policy`). Example data: output of
`python3 experiments/e1_toy/walkthrough.py`.

Pages [12](DS12-training.md) and [13](../../../archive/docs/specs/DS/DS13-solving.md) tell the same story from the side of training and of
solving; this one follows the data.

## 0. Terms

A wire is `@id type key=value key=value …`. A value is a string (`"shelves"`), an atom (`declarative`, `3`) or
a reference to another wire by its id (`$w5`). The type says which keys are allowed and what kind of value
each takes (schema). A key may repeat (`dependent="How" dependent="many"`).

## 1. What the model can see: working memory, and nothing else

At every step the model is given the machine `vm` and reads only:

| Read | What it is |
| --- | --- |
| `vm.wmem` | the wires in working memory: the problem's `syntax.*` wires, the `vm.num` wires of its numbers, KB wires brought by `tool.kb-find`, CTXT wires brought by `tool.ctx-find`, wires derived by calls, and what is in force |
| `vm.trace` | the calls made so far in this run |

It does **not** read the KB or CTXT. What is there reaches the model only after a call has copied it into
working memory. This is what "contextual" means here: the model's input is the current content of WMem, and it
changes after every step. (Wires in force are in WMem; today only the checks of [Thinking](DS10-thinking.md)
use them, the model's features do not.)

## 2. Step A: list the candidate calls

Before anything is scored, the machine's side lists every call that is allowed now (`VM.candidates`). What a
parameter accepts is read from the schema, from `tool.param` wires
([Why this call](DS16-why-this-call.md#1-contracts-what-the-menu-is-built-from)). For each TWire the model was
configured with, every combination of WMem wires whose kind fits the TWire's typed parameters:

| TWire | Parameters | Candidates |
| --- | --- | --- |
| `tool.add`, `tool.mul` | `a`, `b`: wires that carry a number | every unordered pair of number wires |
| `tool.sub`, `tool.div` | the same | every ordered pair |
| `tool.halt` | `answer`: a number wire (or a fact wire, if configured) | every such wire |
| `tool.kb-find`, `tool.ctx-find`, `tool.deduce` | `about`: a nominal | every `syntax.nominal` not yet asked about |

The result is a Python list. Each entry is a TWire name and a mapping from parameter key to **wire id**:

```python
calls = [
  ('tool.add', {'a': 'q1', 'b': 'q2'}),
  ('tool.add', {'a': 'q1', 'b': 'q3'}),
  …
  ('tool.mul', {'a': 'q1', 'b': 'q2'}),
  …
  ('tool.halt', {'answer': 'q1'}),
  …
  ('tool.kb-find', {'about': 'w10'}),
]                                   # 30 entries at step 1 of the Eva problem
```

**The ids are decided here, by enumeration, before the model is involved.** Every entry is a call the machine
accepts (`tests/test_policy.py` checks this).

## 3. Step B: describe each wire by following references

The model never sees an id. A number wire is described by the key–value pairs reached from it by following
references. The paths are fixed in code (`Featurizer.static` and `describe`). For `q2` of the Eva problem:

```sop
@q2 vm.num value=3 of=$w6 unit="buttons"
@w6 syntax.nominal dependent="3" head="buttons"
@w5 syntax.clause form=declarative verb="are" subject=$w4 complement=$w6
@w7 syntax.relation marker="in" from=$w6 to=$w8
@w8 syntax.nominal dependent="each" head="shelf"
```

| Path from `q2` | Reached key = value | Word |
| --- | --- | --- |
| the type is `vm.num` and it has `of=` | (a number of the text) | `k:q` |
| `of` → w6, key `head` | `head="buttons"` | `u:buttons` |
| a clause that refers to w6 under `complement` | key name `complement` | `role:c` |
| that clause, key `verb` | `verb="are"` | `v:are` |
| a relation whose `from` is w6, key `marker` | `marker="in"` | `mo:in` |
| that relation's `to` → w8, key `head` | `head="shelf"` | `th:shelf` |

So the description of `q2` is the list `[u:buttons, v:are, role:c, mo:in, th:shelf, k:q]`,
at most 14 words. The prefix records the path and the key; the value is the string after it. What is used and
what is not:

| Part of a wire | Used? |
| --- | --- |
| type | yes: it decides which paths apply (`syntax.clause`, `syntax.nominal`, `syntax.relation`, `vm.num`, a fact type) |
| id | **no**, never; only to follow references |
| key name | yes: it is the prefix (`head` → `u:`, `verb` → `v:`, `subject`/`complement` → `role:`) |
| string value | yes: the word after the prefix |
| number value | not as a word: only compared with the other parameter (step C) |
| reference | followed, not used as such |

A **computed** number (`@r1 vm.num value=9 by=$t1`) is described through its reference `by`: the call `t1`
gives `by:tool.mul`, and the call's own references `a=`, `b=` lead to the units of its operands. A **KB** number
(`@k.dozen k.number word="dozen" value=12`) is described by `k:kb` and its words. A number brought **from
CTXT** keeps the description of its earlier sentence, plus `k:ctx`.

The question gets its own description in the same way: the interrogative clause, its keys and the nominal it
asks about: `[qv:have, qh:buttons]`.

## 4. Step C: describe each candidate call by facts

A candidate `('tool.mul', {'a': 'q1', 'b': 'q2'})` is described by facts made of the descriptions above. Each
fact is tied to the TWire's name and to the position:

| Fact | Example for `tool.mul a=$q1 b=$q2` |
| --- | --- |
| each word of `a`'s description, as "parameter a" | `tool.mul` · a · `u:shelves` |
| each word of `b`'s description, as "parameter b" | `tool.mul` · b · `th:shelf` |
| each word of the question | `tool.mul` · question · `qh:buttons` |
| do a and b count the same thing | `tool.mul` · same unit · no |
| is a's value larger, does b divide a evenly | `tool.mul` · a > b · no |
| from where: text, KB, computed | `tool.mul` · kinds · text, text |
| already used, same sentence, latest result | … |
| pairs: verb of a with verb of b, unit of a with unit of b, the question with each verb | `tool.mul` · verbs · `has`, `are` |
| the step number | `tool.mul` · step · 0 |

At most 48 facts per candidate here.

## 5. Step D: each fact becomes an integer

A word gets a number the first time it is seen (the vocabulary: `u:buttons` → 57, say). A fact is a few
numbers: the TWire's code, which kind of fact it is (`slot`), one or two word numbers. They are mixed into one
index:

```python
index = (twire_code * 1000003 + slot * 7919 + word_a * 104729 + word_b * 1299709) % 2**18
```

The result for the whole list of candidates is a matrix `M` of integers: **row i describes `calls[i]`**.
Unused places in a row hold 262,144, an index whose weight is always 0.

## 6. Step E: score, and pick a row

The model is one array `w` of 262,145 floats.

```python
scores = w[M].sum(axis=1)        # for each row: add up w at that row's indices → one number per candidate
p      = softmax(scores)         # numbers that sum to 1, in the same order
i      = p.argmax()              # the row with the highest score
```

## 7. Step F: from the row back to a wire

There is no decoding. Row `i` was built from `calls[i]`, so:

```python
name, params = calls[i]          # ('tool.mul', {'a': 'q1', 'b': 'q2'})
call = vm.call(name, **params)   # the wire  @t1 tool.mul a=$q1 b=$q2
vm.step(call)                    # the machine checks it, runs tool.mul's code, adds  @r1 vm.num value=9 by=$t1
```

The model's whole output is the number `i`. The TWire, the parameter keys and the referenced ids come from the
list made in step A. That is why the model can never refer to a wire that does not exist or pass a wire of
the wrong kind.

## 8. Training, in the same terms

A training example is `(M, the row of the call the trace took)`. Fitting changes `w` so that this row gets the
highest sum: the indices in that row rise, the indices in rows the model wrongly preferred fall
([details](DS12-training.md#stage-3-fitting-the-machine-learning)). After training, a weight belongs to a fact,
for example "`tool.mul`, and parameter b has `th:shelf` on its path".

## 9. How large the model is, and what fits in it

The array has 2^18 = 262,144 places. That number was not tuned; it was taken large enough that different facts
rarely share a place. Measured afterwards (`experiments/e1_toy/table_size.py`, seed 1, reference traces, 400
unseen problems):

| Places | Places in use after training | Unseen problems solved |
| ---: | ---: | ---: |
| 256 | 256 | 77.8% |
| 1,024 | 1,023 | 99.2% |
| 4,096 | 3,352 | 99.5% |
| 16,384 | 5,615 | 99.8% |
| 65,536 | 6,518 | 99.8% |
| 262,144 (the default) | 6,741 | 99.8% |
| 4,194,304 | 6,794 | 99.8% |

About 6,800 distinct facts occur in this micro-world. With fewer places, several facts share one weight; down
to about a thousand places that cost little here (99.2%), because the problems are few and regular. The default
costs 2 MB of memory and 74 KB on disk; it is far from any limit.

**What limits the model is not its size but its form.** A score is a sum of one weight per fact. So the model
can express any preference of the form "these facts speak for this call, those against", and nothing that is
not such a sum. If a decision depends on two facts *together* and no fact describes them together, no table
size can learn it. Which combinations exist is decided by the list in step C (some are there: the verb pair,
the unit pair, the question with each verb). Adding a combination is a line of code, not a larger table.

That is the reason for the neural models of [The model](DS05-model.md): they compute the combinations from the
wires instead of having them listed, and they can follow references further than the fixed paths of step B.
Steps A, E and F stay the same for them.
