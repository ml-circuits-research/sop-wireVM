[Specifications](../README.md) › DS17 Why it works, and how far

# Why it works, how far it generalises, and the design questions behind it

> **DS17.** Argument, with the measurements that support or limit it.
> **Requirements:** [UR-24](../UR.md#ur-24-why-it-works-and-how-far-it-generalises) · **Functions:** — · **Qualities:** [NFS-08](../NFS.md#nfs-08-reliability-does-not-drop-on-long-problems), [NFS-15](../NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured)

## Abstract: the request, in the owner's words

> "And how much can this generalise, why does it work? Does it really work? Can it be argued from first principles? How does it learn to predict valid steps? Why?" ([UR-24](../UR.md#ur-24-why-it-works-and-how-far-it-generalises))

This page: an argument from first principles for why the learned choice works, a rule that predicts where it
generalises and where it does not, and answers to the recurring design questions: "general understanding",
System 2, many rules or many models, and whether formalising text into wires helps. Measured statements are
marked; the rest is argument.

## 1. Valid steps are not learned

The model does not learn to produce valid steps. Validity is guaranteed before the model is asked: the menu
holds only calls that the schema and the machine accept ([Why this call](DS16-why-this-call.md)). A model with all
weights at zero still makes valid steps, chosen at random. What is learned is which valid step is the right one.
Generation (write a call) becomes selection (point at one of 30 to 74 calls), a much smaller problem.

## 2. Why the choice works

| Argument | Why it holds | Evidence |
| --- | --- | --- |
| The computation is not learned | `tool.mul` computes; the model only recognises which operation the text asks for | by construction |
| The cues are local and carry no ids | a decision depends on the words around each parameter, not on ids, names or the values; what was learned on "Eva, 3 shelves" applies to "Ben, 8 shelves"; an unrelated sentence does not change the facts of the relevant numbers | 99.8% on unseen problems of trained families with new names, numbers and distractors (E1) |
| Training has one optimum | the score is a sum of weights and the update rule minimises a convex loss (multinomial logistic regression): if some weights rank the taken call first at every recorded step, training finds such weights from any start | standard result |
| The examples are clean | every trace was verified by execution | with unverified traces (answer only) the result falls to 71% (E1) |

## 3. How far it generalises: one rule

**The model solves a new problem if, at each of its steps, the right call differs from its competitors by
facts that, in training, also separated the taken calls from theirs.**

| Situation | Works? | By the rule |
| --- | --- | --- |
| Same family; new names, numbers, distractors | yes: 99.5% (E1) | the same facts decide |
| Structure damaged in half of the sentences | yes: 99.0% (E1) | enough correct facts remain; a sum does not fail on one missing fact |
| A combination of steps never seen | no: 0% (E1) | the facts that should win were never on a taken call |
| The same, with 5 to 20 examples | yes: 67% to 100% (E1b) | the new facts get weight |
| A word never seen ("purchases" for "buys") | weak | an unseen fact has weight 0; the decision rests on the rest |
| New rules in an engine (sibling, uncle) | yes: 100%, no example (E4) | the call keeps its shape; composition happens in the engine |

## 4. Errors multiply along a chain

If each step is right with probability p, a problem of n steps is right with about pⁿ:

| Per step | 3 steps | 8 steps |
| ---: | ---: | ---: |
| 99.9% | 99.7% | 99.2% |
| 95% | 85.7% | 66.3% |
| 90% | 72.9% | 43.0% |

Long problems need very sure steps, abstention and thinking ([Thinking](DS10-thinking.md)), and shorter chains:
parts of a chain moved into larger TWires (macros, engines). The micro-world has chains of 2 to 4 steps, so this
limit does not show there.

## 5. Does it really work?

- **Shown**: the mechanism is sound and the loop closes; on generated problems of trained kinds, with their
  texts read by soplang-nlu, it is near perfect.
- **Not shown**: the micro-world is written from templates, so its cues are regular and nearly deterministic.
  Real text says the same thing in many ways, has unseen words and longer chains. By section 3, the linear
  model with hand-written facts will weaken there: a wording never trained on is already mostly not solved
  (0% and 11% after teaching a TWire, [Teaching a TWire](DS29-teaching-a-twire.md#what-was-measured)). By how much on real problems is what gates
  G1 to G3 measure on GSM8K ([Feasibility](../../../archive/docs/specs/DS/DS07-feasibility.md#fail-fast-gates)).

## 6. Does formalising text into wires help or hinder?

*Measured* (E1d, `experiments/e1_toy/structure.py`): the same problems, traces and model, with three inputs:

| Input to the model | Seed 1 | Seed 2 |
| --- | ---: | ---: |
| Syntax circuits, as soplang-nlu reads them (structure) | 99.8% | 99.5% |
| Each sentence's words, flat, in order (no structure) | 99.0% | 99.5% |
| The same words shuffled (no structure, no order) | 97.2% | 98.2% |

**For the model that chooses, on this micro-world, structure adds little**: 0 to 0.8 points over flat words.
The cues it needs ("each", "gives … to", "left") are words within one sentence; which sentence a number is in
already carries most of the structure. Where structure should matter more and was not measured: who does what
to whom ("Ana gives Dan 5" against "Dan gives Ana 5"), several numbers in one long sentence, references across
sentences.

**For the parts that consume wires exactly, structure is decisive.** The engine's reading rule (E4) finds
`kin.parent who="Ana" of="Dan"` by matching a clause, its subject, its complement and an "of" relation; from a
bag of words it cannot tell who is the parent of whom. The same holds for the checks (which number counts what),
for provenance (which word a step rests on) and for validation (an input that breaks the schema is refused).

| Formalisation helps | Formalisation costs |
| --- | --- |
| engines, rules and checks can consume it exactly | a reader that errs: soplang-nlu accepts 63.6% of its readings of pieces of 41 words or more |
| every step and proof refers to explicit wires | time: 654 ms per text for the reader |
| the menu is typed: invalid calls cannot exist | a gap between syntax and an ontology's vocabulary, closed by reading rules |
| training traces can be verified | a model that saw only circuits cannot use what the reader dropped (nothing, by its rule 1) |

**Conclusion**: keep both. The describer can read words and structure together; the model then uses whichever
separates calls. Engines and checks read structure. Formalisation is worth its cost where something downstream
needs exact meaning, not as a requirement of the learned choice itself.

## 7. Could it work on natural-language text alone?

Yes, in two forms, with different trade-offs:

| | A large language model with tool calling | This design |
| --- | --- | --- |
| Input | text | wires, which can include the words themselves (E1d: flat words work for the chooser) |
| Steps | generated as text; arguments are written | chosen from a typed menu; arguments are references |
| Invalid calls | possible, must be caught | impossible by construction |
| Computation | by the tools | by the TWires |
| Intermediate state | a growing transcript | wires with provenance |
| Coverage of wording | broad, from pretraining | only what training covered, unless word knowledge is added |
| Size, speed | billions of weights | thousands to millions; milliseconds |
| Verifying a step | read the transcript | every wire and proof is explicit |

Text alone gives coverage of language. Typed wires give guarantees, exact consumption by engines, and
verifiable training data. The two combine: a language model can be the teacher that writes problems and
traces, or the describer's source of word knowledge, while choices stay on a typed menu
([The model](DS05-model.md#which-student)).

## 8. "General understanding": a reification?

Treated as one thing a system has or lacks, yes, it is a reification: a name for many abilities taken as a
single faculty. The project uses an operational definition instead: **a system understands a class of texts
for a task when it maps them to the actions and conclusions the task requires, and holds up on texts of that
class it has not seen.** This is measurable per class (closed-loop accuracy on held-out problems), and a system
can understand one class and not another. Breadth then means the number of classes covered and the cost of
adding one, not a separate property. Large language models cover many classes because they were trained on a
very large share of written language; whether that is something more than breadth is debated, and this
project does not need to settle it.

## 9. Is this a good System 2?

In Kahneman's terms, System 1 is fast and associative, System 2 slow, deliberate and rule-following. Here:

| Role | In this design |
| --- | --- |
| System 1: a quick guess of the next step | the model's first choice, about 2 ms per problem |
| System 2: explicit, checkable reasoning | the machine: typed steps, exact computation, engines that deduce, checks, proofs, thinking with variants and abstention |

It is good System 2 in the sense that matters for trust: every step is explicit, exact where it computes or
deduces, and refusable. Its weak point is the System 1 part: choosing what to do in a situation unlike the
training ones (section 3). Thinking widens the search but uses the same System 1 to propose variants, so it
cannot invent an approach the model has never weighted.

## 10. Millions of rules, or many small models?

These solve different problems, and both can grow:

| Grows with | Fits | Limit |
| --- | --- | --- |
| **Rules and facts in engines** | knowledge that is exact and composes: definitions, regulations, units, kinship, taxonomies | which rules are relevant to a problem (retrieval), and rules that contradict each other; rule engines handle millions of facts, but rule bases of millions of rules need curation |
| **Learned choice** | knowledge that is habitual and cue-based: which operation a wording asks for, which engine to call | needs examples per class; unseen words and combinations |

For the learned part, three arrangements, none yet measured against the others:

| Arrangement | Pro | Con |
| --- | --- | --- |
| One model for everything | facts shared across domains; simple | weights of one domain may disturb another (in E4 they did not: adding family relations left arithmetic at 99.6%) |
| One base model, fine-tuned per domain | the base carries general cues; a domain adds its own with few examples | a router must pick the domain (itself a choice, which could be a TWire); keeping the base intact while tuning |
| Separate small models per domain | isolation, small files, independent updates | nothing is shared; a problem that spans domains |

With the present model, fine-tuning is simply further training of a copy of the base weights on a domain's
examples. Recommendation: start with one model (cheapest, and E4 shows no interference so far), and run the
base-plus-fine-tune comparison when a second real domain exists. Exact knowledge should grow as rules in
engines; the learned part should only decide when to use them.
