[Specifications](../README.md) › DS28 Meaning in memory

# Meaning in memory: tying pronouns and connectives, lifting syntax to statements, goals and preferences

> **DS28.** Proposed; the contracts are accepted by the SOP Lang engine.
> **Requirements:** [UR-41](../UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals) · **Functions:** [FS-18](../FS.md#fs-18-more-semantics-in-memory-step-by-step) · **Qualities:** [NFS-11](../NFS.md#nfs-11-robust-to-the-nuances-of-natural-language)

## Abstract: the request, in the owner's words

> "In goal-to-tool I tried, and I think I failed, to make the semantic-goal formalisation executable. We are trying to do this directly from the syntax formalisation. The aim would be to reduce the ambiguity of natural language further. A problem that we could still have is that we do not have the resolution of pronouns and of the linking words between sentences. The question is whether, in the syntax formalisation and in the examples, we keep enough information for the system to learn by itself to make these links. It seems useful to have tool wires that link the pronouns and the linking words, that rewrite WMem towards wires with a schema like that of knowledge, a schema of preference and schemas to express goals, maybe even towards semantic-goal, so that we eliminate the less informative syntax wires from which we start; but it should happen naturally, step by step. Now the focus is on how we can help the virtual machine bring into memory more semantics and more clarity about goals, with the relations between the parts clearer and more complete. We will no longer measure the performance of this phase individually, because it is difficult and expensive. Maybe a core of the use of these aspects will exist in the base training, perhaps so that we can answer questions about a text: what something refers to, what the reference is, what the goal is." ([UR-41](../UR.md#ur-41-more-semantics-in-memory-pronouns-linking-words-goals))

The machine starts from syntax wires. This page: what those wires keep and lack for tying a text together;
why the ties should be explicit steps and not left for the model to absorb; a proposed set of meaning wires and
the TWires that lift them, step by step; what the semantic-goal layer contributes; where the training labels
come from; how to judge the idea without measuring this phase alone. Proposed, not built: the contracts are in
`schemas/proposed/meaning.sop`, with an example the SOP Lang engine accepts.

## 1. The position

goal-to-tool tried to make a complete semantic reading (semantic-goal) executable, and the reading was the
part that failed: its tools resolved 53 of 56 questions when given the right call and 27 when the call came
from the reader ([Brought over from goal-to-tool](DS27-from-goal-to-tool.md#what-goal-to-tools-results-teach)).
This machine starts one layer lower, from syntax, which commits to less. The cost: nothing in memory says what
"she" stands for, what "because" means, or what is asked.

The proposal: **bring meaning into memory by small, checked steps, only as far as a problem needs it.** A step
ties one pronoun, names one connective's meaning, or lifts one clause to a statement with roles. Meaning wires
are added beside the syntax wires; the syntax wires they stand for then leave the menu. No complete or
universal reading is ever required.

## 2. What the syntax wires keep, and what they lack

| Needed to tie a text | In the syntax circuit? | Remedy |
| --- | --- | --- |
| the pronoun itself | yes: a `syntax.nominal` with `head="she"`; every word of the text is in one wire | — |
| the connective word | yes: `marker=` of a `syntax.relation` ("because", "to"), `conjunction=` of a coordination, `discourse=` or `modifier=` of a clause | — |
| order of mentions | yes: the adapter numbers wires in text order | — |
| links across sentences | **no**: each sentence is read alone; no wire ties two sentences | the steps of this page |
| where a sentence ends | **no**: the joined circuit does not mark it | the adapter adds the sentence number to each clause: deterministic, no reader change |
| number, gender, animacy of a nominal | **no**: syntax has no such keys | from the lexicon where it is known (closed-class words of `w.lang.en`, given names of `k.people`); learned from the word otherwise |
| base form of a verb, roles of its nominals | **no**: `verb="gives"`, `subject=`, `complement=` | the lexicon's irregular forms; frames; the `tool.fact` step |
| what is asked | partly: `form=interrogative` and the question word | the `tool.ask` step |

So the information to learn the ties is there, with two cheap additions by the adapter (sentence numbers,
agreement features from the lexicon). What is missing is not information but a place to write the decision.

## 3. Why explicit steps, not ties the model absorbs

A model can absorb a tie: its features follow references from a candidate wire, and it could learn that a
quantity after "she" belongs with the last woman named. The present model M0 does not: its features leave out
whose number a quantity is, and a question about a named person's number, with two people in the text, was
solved 0% (*measured*, [Teaching a TWire](DS29-teaching-a-twire.md#two-findings-that-changed-the-specs)). Three
reasons to make the tie a step, rather than widen the features:

| | Absorbed by the model | An explicit step (`tool.refer`) |
| --- | --- | --- |
| Where the decision lives | in weights, once per later call that depends on it | in one wire, read by every later call, by engines and by checks |
| Can it be checked or undone | no | yes: agreement and order are checked when the call is made; a fork undoes it |
| What trains it | only the final answer, and only when a wrong tie changes it | the same, plus direct examples (who does "she" mean), plus data annotated for coreference |
| Can the machine answer "what does this refer to" | no | yes: the answer is the wire |

Engines need it most: a rule over `parent(Ana, Dan)` cannot fire on "her mother" until "her" is tied.

## 4. Why small steps may work where one complete reading did not

| A complete semantic reading | Lifting step by step |
| --- | --- |
| every sentence, every role, all at once | only what the problem needs; the rest stays syntax and stays usable |
| one error anywhere spoils the circuit | an error is one wire, local, checkable, undone by a fork |
| trained on annotated readings, which are scarce and costly | trained on solved problems: a tie is right when the trace it belongs to is verified |
| must be universal | grows by domain: new roles, kinds and frames are wires of the KB |

What this does not fix: a clause the syntax reader got wrong stays wrong, and a tie that no check and no
answer depends on is never corrected. The second is acceptable: it also does no harm.

## 5. The design

**Three levels**, and the model is asked only at the second:

1. **Decided by the run time or by rules, at load.** Sentence numbers; connectives with one meaning ("because");
   a pronoun with one candidate that agrees; clauses a reading rule covers ([Engines](DS09-engines.md)).
2. **A TWire, where there is a choice.** Two candidates for "she"; "since" as cause or as time; a verb with
   two frames.
3. **Left as syntax.** Whatever no step needs.

**Meaning wires** (`meaning.*`). Names of roles and types follow semantic-goal where it has them.

| Wire | Says | Example |
| --- | --- | --- |
| `meaning.same` | two mentions are one thing; things are the connected groups | `@m1 meaning.same mention=$w5 to=$w2` ("She" is Ana) |
| `meaning.link` | how two clauses are tied; the kind is a wire of the KB (cause, condition, purpose, result, concession, contrast, sequence, addition, alternative, time) | `@m4 meaning.link from=$w4 to=$w9 kind=$k1` (gives … because … is hungry) |
| `meaning.fact` | a statement with roles: concept, agent, theme, recipient, possessor, location, time, origin, destination, amount, property, polarity; `source=` the syntax wires it stands for | `@m6 meaning.fact concept="give" agent=$w2 theme=$w6 recipient=$w7 source=$w4 source=$w5 source=$w8` |
| `meaning.ask` | what is asked: about what, which kind of answer (amount, thing, yes-no, reason, time, place, manner), unit | `@m8 meaning.ask about=$w2 about=$w13 wants=amount unit="apples"` |
| `meaning.prefer` | a preference or a rule someone states, with its strength (must, should, likes, avoids, never); promoted to CTXT and kept in force like the statements of [Context](DS11-context.md) | "I never eat nuts" |

**TWires.** Parameters are references, as everywhere.

| TWire | Parameters | Menu (what can be offered) | Refused when |
| --- | --- | --- | --- |
| `tool.refer` | `mention`, `to` | `mention`: a nominal that is a pronoun, a repeated noun or a definite description; `to`: an earlier nominal that agrees in number and gender where the lexicon knows them. Usually one to four candidates | tied to itself or to a later mention; agreement known and violated |
| `tool.link` | `marker`, `as` | `marker`: a relation or coordination with a connective word; `as`: a kind that a `meaning.marks` wire of the KB allows for that word | the word does not mark that kind |
| `tool.fact` | `clause`, `frame` (only if the verb has several) | clauses not yet lifted | a role the frame requires has no nominal |
| `tool.ask` | `clause` | interrogative clauses | — |
| `tool.prefer` | `clause` | clauses whose words mark a preference or a rule | — |
| `tool.settle` | `wire` | meaning wires | — |

**Nothing is rewritten.** Working memory stays append-only ([The machine](DS01-machine.md)). A meaning wire names
its syntax wires in `source=`; `tool.settle` takes those out of the menu, as `tool.drop` does, and they stay in
memory with their provenance. Three effects: the menu shrinks (its cost grows with the square of the wires,
E1e); a wrong lift can be undone; and "where does this come from" always has an answer.

**The example** (`schemas/proposed/meaning-example.sop`): "Ana has 5 apples. She gives 2 to Dan because he is
hungry. How many apples does she have?" Fourteen syntax wires; three `tool.refer` calls tie "She", "he" and
"she"; one `tool.link` names "because" as cause; three `tool.fact` calls and one `tool.ask` lift the clauses. After
them, arithmetic chooses among `meaning.fact` wires whose `possessor`, `agent` and `recipient` name Ana and Dan, not
among words. *Checked:* the engine accepts the example under the schema and refuses it when a value is outside
its enumeration.

## 6. Who reads meaning wires

**Today: nothing.** The wires and their TWires are proposed; no code writes them, and every consumer below still
reads syntax wires. The one mention in code is `meaning.prefer` in the list of types kept in force
(`VM.IN_FORCE`), reserved so that context needs no change when the wire exists.

Their purpose is to give every later step one form to read, whatever the sentence looked like. Each consumer,
what it reads now, and what it would read:

| Consumer | Reads now (syntax) | Would read | What changes |
| --- | --- | --- | --- |
| **The model**, choosing the next call ([DS15](DS15-model-in-sop-terms.md)) | the words reached from a number along syntax keys: `subject`, `complement`, `verb`, `marker` | the roles of the `meaning.fact` that holds the number: whose it is (`possessor`, `agent`), who receives it (`recipient`), what is done (`concept`) | the model sees whose number a quantity is. M0 cannot today, and a question about one named person's number among two was solved 0% ([DS29](DS29-teaching-a-twire.md#two-findings-that-changed-the-specs)). A description by roles is also what makes the encoder generic over wire types (D10) |
| **`tool.halt` and the checks** ([DS10](DS10-thinking.md)) | the interrogative clause: "how many" and the head of its nominal | `meaning.ask`: `wants=` (amount, thing, reason, …) and `unit=` | `answer_unit_fits` and `fact_fits_question` read one wire instead of a clause shape |
| **Engines** ([DS09](DS09-engines.md)) | reading rules that match one sentence shape (`worlds/kin/rules.sop`: "X is the mother of Y") | `meaning.fact` with its roles | a domain rule matches roles once, instead of one reading rule per way of saying it |
| **Context** ([DS11](DS11-context.md)) | statements kept as syntax wires; only `vm.bound` is in force | `meaning.fact` kept as information; `meaning.prefer` in force, as a check (must, never) or a weight (should, likes, avoids) | a rule said in conversation constrains later answers |
| **Decomposition** ([DS24](DS24-decomposition.md)) | — | `goal.goal asks=` a `meaning.ask`; each subgoal asks one | a goal says what it asks in a form a check can read |
| **Events and documents** ([DS20](DS20-narratives-and-documents.md)) | — | an event is a `meaning.fact`; `event.before` orders two | order, summaries and stories rest on statements, not on clauses |
| **Lookups in the KB** ([DS25](DS25-knowledge.md)) | the words of a nominal | the concept and roles of a `meaning.fact`, matched against statement wires | a lookup can ask for a relation, not only a word |
| **Questions about a text** | — | the meaning wire itself: "who is *she*?" is a `meaning.same`; "why does she give?" is a `meaning.link` of kind cause | one call and `tool.halt`: a complete, checkable trace, usable as training data (section 8, where the labels come from) |

**In a run**, in order: the circuit is loaded; level 1 adds what needs no choice (a pronoun with one candidate,
"because"); the model then chooses among all calls on the menu, meaning steps and arithmetic alike, with no fixed
phase for "understanding first"; `tool.settle` takes the syntax wires that a meaning wire stands for out of the
menu; later calls choose among meaning wires and numbers. The model learns when a meaning step pays, from the
traces where it was needed (section 8).

## 7. What semantic-goal contributes

Its vocabulary, not its method. The schema (soplang-nlu `schemas/semantic-goal/schema.sop`) has 20 wire
types and about 60 keys, settled case by case; that work is reusable as names and as a target to grow toward.

| semantic-goal | Here |
| --- | --- |
| roles: agent, theme, recipient, possessor, location, time, source, destination, cause, condition, purpose, result, concession | the same names, as keys of `meaning.fact` and kinds of `meaning.link` (`source` of a movement is `origin` here, because `source=` names provenance) |
| "pronouns do not appear as values: each becomes a reference" | `meaning.same`, then roles that refer to the first mention |
| types info, query, task, constraint, preference | `meaning.fact`, `meaning.ask`, `goal.goal` ([Decomposition](DS24-decomposition.md)), `vm.bound`, `meaning.prefer` |
| the other types (opinion, suggestion, commitment, agreement, …) and keys (tense, aspect, modality, certainty, …) | not taken now; added when a task needs one |
| one complete circuit per message | never required |

**A future task, not for now:** removing semantic-goal support from soplang-nlu. The condition to decide it:
on the same problems, the machine with meaning steps does at least as well as the machine given
semantic-goal's output as extra wires. Until that is measured, the layer stays where it is.

## 8. Where the labels come from

| Source | How a tie gets its label | Cost |
| --- | --- | --- |
| **By construction** | the micro-world generates texts with pronouns and connectives and knows every tie | none |
| **By search** | a tie is a hidden step of a solved problem: the search tries the few candidates, and the tie is the one whose trace is verified. The twin check applies: a twin problem where the other candidate is right separates a lucky tie from a learned one | CPU |
| **Questions about the text** | "Who is hungry?", "Why does she give?", "What is asked?": the answer is the meaning wire, so one call and `tool.halt` make a complete, checkable trace | none in the micro-world |
| **Annotated data** (from memory: confirm sizes and licences at intake) | coreference: GAP, WinoGrande and the Winograd schemas, PreCo, LitBank; bAbI tasks 11 and 13 as a generated start; OntoNotes needs a licence. Connectives: the DISRPT collections; the Penn Discourse Treebank needs a licence. Each annotation becomes one `tool.refer` or `tool.link` call | a converter each |

A language model may propose ties for unlabelled text; they count only when a verified trace uses them.

## 9. Judging it without measuring this phase alone

Measuring the quality of readings by themselves is costly and was not decisive in goal-to-tool. Four cheap
signals instead:

| Signal | What it shows |
| --- | --- |
| End tasks with and without the meaning TWires, same data, same model | whether the steps help at all |
| Questions about the text, as tasks in the base training | whether ties are right, on texts where the answer is known |
| Menu size and steps per problem after `tool.settle` | whether lifting pays for its own steps |
| Share of ties decided at level 1 against level 2 | how much is left to the model |

**Where it should help most:** engine tasks (kinship, rules), context and preferences, long texts. **Where it
may not:** arithmetic problems whose numbers decide the trace whoever owns them. **The risk:** more steps per
problem, so more places to err; the reply is level 1 (most ties cost no step) and the local checks.

## 10. First steps

| # | Step | Size |
| --- | --- | --- |
| 1 | The adapter adds sentence numbers and agreement features | small |
| 2 | `tool.refer` and `meaning.same` as a tool module; micro-world families with pronouns, each with a twin; questions about the text | small to medium |
| 3 | The comparison: ties absorbed by the model, ties as steps, ties given (the ceiling) | an experiment |
| 4 | `tool.link` with `meaning.marks` from the lexicon's connectives; `tool.ask` feeding the checks that now read the question from syntax | small |
| 5 | `tool.fact` over frames, `tool.settle`; menu size before and after | medium |
| 6 | `meaning.prefer` into CTXT; the semantic-goal comparison of section 7 | later |
