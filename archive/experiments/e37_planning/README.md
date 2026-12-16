We checked whether the existing VM can retrieve and return a named value in the E36 role panel.<br>
Both people were reachable in 64/64 questions, falling to 0/64 with four later statements sharing the word “name”.<br>
Measure retrieval availability separately from learned argument selection and faithful realization.

## Measured reachability

[reach.py](reach.py) uses the public synthetic pairs in [E36](../e36_lexical/roles.json).
Each of two facts is stored as its own statement in a fresh session, then a question
is loaded. All readings come from soplang-nlu through wirevm.reading with rVSS.
For every **legal** tool.ctx-find call, the audit executes every legal tool.halt
on a wire that was brought back. It checks the literal values of the selected wire.
The menu, VM and memory lookup are unmodified. This audit precedes the learned comparison below.

| Memory | Maximum statements returned | Expected name reachable | Both possible names in one lookup |
|---|---:|---:|---:|
| Two assignments | 4 | 64/64 | 64/64 |
| Same assignments followed by four other names | 4 | 0/64 | 0/64 |
| Same longer memory | 6 | 64/64 | 64/64 |

[Counts](reach.json) measure existence of a route under this two-call budget.
The current lookup returns recent statements sharing any literal. Four newer
matches displace the relevant statements. A larger limit exposes both candidates
and still leaves the owner unresolved. This diagnostic neither demonstrates
successful planning nor covers every possible longer sequence. The current halt
returns a number or the wire representation, so natural-language realization
must be checked separately.

## Comparing two ways to choose tool calls

[planner.py](planner.py) reads eight cached spaCy-direct modules. For the memory
task, only examples with a one-word final assistant reply are eligible. Older
user sentences are in session memory. The last user message is in working
memory. Earlier assistant replies are omitted. These are controlled exercises.
SODA has no verified tool sequences in this training set.

[coverage.py](coverage.py) checks literal availability before fitting. The rows
are disjoint. A short route is either a halt on a single-literal source or one
context lookup followed by such a halt. A shared wire contains the target among
several string slots. The test denominator includes every category.

| Earliest available source under this budget | Train | Test |
|---|---:|---:|
| Single literal in the current turn | 4,448 | 495 |
| Single literal reachable after a lookup | 5,557 | 338 |
| Only available on a shared wire | 4,163 | 307 |
| Single literal present but outside lookup results | 5,904 | 361 |
| Shared wire present but outside lookup results | 757 | 40 |
| Total | 20,829 | 1,541 |

For each of the 10,005 usable memory prompts, training chooses the first
shortest legal path to the expected literal. The response is used for label
discovery and scoring only. Exact repeated training inputs and matches to
held-out inputs are excluded. No such duplicates were found. A matching literal
can still come from the wrong source if the same word occurs twice. The
separate rVSS panel uses distinct names and scores both ownership questions
in the same context, each starting with a fresh VM.

We add 1,195 training examples from the shared [mix-v1](../../datasets/mix-v1.json)
excluding deduction. Each variant uses the same 11,200 traces and 18,625
decisions per epoch, including 11,200 halts. [Model.examples](../../wirevm/model.py)
captures the state before each call and [replay](../../wirevm/search.py)
executes it in the VM. The final answer is checked before training. We cache
the resulting vectors and labels for ten shuffled epochs. During evaluation
the planner executes its own choices, up to five calls.

One variant uses updated working memory and call history. The other uses the initial
state bound to the step index. Both rescore the current legal menu including
argument wires returned by earlier calls. The second variant sees results indirectly
through those candidate encodings. Neither variant generates a full program
in one forward pass. Both use the E8 model with 1,024 VSA components and 128
hidden units, separate from the wireVSS text generator in the browser.

### What a tool returns

The execution contract in [core.py](../../wirevm/tools/core.py) and
[twires.py](../../wirevm/twires.py) is to write SOP wires into working
memory and return their identifiers. Context retrieval restores connected
source wires. KB lookup returns stored types, arithmetic produces a vm.num
with a reference to the call, and deduction keeps its proof separately.
A halt selects one wire. The VM exposes its number or its serialized body.
There is no free-form response generation in this measurement.

