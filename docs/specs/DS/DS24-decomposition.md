[Specifications](../README.md) › DS24 Decomposition

# Hierarchical decomposition: split, solve apart, check, compose

> **DS24.** Proposed; the contracts are accepted by the SOP Lang engine; the arithmetic is simulated.
> **Requirements:** [UR-35](../UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning), [UR-36](../UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each) · **Functions:** [FS-17](../FS.md#fs-17-hierarchical-decomposition-into-subproblems) · **Qualities:** [NFS-08](../NFS.md#nfs-08-reliability-does-not-drop-on-long-problems)

## Abstract: the request, in the owner's words

> "Our model is vulnerable to a drop in reliability if the problem is very long. Could we have a set of instructions whose purpose is to learn the hierarchical decomposition into subproblems? Do you see a strategy that we should apply from the beginning? Is this breaking into tasks a general skill, or is it too dependent on the tools and on the pattern of the problem?" ([UR-35](../UR.md#ur-35-hierarchical-decomposition-into-subproblems-from-the-beginning))

> "About decomposition: intuitively, it seems to me that some special tools would be good, which isolate the subproblems and give them to execution threads; but in each domain their use will have to be trained, and so will the way of gathering the initial WMem (working memory) context as well as possible. Am I wrong?" ([UR-36](../UR.md#ur-36-tools-that-isolate-subproblems-and-the-initial-wmem-of-each))

**Status: a strategy and proposed contracts, not built.** The contracts are SOP Lang schema,
`schemas/proposed/decomposition.sop`; an example run is accepted by sopworld
(`schemas/proposed/decomposition-example.sop`, tested). The numbers in section 1 come from a model
(`experiments/e1_toy/decomposition_math.py`), not from runs of the machine.

This page: why long tasks need decomposition, what decomposition must include to help, how it fits the machine
from the start, how it is trained, and whether splitting a task is a general skill.

## 1. Why, in numbers, and what actually helps

A task of n steps with each step right with probability p is right with pⁿ. Split it into subproblems of 3 steps.
Give each subproblem a **local check** that catches a wrong result with probability c, and up to 3 attempts:

| Task | Flat chain | Split, no check | Split, c = 0.9, 3 attempts | Split, c = 0.99, 3 attempts | Search paths, 3 candidates per step: flat / split |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 steps, p = 0.95 | 73.5% | 73.5% | 96.3% | 99.1% | 729 / 54 |
| 12 steps, p = 0.95 | 54.0% | 54.0% | 92.8% | 98.2% | 531,441 / 108 |
| 24 steps, p = 0.95 | 29.2% | 29.2% | 86.2% | 96.5% | 2.8 × 10¹¹ / 216 |
| 24 steps, p = 0.99 | 78.6% | 78.6% | 97.6% | 99.7% | 2.8 × 10¹¹ / 216 |

Two conclusions, and the first is the important one:

1. **Splitting alone does not make a task more reliable** (second column equals the first): errors still
   multiply. Reliability comes from **checking each part where it is made and retrying only that part**. A
   decomposition without local checks is only a reorganisation.
2. **Splitting alone does make search affordable**: backtracking stays inside a part. 24 steps flat is beyond
   any search; as eight parts of three it is 216 paths.

The model assumes independent attempts, which is optimistic (retries by the same model are correlated), and a
check that knows what a right part looks like, which is the real work.

## 2. The design, from the start

Three kinds of wires and two TWires (contracts in `schemas/proposed/decomposition.sop`):

| Wire | Holds |
| --- | --- |
| `goal.goal` | what is asked (`asks`), the input wires, the check wires, its parent, the method used, a step budget |
| `goal.needs` | subgoal B needs the result of subgoal A: the order |
| a method | a known way to split goals of a kind. **Not a type of this design:** a `k.procedures.method` wire of the knowledge worlds, with its `k.procedures.step` wires (order by `n=` and `after=`, repetition by `each=`) |
| `goal.result` | the wire that answers a goal, the call that made it, whether its checks passed, attempts used |

| TWire | Does |
| --- | --- |
| `tool.split goal=$g method=$m` | applies a method: the SOP Lang library's planner (`std.plan`, a hierarchical task network planner) expands the method's steps, run as an engine behind the TWire like `tool.deduce`; the subgoals and their `goal.needs` are written. The model's choice is the method, where several apply |
| `tool.solve goal=$sub` | runs a **child machine** that holds only the subgoal's inputs and what is in force; same model or one specialised for that kind of goal; its own budget; thinking and the subgoal's checks; retries within the budget; returns one `goal.result` and its value wire. The child's trace is the result's proof |

The parent's trace shows one `tool.solve` per subgoal and continues from the result wires; the children's traces
hang below them. The whole run is a tree of circuits, readable at any depth.

**What is reused.** Methods are knowledge and the planner exists: 29 methods with 75 steps are in `k.procedures`
today, read by `std.plan`. This design adds the machine side: goals and results as wires, the child machine of
`tool.solve` with its local checks, and the learned choice among methods. What a goal asks is a `meaning.ask` wire
([Meaning in memory](DS28-meaning.md)); the contracts load together with the meaning wires and the library's
`k.procedures` schema.

**Method shapes**: how methods differ, as a vocabulary for describing them, not a key of any wire. `sequence`
and `for-each` are what `k.procedures` steps express today (`after=`, `each=`); a method of another shape is
added there, as knowledge:

| Shape | Meaning | Example |
| --- | --- | --- |
| `sequence` | each part needs the previous result | total, then remove |
| `parts-then-combine` | independent parts, then one combining step | two products, then their sum |
| `for-each` | the same subgoal for each item of a collection | summarise each chapter |
| `reduce` | combine many results into one | the book's summary from chapter summaries |
| `cases` | split by a condition, solve each case | if the discount applies, … otherwise … |
| `generate-and-test` | propose candidates, check each | which person fits all clues |

**What the child machine gives, besides reliability:**

| Property | Why it matters |
| --- | --- |
| a small working memory | the menu stays small: cost per step grows with wires² (E1e) |
| a local check and a local retry | the numbers of section 1 |
| backtracking stays inside the subgoal | no exponential search over the whole task |
| results can be cached by the subgoal's signature | the same subgoal is not solved twice |
| children can run in parallel | independent parts on separate CPU cores |
| a failed subgoal fails its `tool.solve` call | the parent tries another method: backtracking over methods, not over steps |

**Where the local checks come from**, in order of strength: an engine's proof; a second derivation by another
route that must agree; a twin of the subgoal (other numbers, same method); declared bounds and units on the goal
(`vm.bound`, as in the example); a learned step verifier (PRM800K-style); the generic checks of thinking.

## 3. Training it

Choosing a method for a goal is a call like any other (`tool.split goal=$g method=$m`, with the methods on the
menu that fit the goal's kind), so the same pipeline trains it. The decompositions come from four sources:

| Source | Gives | Effort |
| --- | --- | --- |
| Datasets with decompositions | Break's step lists, MuSiQue's sub-questions, subtrees of MathQA and KQA Pro programs, EntailmentBank's trees, outlines of documents read backwards | a converter per dataset ([Step datasets](DS23-step-datasets.md)) |
| Problems composed symbolically | combine solved problems so that one's answer feeds the next; the decomposition is known by construction | generators |
| Our own traces | a connected part of many traces whose result is an intermediate wire is a candidate subgoal; frequent ones become methods (and macro TWires) | trace compression on CPU |
| A language model, as a proposer | sub-questions for a problem without annotations | accepted only if every subgoal is solved and checked and the parent's answer is reached |

The model learns two kinds of choice: at a goal, which method; inside a child, the usual steps. Both are trained
on verified traces only.

## 4. Is splitting a task a general skill?

**Its form is general; its content depends on the domain.**

| Level | General? | Evidence or reason |
| --- | --- | --- |
| The mechanism: goal, split, solve apart, check, combine | yes | the same for arithmetic, KB questions, documents, plans; the machine needs it once |
| The shapes of decomposition | largely | Break represents questions from ten datasets over text, images and databases with one formalism, the ordered list of steps needed to answer, inspired by query languages ([Wolfson et al., 2020](https://arxiv.org/abs/2001.11770)) |
| Which method fits a given problem | no | knowing that "how many left" splits into "total" then "remove" is knowledge of the domain; in AI planning this is the split between a general planner and domain methods (hierarchical task networks) |
| Recognising a shape from cues in the text | partly | "for each", "then", "both … and", "if" are general cues; which subgoals they produce is domain knowledge |

So the system should hold the mechanism and the shapes once, and learn or be given methods per kind of problem,
as wires. A method learned in one domain transfers when its shape and cues recur ("for each chapter" and "for
each shelf" share a `for-each`); the subgoals themselves do not transfer. That is testable: train method choice
on some domains and test it on another.

## 5. What the child gets: choosing its initial working memory

`tool.solve` isolates a subgoal in a child machine. The decision that matters most is what the child starts
with. Too little: the wire it needs is missing and the subgoal fails. Too much: the menu grows (the cost per
step grows with the square of the wires, E1e) and distracting wires get chosen. The child's working memory is
filled by three mechanisms, from the safest:

| Mechanism | How | Learned? |
| --- | --- | --- |
| **Declared** | the method says what each step receives (the roles of a `k.procedures` method, the `in=` wires of a `goal.goal`); the subgoal's input wires and what is in force are always passed | no |
| **Pulled when needed** | the child starts small and can ask its parent: `tool.parent-find`, a bounded lookup in the parent's working memory, like `tool.ctx-find` against CTXT; each pull is a step in the child's trace | only when to ask |
| **Selected** | the candidates are the parent's wires; a ranker chooses which to pass, with the same mechanism that ranks calls (features of the wire and of the subgoal) | yes |

**The labels for selection come from traces, symbolically.** When a child solves a subgoal and its checks
pass, the machine knows which wires its result rests on: `vm.support(result)` follows provenance back to the
wires the child started with. That set is the context the subgoal needed. It is computed on the CPU from
verified traces, with no person and no language model, like the other labels of training
([Training across tasks](DS22-training-across-tasks.md)). A wire passed but not in the support set is a negative
example; a wire pulled later is a positive one the selection missed.

**Combined**: push the declared inputs and what the ranker selects; let the child pull the rest, so a selection
error costs a few steps rather than the subgoal; learn selection from support sets. Structural features
probably transfer across domains better than method choice, because "relevant" often means "connected by
references to what is asked": shares an entity with the goal, has the unit the goal asks for, is referenced by
an input wire, came from the same sentence. That is a hypothesis.

**The experiment** (micro-world, long composed problems of section 6): four ways to fill the child — all of the
parent's working memory; declared inputs only; declared plus pulls; declared plus learned selection plus pulls.
Measured: subgoals solved, steps, pulls per subgoal, menu size, and transfer of the selector to held-out
families.

## 6. What to do first

| # | Step | Size |
| --- | --- | --- |
| 1 | Make the machine nestable: a child `VM` built from a subgoal's input wires, with its own trace and budget, returning one result wire with its proof | small: `VM.load`, `VM.fork` and promotion already do most of it |
| 2 | `goal.*` wires; `tool.split` over the library's planner with two methods written in `k.procedures` form (a sequence, parts then a combination); `tool.solve` in the micro-world | small |
| 3 | Generate long problems (8 to 16 steps) by composing families, with the decomposition known; compare flat and decomposed, with and without local checks | the experiment that tests section 1 |
| 4 | Method choice learned from composed problems; test on held-out compositions | after 3 |
| 5 | Context selection for the child (section 5): `tool.parent-find`, support sets as labels, the four-way comparison | after 3 |
| 6 | Decompositions from Break and MuSiQue; methods from trace compression | after 4 |

Step 3 decides how much of section 1 survives contact with a real model: whether local checks on these
subgoals catch errors as often as the model assumes.
