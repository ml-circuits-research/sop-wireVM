[Specifications](../README.md) › DS36 Tool dialogue

# toolVSS · Dialogue through executed SOP calls

> [UR-56](../UR.md#ur-56-dialogue-through-tools) · [FS-30](../FS.md#fs-30-dialogue-planning)
>
> "as prefera s anu el gernam cu LLM-uri ci a fie un fel de invatare din exemple."

## Public interface

`toolVSS` is a dialogue strategy alongside `wireVSS`. Both consume an ordered
user turn of syntax circuits, return sentences and circuits, and support
session reset. Only the internals differ. toolVSS learns operation and
argument selection, then executes the operations in a session. The client
never chooses an internal planner. See [E42](../../../experiments/e42_toolvss/README.md).

## Decision

Freeze the E29 browser demo. End E36 at 36 SODA modules, retaining both
checkpoints and the three specified measures for the final analysis. Retain
the readers, VSA code, decodeNL, the previously read SODA corpus and Wikipedia
definitions with their existing provenance. A free-text fallback is disabled.
The next product target is bounded conversation with explicit session memory.
No language model writes plans, paraphrases, tool results or scores for this path.

## Execution

1. The channel supplies the turn order and participant identities. The reader
   supplies the syntax. A dialog.turn references every original wire in order.
   The text cannot grant itself a different speaker. A turn index is unique
   within a conversation, and local wire IDs are remapped together.
2. [The toolVSS policy](DS32-three-architectures.md) scores the current legal menu.
   The VM executes a call before scoring again. Working memory holds typed
   intermediate facts, result references, calls and source identities.
   Numerical precision and evidence links survive until rendering.
3. The final language-bearing result must consist of syntax circuits obtained
   from soplang-nlu. The E38 pilot caches the real decodeNL output of each
   eligible circuit, validates it with validateSyntax, reads it back with rVSS
   and requires equality. A single factual value ends with a period. No
   unverified value is synthesized. The cached surface inventory limits the
   pilot. A production reader must also certify newly encountered values.
4. Successful halt commits a session update. A rejected speculative branch
   must never write to the live conversation. Every answer is attributed to
   its actual author, even when it reports something learned from someone else.

## Dialogue and provenance

A user saying “Your name is Borel” produces a turn with speaker user and
listener assistant. A stored property belongs to the assistant. A later
correction creates a second record. The latest explicit value for the same
owner and property serves current recall. Keep earlier records for historical
questions. The application must distinguish simultaneous claims, attributed
claims, questions, denials and corrections before using that rule generally.

Turn metadata alone is insufficient for books, documents or reported dialogue.
[Source coordinates and nested annotations](../../../wirevm/tools/evidence.py)
are represented explicitly for reader-supplied passages. Attribution is
currently provided by the caller. Automatic extraction, contradiction
resolution and citation in generated replies are open. The proposed
semantics below extend beyond the E38 benchmark.

| Layer | Required information | Permitted use |
|---|---|---|
| Source | stable document ID, revision digest, origin URI if available | find the exact version |
| Passage | source reference, sequence, evidence span and syntax references | order and quote the evidence |
| Statement | passage or turn, subject, relation, object, polarity, time, modality | index one claim independently of its neighbors |
| Attribution | statement, agent, parent statement or quote, confidence | follow who reported a claim at each level |
| Revision | predecessor, later claim, scope and effective time | retain history without silently merging contradictions |

For “Ana says Dan said he was leaving”, preserve three distinct roles.
The author of the outer message can report Ana's claim about Dan. A pronoun
inside the embedded clause may remain unresolved. An attributed claim is
not sufficient to set a user preference, change identity, trigger a tool
with external side effects or state an unqualified fact. Require a compatible
source and explicit authority before mutating state. If two sources disagree,
keep both and qualify the answer. A citation must identify the retrieved
passage. A model weight or a repeated word is insufficient.

Test with identical sentences under swapped speakers, quotation depth,
corrections out of order, contradicted documents and missing passages.
Measure speaker, owner, evidence span, attribution chain and abstention
separately. Do not claim long-context comprehension from short role tests.

## Tool scope

| Group | Pilot behavior | Later work |
|---|---|---|
| resolve, note, recall, select | possessive assignment, source turn, latest exact owner and field, single value | indirect speech, ambiguity, multiple results, temporal questions |
| social, clarify, scope | greeting, thanks, farewell, clarification and uncertainty variants | explicit capability limits and grounded alternatives |
| appraise, react | small external tone lexicon with an uncertain state | target of sentiment, contrast, irony and mixed evidence |
| ask-about, reflect | ask-about has a generic prototype without trained evidence | ask about missing slots, perspective change preserving negation |
| vary, say, halt, join | vary chooses an unused wording in the same group, then the least recently used. say emits the certified circuit. halt selects its root | join independent clauses with separate references |
| define, kb-find, deduce, arithmetic | existing lookup, proof engine and arithmetic stay separate | definition with a verified source and a composed answer |

The tools contain handwritten semantics. The planner learns choices.
Report forced transitions separately. A deterministic contract path after a
single learned decision is evidence for routing only. The next comparison
should require a second choice conditional on the result, such as choosing
a field, changing a constraint or asking which of two records the user meant.

## Reasoning on syntax circuits

> "as vrea sa identificma clar mecanisme de reasonign pe firele syntax"
>
> "in timpul pregatuirii datelor sa apelezi dedcutiile astea"

[E43](../../../experiments/e43_inference/README.md) connects a restricted
part of [DS28](DS28-meaning.md) to [the rule engine](DS09-engines.md).
The tool follows typed references to identify roles. A session assertion can
bind a named entity to a WordNet sense. A graph walk returns ancestors and
the actual edges traversed. The SOP engine applies membership inheritance,
explicit universal premises, disjointness and joins on shared entities.
The VM keeps a proof with the verdict. No automatic promotion of quoted,
uncertain or model-generated statements to trusted facts is authorized.

[E44](../../../experiments/e44_discovery/README.md) uses these operations
outside the trained policy. A description may have a supported relation
without a verified rendering or call sequence. A replayed binding may have
a verified call without any learned choice. Record the two separately.
Hold the question fixed and change relevant facts. Also reorder or change
irrelevant facts, withhold a premise, reverse a relation and include
conflicting evidence. Grade the effect and proof rather than requiring a
single prescribed program. Only mixed, previously unseen scenarios can
test the learned decision to invoke deduction.

## Discovery and evaluation

Use [DS04](DS04-self-learning.md) with separate gates for value, speaker,
source record, state transition and rendered syntax. Search only over
typed calls, prune equivalent states and replay every accepted route on
a new VM. Check repeated patterns and counterfactual variants. An identical
answer from another owner, a different row or an irrelevant operation must
fail. Retain alternatives when they produce identical justified effects.
Use gold replies only for discovery and testing. Independently measure what
the model can execute without seeing them. Guide later search with the trained
policy only after clean evaluation. Avoid writing predicted answers back as truth.

The owner also allows reconstruction from a known answer during offline
preparation, provided no step gets a fact from that answer. In
[E46](../../../experiments/e46_proofs/README.md) a hint changes only the
order of legal candidates. Record blind and guided outcomes separately.
A proposal is a requirement until its premises are proved. Replay only the
operation names and argument references on the original inputs. Require
source paths for derived claims, reject unused calls, and check for competing
answers over the full context. Swap the hint, change the facts and remove
each indispensable premise. A plan found only with guidance must never be
reported as an unaided success. Treat timeouts separately from failed proofs.

[E45](../../../experiments/e45_meaning/README.md) gives a scoped test for
equivalent answers. The expected answer may be a fragment. Compare the
proved subject, relation, polarity and argument roles as applicable to the
question. VSA proximity alone cannot certify an answer. Leave unsupported
constructions unverified. These gates currently cover only a narrow fragment
of who-questions. The training mixture and runtime policy remain unchanged.

For each experiment fix one primary measure before evaluation. The first one
is both ownership questions correct per context, using the same stored state.
Also report all prior turns correct, conditional success when retrieval was
possible, verified plan coverage, source errors and generated dialogue quality.
Future gates are over 95% in familiar families and over 80% on unseen wording.
Below 60% warrants separate oracle-reader, oracle-retrieval, and oracle-plan
controls before attributing failure to the word encoder.

Hold out values, formulations, combinations, complete sessions and long
histories. Audit corpus coverage by tool and unhandled circuit shape.
Publish small immutable manifests and bounded CSV parts in the dataset
repository. Publish the browser version only after Python and JS agree on
the chosen calls, state updates, syntax and rendering. A successful schema
check alone cannot certify conversational quality.

## E48 and E49 implementation

The owner permits restricting the family by source module when discovering
training labels. Every retained trace must still execute on the original
inputs. At inference, hide the label and score the complete legal menu.
See the [training sources](../../../experiments/e48_reasoning/README.md)
and [evidence controls](../../../experiments/e49_controls/README.md).

Format 2 retains a submitted user turn even when no assistant action
completes. It leaves the assistant slot empty. Uncommitted tool results
and generated assertions cannot supply user premises. The optional audit
shows lexical counts, affected subject, scope, source references, proof
paths and competing calls. A cue describes evidence about an utterance.
It is never a stored fact about the user's emotional state.

## Interpreting the answer to an open question

> “botii clasici d8nainte de LLMs nu aveau idei bune care potnfi ampliricate de straturile neuronale, de analiza noastra syntactucaz sa ii gwenralizam cumva?”

[E76](../../../experiments/e76_open_move/README.md) tests the narrow case where the preceding system action is known. Earlier tests preserved the speaker in session history and changed later choices after observing tool results. They did not give a controlled estimate of the value of a pending dialogue move on ambiguous short replies. The event expectations in E54 describe likely consequences of world events, a different question.

Three classic designs suggest a division of work.

- [GoDiS](https://aclanthology.org/W00-0302/) associates short answers with questions under discussion. A dialogue can keep more than one issue open.
- [RavenClaw](https://www.cs.cmu.edu/~air/papers/2003/ravenclaw.pdf) distinguishes task-specific steps from shared discourse behavior such as clarification, suspension and resumption.
- [Hybrid Code Networks](https://aclanthology.org/P17-1062/) model decisions with a neural component while software tracks application state and constrains allowed actions.

The controlled SGD result supports retaining a record of the assistant's own last operation. It supplied the known previous system act types from the corpus. It did not test recovery of a pending argument or any executed task. A lexical control gave essentially the same result on short utterances as the explicit syntax features. The reader remains useful for preserving roles and references, a separate property that needs its own test.

### Proposed next integration, pending evaluation

A conversational tool that actually asks a question can retain its source turn, addressed participant, expected property, value type and source event or offered object. Keep these references in dialogue state alongside the original clauses. They are tentative until the relevant reply arrives. The reader still supplies only syntax. No inferred interpretation changes the original assertion.

For example, “Friday” can supply either the departure or the return date. The classifier proposes an answer to a previous request. A tool checks the open property, the participant, and the value's compatibility with that property. Only a compatible answer can bind that value. An explicit correction can supersede a binding with a new citation. A question back to the bot can suspend the request. A new topic or a refusal must not silently supply a value. If two pending questions fit equally well, request clarification. A predicted acknowledgment alone grants no authority to take an external action.

Evaluate the same input with the earlier operation changed, removed or interrupted. Include new subject values, revised answers, changed participants and side questions. Compare exact argument, owner and source, erroneous assignments, question repetition and a completed read-only tool chain. Require each policy to see the result of its own preceding action. Keep corpus-provided prior actions as a separate diagnostic. A complete user-visible answer is the unit of success for that test.

[E77](../../../experiments/e77_open_turn/README.md) implements a bounded version of this proposal for a visible list. A [dialog.issue](../../../schemas/tools/open-turn.sop) refers to the actual question and the originating user's request. Every revision has its own provenance. Replacing results invalidates old references. An intervening persona question may keep the issue open for one more turn. The neural user-act cue did not increase exact reference decisions on the official SGD test split. The separate execution test showed that a learned policy can still try to reuse unavailable content even with the correct record in hand. Checking those public preconditions before choosing an operation improved complete execution. The result is limited to one issue and one read-only service.
