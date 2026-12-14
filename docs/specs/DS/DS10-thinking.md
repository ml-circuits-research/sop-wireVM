[Specifications](../README.md) › DS10 Thinking

# Thinking: when the first choice is not enough

> **DS10.** Built and measured (E5).
> **Requirements:** [UR-19](../UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating), [UR-49](../UR.md#ur-49-no-rules-and-no-hardcoding-three-architectures-compared-on-diverse-reusable-data), [UR-48](../UR.md#ur-48-everything-as-the-prediction-of-the-next-vsa-point-as-the-first-experiment), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire) · **Functions:** [FS-11](../FS.md#fs-11-thinking-when-the-first-try-is-not-enough), [FS-25](../FS.md#fs-25-three-architectures-search-step-plan) · **Qualities:** [NFS-08](../NFS.md#nfs-08-reliability-does-not-drop-on-long-problems)

## Abstract: the request, in the owner's words

> "Sometimes the solutions do not come out at the first try: you have to think, to look for variants. Will our system be able to do this? Commit the method or methods to verify and to consolidate how it can do this." ([UR-19](../UR.md#ur-19-thinking-looking-for-variants-verifying-consolidating))

This page: how the system tries variants, checks them without an answer key, decides or abstains, and keeps
what held; what was measured; and where it does not work. Code: `wirevm/think.py` (variants, vote, abstention), the checks in `wirevm/tools/checks.py`, `experiments/e5_think/`.


> **Since 2026-12-14.** The checks described below were written by hand, so they are no longer registered: they
> are kept in `experiments/baseline_m0/checks_m0.py` only to reproduce E5, which measured them with M0. Without
> them, going back adds nothing: in E8 the thinking loop (called Search there) solves the same problems as the
> first choice, in twice the time ([Three architectures](DS32-three-architectures.md#5-what-it-shows)). Going back
> needs something other than the model to say an answer is wrong; what can do that without a hand-written rule
> is the next step of that page.

## Two paths

| Path | What happens | Cost (E5, micro-world) |
| --- | --- | --- |
| **First choice** (`Model.solve`) | One call per step, the most likely one. No way back. | about 17 ms per problem (E8) |
| **Thinking** (`think.think`) | Several variants are followed, checked and compared. | 3 to 11 ms per problem; 2 to 10 finished runs |

The fast path is the trained model's intuition. The slow path is for when intuition is unsure or wrong.

## The four parts

```text
explore       at every step the few most likely calls are tried on copies of the machine (a beam);
              every copy that reaches tool.halt is a finished run with a probability
check         each finished run is judged by checks that need no answer key
decide        the runs that pass vote for their answers with their probabilities; the best answer wins;
              its support = (probability of passing runs with that answer) / (probability of all finished runs);
              below a support threshold the system abstains
consolidate   a decision with high support becomes training examples: the slow path teaches the fast one
```

Copies are cheap because the machine can be forked (`VM.fork`) and a refused call changes nothing.

## Checks

A check looks at a finished run and returns the reason it is implausible, or nothing. The list is open
(tools, registered with `register_check`; `wirevm/tools/checks.py`); these exist:

| Check | Rejects a run that |
| --- | --- |
| `units_agree` | adds or subtracts numbers that count different things (pencils − boxes) |
| `count_is_whole` | answers "how many" with a negative or fractional number |
| `answer_unit_fits` | answers in another unit than the one asked, where the unit is known |
| `answer_is_computed_or_found` | gives a number of the text back as it stands |
| `lookups_used` | made a lookup or an engine call and used nothing it brought |
| `fact_fits_question` | answers with a fact that is not of the asked kind, not about what the question names, or only repeats the question |
| what is in force | breaks a constraint of the session ([Context](DS11-context.md)) |

These are weak for arithmetic: they catch nonsense, not a plausible wrong computation. They are strong for
facts: the kind and the subject of the answer are checked against the question.

## What was measured (E5)

**Thinking against the first choice.** Five models of different quality (by what their training traces were
discovered from), 400 unseen problems each, seed 1 / seed 2:

| Model trained on traces from | First choice | Thinking | With abstention below support 0.8: answered | … of which right |
| --- | ---: | ---: | ---: | ---: |
| the answer only | 72.2% / 62.5% | 75.2% / 68.0% | 51.2% / 43.5% | 99.5% / 99.4% |
| the answer and one twin | 88.2% / 89.0% | 95.0% / 93.0% | 80.8% / 79.0% | 98.8% / 97.2% |
| intermediate values | 85.8% / 81.5% | 91.8% / 89.2% | 67.8% / 52.8% | 100.0% / 97.2% |
| steps | 96.2% / 96.5% | 98.8% / 98.2% | 87.8% / 82.5% | 100.0% / 99.7% |
| reference traces | 99.8% / 99.5% | 99.8% / 99.8% | 99.2% / 99.0% | 99.7% / 100.0% |

- Thinking solves 2 to 8 points more than the first choice when the model is imperfect, and costs nothing when
  it is good.
- **The larger gain is knowing when it knows.** Whatever the model, the answers given with support of at
  least 0.8 are right 97% to 100% of the time. A weak model answers fewer problems that way, not worse ones.
- With the engine (E4, traces discovered in text order): first choice 34% to 67%, thinking 78% to 97%. There
  the check is strong.
- Where the model is weak because it has seen little, thinking solved about as many problems as the first
  choice in a quick trial with 15 to 40 training problems (not kept as an experiment); it still separated
  what it was sure of (`tests/test_think.py`).

(First-choice figures differ a little from E1's for the same kind of traces: ties among traces are drawn anew
in each run.)

**Consolidation without answers.** A family is new: two solved examples, and a pool of 35 to 51 of its problems
without answers. The system thinks about the pool, keeps the decisions with support of at least 0.5 as
training examples, and is trained again; twice. Seed 1 / seed 2:

| New family | First choice before | Kept after round 2, of which right | First choice after round 2 |
| --- | ---: | ---: | ---: |
| `two_mul_add` | 32.0% / 30.0% | 31, 15 right / 32, 11 right | 44.0% / 26.7% |
| `sub_mul` | 13.9% / 14.3% | 41, 9 right / 41, 7 right | 5.6% / 10.7% |
| `add_div` | 11.4% / 10.7% | 41, 8 right / 35, 6 right | 11.4% / 10.7% |

**It would work only where thinking is right more often than wrong, and here it is not.** At most half of what
is kept is right, and the first choice does not improve. On a new combination the model is confidently wrong: it applies the recipe of a family it knows, the arithmetic checks pass, and consolidation
then teaches it its own mistakes. Support is reliable for problems like those of training (the table above),
not for a new kind.

## What follows

1. **Use thinking at solve time**, with abstention. It is cheap and its confident answers are reliable inside
   the trained classes.
2. **Consolidate only what a real check confirmed.** For facts, the question check and the engine's proof.
   For numbers, a twin, a worked step, or a constraint that pins the answer. Not support alone.
3. **For a new kind of problem, a few solved examples beat any amount of thinking.** The same three families
   went from 0% to between 67% and 100% with five examples, and to 100% with twenty (E1b,
   [experiments](../../../experiments/README.md#e1b-how-many-examples-a-new-combination-needs)).
4. **Stronger checks are the lever.** The next ones to build: units carried through multiplication and
   division (rates: "13 stickers in each shelf"), a second derivation that must agree, and constraints
   stated in the problem.

## Not built

- Thinking does not yet go back into discovery at training time (the refinement loop of
  [Self-learning](DS04-self-learning.md#refinement) uses the model's likelihood, not checks).
- The beam is fixed; it does not think longer on harder problems.
- No check uses the KB (is this a plausible price, age, distance?).