For conversational use, keep exact typed values and their origins alongside
any syntax representation. An empty lookup, competing owners and corrections
need distinct training examples. Test a changed tool result with the same
question and check that the answer follows it. Measure the rendered sentence
against the selected source separately from deciding which operation to run.

## Follow-up evaluation for a conversational planner


1. Start from rVSS readings and keep both the speaker and the source turn.
   Include assignments, corrections, questions, missing information and shifts
   of topic. Vary the names, property, phrasing, statement order and distance.
   Insert plausible facts for other owners. Evaluate on held-out combinations,
   including inputs where no stored fact settles the question.
2. Start with [the E8 policy](../../docs/specs/DS/DS32-three-architectures.md)
   which sees the execution result before choosing its next call. Compare it
   against a second policy on the same verified traces. That policy sees the initial request
   and step index while its legal menu changes during execution. Keep legal call generation in the VM.
   Session writes must preserve source and ownership, including changed facts.
   Avoid special-case tools or reply rules for names.
3. Test multi-step requests requiring both a remembered constraint and a lookup
   in a small external catalog. Construct paired worlds with a changed fact,
   owner or catalog item. Replay each training trace to check the final value,
   references, state changes and provenance. Accept different programs with
   the same supported result. Include a valid no-action or clarification path.
4. Report the fraction of questions with a viable route, argument and reference
   errors, supported final answers, inappropriate calls, correction handling,
   and unsupported output values. Judge rendered small talk separately. Measure
   the effect of supplying a correct plan, then of supplying a correct execution
   result, to locate the first failing component.

To reproduce from the repository root with the sibling soplang-nlu release and sop-llm-dataset checkout

```sh
export SOPLANG_NLU_ROOT=../soplang-nlu WIREVM_CACHE=../external-data/wirevm/e37/readings PYTHONPATH=.
python experiments/e37_planning/reach.py
python experiments/e37_planning/coverage.py
bash experiments/e37_planning/run.sh
```

## External dialogue source audit

