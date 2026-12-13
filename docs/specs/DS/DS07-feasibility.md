[Specifications](../README.md) › DS07 Feasibility

# Feasibility, risks and the fail-fast gates

> **DS07.** Analysis from measurements; gates G1 to G4 defined; G1 run with one reader of soplang-nlu.
> **Requirements:** [UR-10](../UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible), [UR-14](../UR.md#ur-14-validate-small-design-for-large), [UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools), [UR-08](../UR.md#ur-08-feasibility-simulations-an-experiment-for-the-dgx-spark), [UR-42](../UR.md#ur-42-the-experiments-to-do-at-the-beginning-where-there-are-several-choices), [UR-39](../UR.md#ur-39-what-would-prevent-an-iteration-of-implementation) · **Functions:** [FS-22](../FS.md#fs-22-fail-fast-gates-and-the-experiments-that-decide) · **Qualities:** [NFS-05](../NFS.md#nfs-05-hundreds-of-examples-for-a-new-tool-not-tens-of-thousands), [NFS-09](../NFS.md#nfs-09-fail-fast-validate-small-design-for-large), [NFS-15](../NFS.md#nfs-15-what-is-claimed-about-generalisation-is-argued-and-measured)

## Abstract: the request, in the owner's words

> "Can you quickly invalidate the proposed idea, so that we do not lose time? Can you propose a feasible improvement and initialise the repository?" ([UR-10](../UR.md#ur-10-invalidate-the-idea-quickly-propose-something-feasible))

> "Validate small, design for large: two or three fail-fast gates, a runnable prototype with simulations and a small self-learning experiment." ([UR-14](../UR.md#ur-14-validate-small-design-for-large))

> "What does it mean that the model does not compose steps it has not seen together? Is it a real limitation? Can there be a workaround? I said we want a kind of self-learning: can it not discover the combinations at training? Would the system scale if I had hundreds of tools: logical syllogisms, induction, abduction, deduction? Can it learn to solve combinations of problems?" ([UR-15](../UR.md#ur-15-discovering-combinations-hundreds-of-tools))

This page: what speaks for the idea, what speaks against it, the three tests to run in the first days, and
what result would end the direction. Numbers marked *measured* are in `experiments/`.

## Verdict

**The mechanism is feasible. The naive way to teach it is not. The claim to validate first is narrow.**

- *Feasible:* a machine whose instructions are wires, a closed action space of typed references, traces as
  circuits, a model that ranks valid calls. Built here; the loop closes on a micro-world.
- *Not feasible:* learning from final answers alone with a forward search. On real problems most traces found
  that way are shortcuts (*measured*).
- *The narrow claim:* given problems of a class **with worked steps or twin problems**, the system finds the
  right traces and learns to solve new problems **of that class**. Nothing measured so far supports a wider
  claim (new combinations of steps, open text, a large KB).

## Evidence for

| Evidence | Source |
| --- | --- |
| The loop closes: discover, train, then solve unseen problems alone: 99.5% and 99.8% (two seeds) with steps and a twin, on 13 families whose texts are read by soplang-nlu | E1, *measured* |
| Real solutions are simple programs: the calculator notes of 98.6% of GSM8K solutions use only + − × ÷; 3.75 operations on average | E2, *measured* |
| With the steps of a solution, the trace is determined, up to constants, for 73% of GSM8K problems; at most four candidates for 91% | E2, *measured* |
| The search is cheap when typed, de-duplicated by function and met in the middle: seconds for thousands of problems | E1, E2, *measured* |
| A reader of soplang-nlu runs here and its circuits carry the numbers: with the `spacy-direct` strategy, 7,471 of 7,473 GSM8K training questions get a valid circuit, 95.3% of the digit operands of the reference solutions become `vm.num` wires, and every one of them in 93.4% of problems; on the micro-world, 2,000 of 2,000 texts and every number | G1, *measured* |
| KB lookup cost is flat in size: 32 µs at 10^5 and at 5·10^6 wires | E3, *measured* |
| The wires and contracts are valid SOP Lang; TWires run as sopworld actions | checks, *measured* |
| A new combination of steps needs few examples: 71% to 100% with five, 100% with twenty | E1b, *measured* |
| A rule engine works as one instruction: its rules read the syntax wires and reason; questions that need rules never seen in training are solved 100%, with proofs; arithmetic is undisturbed | E4, *measured*, a micro-world with one sentence shape |
| Thinking (variants, checks, a vote) adds 2 to 7 points for imperfect models, and its answers with support of 0.8 or more are right 97% to 100% of the time | E5, *measured* |

## Evidence against

| Evidence | Source | Consequence |
| --- | --- | --- |
| Answer-only traces are mostly shortcuts: the smallest trace is the reference for 38% of the easiest quarter of GSM8K, 7% at four operations | E2, *measured* | Solutions must give steps or twins; an anti-shortcut check is part of discovery |
| 65% of GSM8K solutions use a number the question does not show in digits | E2, *measured* | The KB lookup is needed from the first real experiment, not later |
| A lexicon of number words and units covers these for 72% of problems at best. The rest need something else: counting or common sense ("Sam and his 3 friends" are 4), a step the solution does in the head, or a word the hand-written lexicon lacks | E2, *measured*, an upper bound: it checks only that a fitting word occurs | A ceiling near 70% on GSM8K for the minimal TWire set, before any reader or model error |
| No composition by first choice: a class left out of training is solved 0 to 2% in three of five cases | E1, *measured* | Every class needs a few examples, or an engine that chains; do not promise transfer |
| Learning from its own decisions without a real check mostly fails: on a new combination the model is confidently wrong, and consolidation teaches it its mistakes (two of three families in seed 1, all three flat or small in seed 2) | E5, *measured* | Consolidate only what a twin, a step, a proof or a constraint confirmed |
| Right traces are not yet consistent traces: 100% right functions, 94% solved | E1, *measured* | Canonical arrangement of traces is part of the method |
| The reader is weaker on long pieces: 63.6% accepted at 41 words or more; the semantic layer is right for an agent in 56% of goals | soplang-nlu's own figures | Feed the machine from syntax; expect wrong structure in a share of sentences |
| A learned planner of the same family, goal-to-tool's learned-obligations, verified 0 of 40 held-out requests before that experiment was closed | soplang-nlu `docs/handoffs/goal-to-tool-knowledge.md` | Held-out, closed-loop measurement from the first day; small steps |
| Small models without pretrained language knowledge have done poorly on open word problems; solvers that scored high on older sets were shown to rely on shallow cues (SVAMP), and models lose accuracy when only the numbers of a GSM8K problem change (GSM-Symbolic) | literature, from memory except GSM-Symbolic | GSM8K is a stretch goal, not the validation target |

## Not known yet

| Question | Why it is open | Settled by |
| --- | --- | --- |
| Do brainVSS's circuits of real problems carry enough structure for the model? | The models were not available here; nothing on real readings was measured | G1, G3 |
| Does a learned model (M1) beat the hand-made features, and compose better? | Not built | M1 against M0 in the [plan](DS08-plan.md) |
| Does retrieval find the needed wire in a real KB? | Only string stages on a tiny lexicon were measured | G4 |
| Does refinement carry beyond exhaustive search? | Measured only in the answer-only setting | Refinement in the [plan](DS08-plan.md) |
| Does syntactic structure help the learned choice on real text? On the micro-world it adds 0 to 0.8 points over flat words (E1d) | The micro-world's cues are single words | G3 with structured and flat circuits side by side |
| Can reading rules cover real sentences for an engine? | One sentence shape was shown | a wider reading rule set on real circuits, after G1 |
| Which check makes arithmetic answers verifiable? | The present checks catch nonsense only | units through multiplication, a second derivation, stated constraints ([Thinking](DS10-thinking.md#what-follows)) |

## Risks

| Risk | Likelihood | Effect | What is done about it |
| --- | --- | --- | --- |
| Shortcut traces poison training | Certain without countermeasures | The model learns coincidences | Steps or twins; fingerprints; report "traces that are the reference" wherever known |
| The reader's errors remove what a step needs | Medium | Problems without a trace | Syntax layer (lossless on words); flat fallback; G1 measures it first |
| The KB returns plausible wrong wires | High at scale | Wrong operands, longer search | Bounded top-k; small clean KB first; recall at k as a gate |
| The class is too wide for the data | High on open text | Low accuracy that more TWires will not fix | Start with controlled classes; widen one step at a time |
| Traces are right but inconsistent | Seen | A few points lost | Steps fix the arrangement; else the model picks within one function |
| Memory management is learned too early | Avoided | Longer traces, no signal | WMem append-only; promotion by rule |
| Engineering: Arm builds, absolute paths in soplang-nlu, models outside git | Certain, small | Days lost | Listed in [The adapter](DS03-adapter.md#found-while-wiring-it) and [The model](DS05-model.md) |

## Fail-fast gates

Three tests for the first days. Each has one script, one number, a proposed threshold (to be agreed), and says
which part to change if it fails. They are ordered: a later gate means nothing if an earlier one fails.

### G1. The reader gives the machine what solutions need (day 1)

| | |
| --- | --- |
| Run | `tools/read-problems.mjs` with a strategy of soplang-nlu on GSM8K training questions and on the texts of the micro-world; then `experiments/g1_reader/coverage.py` |
| Measures | Texts with a valid circuit; problems in which every operand of the reference that the question writes in digits is a `vm.num` wire; milliseconds per text |
| Proposed threshold | Valid circuit for at least 90% of problems, and every digit operand present in at least 95% of those |
| Measured, 2026-12-13 | With the `spacy-direct` strategy of soplang-nlu on all 7,473 training questions: a valid circuit for 99.97%; every digit operand present in 93.4%, **under the threshold of 95%**. The numbers missed are small ones that this reader does not put in a nominal. On the micro-world: 100% and 100%. The trained readers were not run. |
| If it fails | The loader or the reader changes, not the machine: lift numbers from wherever a circuit holds them, or use another strategy (brainVSS, combVSS). If structure is the problem, G3 will show it, not G1. |

### G2. Traces are found, and they are not shortcuts (days 2 to 3)

| | |
| --- | --- |
| Run | Discovery with the solution's steps on the circuits of G1, with the number-word lexicon as KB; replay every trace on the machine |
| Measures | Problems with a trace that replays to the answer; of these, traces confirmed by a twin or by steps; for a sample, how often the answer-only trace differs |
| Proposed threshold | A verified trace for at least 60% of GSM8K problems with a valid circuit (E2 predicts about 70% from the text alone), and at least 95% on the micro-world |
| If it fails | Read the unresolved steps. Missing constants: extend the lexicon. Missing operations: add TWires. Operands not found: the lifting rule. This gate says which, by counting. |

### G3. The model learns the class, in closed loop (days 3 to 5)

| | |
| --- | --- |
| Run | Train M0 on the traces of G2 (training split); the model alone solves held-out problems on the machine |
| Measures | Problems solved; the same for a baseline that replays the most frequent trace shape; answered and right-among-answered with abstention |
| Proposed threshold | Micro-world with circuits read by soplang-nlu: at least 90% (*measured*: 99.5% and 99.8% with steps and a twin, E1: this half holds). GSM8K problems of one or two operations: clearly above the trace-shape baseline, and right-among-answered at least 80% at some abstention level |
| If it fails | On the micro-world: the reader's structure does not carry the signal; change the state the model sees (add meaning wires as in [Meaning in memory](DS28-meaning.md), add word vectors) before anything else. On GSM8K only: the class is too wide for M0; move to M1 and M2, or narrow the class. |

### G4. Before the KB grows: recall at k

| | |
| --- | --- |
| Run | For the traces of G2, look each needed KB wire up by the words of the problem, in a clean KB of 10^4 to 10^5 wires |
| Measures | How often the needed wire is among the k = 8 returned |
| Proposed threshold | At least 90% |
| If it fails | Retrieval changes (aliases, the semantic stage) before any larger import. A larger store can only lower recall. |

## What would end the direction

- G3 fails on GSM8K with circuits read by soplang-nlu **and** adding word knowledge to the model's input does
  not repair it. Then syntax circuits are the wrong input for this machine. (On the micro-world this did not
  happen: with read circuits the loop solves 99.5% and 99.8%.)
- On a controlled class with steps and twins, M1 and M2 stay near the trace-shape baseline. Then predicting the
  next call from working memory does not learn what it must.
- G4 stays low on a clean KB with a semantic stage. Then the reference-only parameters are too tight, and a
  call must be allowed to carry a query of its own.

None of these has been observed. None has been tested yet either.

## Related work

Stated from memory; confirm before citing elsewhere.

| Work | Relation |
| --- | --- |
| Neural Symbolic Machines (Liang et al., 2017); memory-augmented policy optimisation (Liang et al., 2018) | A model emits programs for a symbolic executor with a variable memory, trained from answers; pseudo-gold programs found by search |
| Inferring logical forms from denotations (Pasupat and Liang, 2016); From language to programs (Guu et al., 2017) | Spurious programs under answer-only supervision; fictitious worlds to filter them: the twin idea |
| Expert iteration (Anthony et al., 2017), AlphaZero | Search improves the model, the model guides the search: the refinement loop |
| Bottom-up synthesis with observational equivalence (Udupa et al., 2013; Albarghouthi et al., 2013) | Keeping one program per behaviour; here per function, by a Schwartz-Zippel fingerprint |
| DreamCoder (Ellis et al., 2021) | New primitives from compression of solutions: macro TWires |
| Soar, ACT-R | Working memory, long-term memory, one operator chosen per step |
| GSM8K (Cobbe et al., 2021), SVAMP (Patel et al., 2021), GSM-Symbolic (Mirzadeh et al., 2024) | The data, and the evidence that models take shortcuts on it |
