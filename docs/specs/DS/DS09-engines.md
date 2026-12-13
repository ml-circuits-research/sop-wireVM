[Specifications](../README.md) › DS09 Engines

# Engines behind TWires

> **DS09.** Built and measured for one rule engine (E4).
> **Requirements:** [UR-18](../UR.md#ur-18-instructions-that-call-an-engine-prolog-z3), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools) · **Functions:** [FS-10](../FS.md#fs-10-instructions-that-call-an-engine) · **Qualities:** [NFS-06](../NFS.md#nfs-06-the-twire-set-is-extensible)

## Abstract: the request, in the owner's words

> "If I have many rules and complexity, can I have instructions that call, say, Prolog or another engine? Would it be feasible? Do you see the possibility of creating a very powerful tool that uses an optimised engine such as Prolog or Z3?" ([UR-18](../UR.md#ur-18-instructions-that-call-an-engine-prolog-z3))

This page: how a rule engine, a solver or a query engine becomes one instruction of the machine; what was
built and measured with the SOP Lang rule engine sopworld; and what must hold for it to work on real problems.
Code: `wirevm/tools/engine.py`, `tools/sopworld-engine.mjs`, `worlds/kin/`, `experiments/e4_engine/`.

## The pattern

```sop
@t1 tool.deduce about=$w15        # hand working memory to the engine; bring back what it derived about w15
@t2 tool.halt answer=$d1          # d1: kin.grandparent who="Ana" of="Mia"
```

The model does not learn the engine's rules and does not chain its steps. It learns **when to call the engine
and about which wire**. Chaining many rules happens inside the engine, which is built for it. For logic, this
is the answer to the limit measured in E1 (a model that does not compose steps it has not seen together):
composition moves into the engine.

An engine is any object with `derive(wires) -> [(wire, proof)]`. `register_engine(name, engine)` makes it a
TWire that keeps the promises of every TWire:

| Promise | How |
| --- | --- |
| Bounded | At most k derived wires enter WMem: those that share a word with the referred wire, in a fixed order. An engine may derive thousands. |
| Explained | Every wire brought keeps its proof, `vm.proof[id]`: the rule that made it and the wires it was read from, down to wires of the text. |
| Safe | An engine that fails or runs out of time is a refused call. The machine stays as it was. |

## What was built

`SopworldEngine` runs sopworld (soplang-words-lib) as a line server: each request gets a fresh world with the
rules, the knowledge files and the wires of WMem, and returns what became derivable, with proofs. Between 5
and 10 ms per call after start; equal requests are answered from a cache.

The rules are SOP Lang wires (`worlds/kin/rules.sop`). Two things in that file matter beyond the example:

1. **The rules read the syntax wires themselves.** "Ana is the mother of Dan" arrives as a clause, three
   nominals and a relation. One rule matches that shape, looks the word "mother" up among the words that name
   a parent (`worlds/kin/words.sop`), and concludes `kin.parent who="Ana" of="Dan"`. No separate translation
   step, no code: the bridge from syntax to predicates is written in the same notation as the reasoning.
2. **Reasoning rules chain.** grandparent needs two parent facts; sibling needs two and an inequality; uncle
   needs a sibling fact and a parent fact, so it rests on two levels of rules.

The proof of one answer, as the machine keeps it (E4, seed 1, a problem never seen):

```text
kin.uncle who="Eva" of="Dan"                          via rule uncle
  kin.sibling who="Eva" of="Tom"                      via rule sibling
    kin.parent who="Mia" of="Eva"                     via rule read, from the wires of "Mia is the father of Eva."
    kin.parent who="Mia" of="Tom"                     via rule read, from the wires of "Mia is the parent of Tom."
  kin.parent who="Tom" of="Dan"                       via rule read, from the wires of "Tom is the father of Dan."
```

## What was measured (E4)

One model, trained on the 13 arithmetic families and on **grandparent questions only** (56 and 50 problems in
the two seeds). Discovery for these: try `tool.deduce` on the nominals of the problem, from the question back,
and check the answer exactly (`search.find_calls`); a trace was found for every one. The 600 family-relation
circuits were checked with soplang-nlu's `validateSyntax`: all valid.

| Unseen problems | Seen in training | Solved, first choice (seed 1 / seed 2) |
| --- | --- | ---: |
| Arithmetic, 13 families | yes | 99.6% of 487 / 99.6% of 512 |
| Who is the grandparent of … | yes | 100% of 36 / 100% of 36 |
| Who is the sibling of … | **never** | 100% of 36 / 100% of 25 |
| Who is the uncle of … | **never** | 100% of 41 / 100% of 27 |

- A new TWire with an engine behind it did not disturb what the model already solved.
- Questions that need other rules of the engine, also a chain of two, were solved with no example. The call
  has the same shape for all three (deduce about the asked person, halt on the fact of the asked kind); what
  differs is inside the engine. **Adding rules to the engine extends what the system solves without training.**
- This holds only as far as the call keeps its shape and the features of the answer are general. The model
  recognises the right fact by two general features: its type is a word of the question, and it is about a
  word of the question.

**Consistent traces, again.** When discovery tried the nominals in text order instead (`--text-order`), the
traces were equally right but started from different wires in different problems. The same model then solved
63.9%, 66.7% and 34.1% of the three kinds by first choice; thinking ([Thinking](DS10-thinking.md)) brought that
to 88.9%, 97.2% and 78.0% (seed 1).

## What must hold on real problems

| Condition | State |
| --- | --- |
| Facts in the engine's vocabulary. The syntax layer gives clauses and nominals, not predicates. | Shown for one sentence shape with one rule. Real text needs many reading rules, or the semantic-goal layer as the source of roles. This is the hard part, and it is the same gap as everywhere else in the project. |
| Bounded, relevant output | Built: shared word with the referred wire, at most k. A learned ranking is later work. |
| Time limits | sopworld stops at its own depth limit; a Prolog engine would need a budget. A refused call changes nothing. |
| Proofs | Built for sopworld (`world.explain`). |
| Discovery | Try and check exactly; the fingerprint check of arithmetic does not apply to an engine call. Twins still do. |
| Rules stated by the user in a session | Not built. Rules live in files loaded by the engine. See [Context](DS11-context.md). |

## Other engines

The pattern is the same for each; none of these was run here.

| Engine | Gives |
| --- | --- |
| sopworld's other modes | abduction (hypotheses that would explain a fact), induction, completion, search with solvers |
| Prolog | Horn-clause reasoning with backtracking; soplang-nlu has used it for reading |
| Z3 or another solver | constraints and equations; sopworld has a bridge to Z3 |
| A triple store | graph queries over a large KB; a kind of `tool.kb-follow` |
| A computer-algebra system | symbolic arithmetic beyond the four operations |

Abduction and induction return hypotheses, not conclusions. Their wires must be marked as such and confirmed
by a check before an answer rests on them.