[Schema-Guided Dialogue](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue)
contains simulated calls and human paraphrases, as described in the
[paper](https://arxiv.org/abs/1909.05855). [services.py](services.py) reads only
the original training files. [Aggregate counts](services.json) cover 16,142
dialogues and 50,623 calls across 26 services and 52 service-method pairs.
There are 14,794 dialogues with multiple calls, 10,739 spanning multiple
services. Of the 50,623 recorded results, 1,092 are empty, 26,870 contain one
entity and 22,661 contain several. The 114,359 other assistant turns also
matter for learning when no service request is needed.

For 1,011 of 31,346 distinct service requests, identical methods and parameters
within the same service correspond to different results, even after ignoring
row order. Replaying the first global match would give some turns an incorrect
world state. Keep fixtures scoped to the turn, check predicted parameters
before allowing access to the fixture, and withhold the next system reply
from the planner. An unmatched action has no recorded outcome. Treat that
separately from a legitimate empty result. Start with read-only retrieval
and score the action and use of the result independently. No service was
contacted and no SGD examples were used to fit the E37 models.

To reproduce the source audit with raw files outside the code repository

```sh
sha=e852981ae34990f4358979625854259302feaa78
folder=../external-data/schema-guided-dialogue/$sha
mkdir -p "$folder"
curl -fsSL "https://codeload.github.com/google-research-datasets/dstc8-schema-guided-dialogue/tar.gz/$sha" -o "$folder/source.tar.gz"
python experiments/e37_planning/services.py
```

## Discovering candidate calls from replies

[discover.py](discover.py) tests a restricted form of [DS04](../../docs/specs/DS/DS04-self-learning.md).
It uses no language model, hand-written answer templates or reference calls for
proposal generation. It runs a local query and field projection over recorded
catalog data. This offline audit does not yet compile these service requests
into TWires. No transaction or external API call is attempted.

1. Split training dialogues by SHA-256 of the dialogue identifier modulo two.
   Construct a catalog for each half from service names and returned records.
   Each dialogue can only query records from the other half. The catalog is
   incomplete and may contain records from other sessions for the same service.
   This is a simulation for research, unsuitable for personal account queries.
2. Consider only nontransactional methods with at least one required argument.
   For every system turn use the earlier utterances, including the current user
   prompt, to propose values for mandatory parameters. Match contiguous
   sequences of case-folded word tokens. Execute all supported combinations
   in the opposite catalog. The expected reply is unavailable to this step.
3. Look for a returned field whose value occurs in the reference reply and
   has not yet been said. A strict candidate must have exactly one matching
   request, with at least one such value exclusive to that request across
   the catalog. A request here is service, method and required parameters.
   Optional parameters are omitted. Multiple matching fields are allowed.
4. Only then read the hidden annotations for grading. The field must match
   both key and value in a recorded result. This is evidence for a detail,
   not proof that the entire reply, entity or chosen plan is correct.
   Inspect the timing of prior calls before interpreting apparent false positives.

The [audit](discover.json) considered all 164,982 system turns. There were
50,623 annotated calls and 30,388 calls to methods considered by this search.
959,309 local candidate queries returned at least one row. Results below are
exploratory training-split counts. The reference calls were used to evaluate
the discovery process. They are not a held-out test for a trained planner.

| Condition | Turns | Same method and required arguments plus matching field at this turn | Also all arguments | No call at this turn |
|---|---:|---:|---:|---:|
| Any candidate matches a new value | 40,660 | 11,684 | 6,259 | 16,513 |
| Exactly one matching request | 17,198 | 5,106 | 3,063 | 7,074 |
| Also an exclusive value | 5,858 | 2,593 | 1,673 | 2,657 |
| First strict occurrence in a dialogue | 3,650 | 2,474 | 1,671 | 923 |
| Later strict occurrence | 2,208 | 119 | 2 | 1,734 |

The first row counts existence among multiple alternatives. For the strict
filter, 2,582 of 2,657 turns with no call had an earlier result for the same
required query containing the matching field. The earlier results are
privileged information for auditing. Using only text to flag a repeated
inferred request identifies 2,208 reuse candidates. Of those, 1,719 have
both a matching earlier field and no current call.

For 1,430 of those 1,719 later turns both details were present in the result
of the first inferred call at the predicted turn. Requiring exact arguments
on that initial call leaves 1,022. Requiring a single record matching the
first detail that also supplies the later detail leaves **499**. These are
later turns, not necessarily distinct dialogues. Other follow-ups may refer
to a different record by design.

The separate dataset repository contains only source pointers and field names
in eight sgd-evidence modules. Each later turn links to its initial lookup.
The 1,671 initial matches and 499 follow-ups were filtered using privileged
reference information. They are candidates for building examples. None has
been validated as a complete SOP conversation plan. No fluency evaluation
was performed. The raw training archive stays external.

Run `time python experiments/e37_planning/discover.py` after downloading the
archive. On the local Spark the audit and evidence export took 27.4 seconds
with one CPU process. This excludes parsing, planner training and rendering.

## Learned selection on controlled data

[Per-seed results](summary.json) include every test item and the paired role
probe. Each column uses the same inputs for both seeds. The two arms had
identical labels and updates. None of these scores measures fluent prose.

| Model | Literal selected / 1,541 | After lookup / 338 | Both owners right / 32 | Same halt for both / 32 |
|---|---:|---:|---:|---:|
| Updated state 1 | 584 | 211 | 4 | 28 |
| Updated state 2 | 588 | 210 | 2 | 30 |
| Initial state 1 | 605 | 229 | 0 | 0 |
| Initial state 2 | 590 | 216 | 0 | 0 |

The final columns use assignments in earlier turns. Both modes failed
all 64 questions after four more recent distractors. Changing only the
state representation leaves ownership unresolved. The next experiment
preserves the speaker and the owner separately.

`python experiments/e37_planning/timing.py` took 3.53 seconds for 1,000
distinct successful lookup and halt examples, including 0.66 seconds to load
cached readings and 2.87 seconds to search 2,745 inputs, execute, check the
literal and encode the observations. Use the same WIREVM_CACHE as above.
See [timing.json](timing.json). This timing excludes reading raw text,
language generation and training.
