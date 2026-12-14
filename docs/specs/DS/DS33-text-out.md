[Specifications](../README.md) › DS33 Text out

# Text in, text out: syntax wires as output

**Current dialogue work** follows [DS34](DS34-chat.md) and the [Spark instructions](../../../spark/README.md).
The earlier plan below describes the original experiments. For chat, run the three VSA strategies and
decodeNL before any tool training. Use the CSV layout in [dataset](../../../dataset/README.md).


> **DS33.** Built and smoke-tested (E9); the runs at scale are prepared for the DGX Spark.
> **Requirements:** [UR-50](../UR.md#ur-50-text-out-as-a-pure-llm-syntax-wires-in-syntax-wires-out-beside-the-tool-wires), [UR-51](../UR.md#ur-51-a-small-assistant-general-simple-talk-from-a-base-model-the-domain-from-tools-in-a-browser), [UR-52](../UR.md#ur-52-language-first-then-tools-on-the-same-model-a-25m-model-estimates-per-strategy), [UR-53](../UR.md#ur-53-where-a-word-gets-its-meaning-keeping-fluency-when-fine-tuning-on-tools), [UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside), [UR-05](../UR.md#ur-05-a-model-predicts-the-next-twire) · **Functions:** [FS-26](../FS.md#fs-26-text-to-text-data-read-by-soplang-nlu), [FS-27](../FS.md#fs-27-a-model-that-writes-syntax-wires-and-text) · **Qualities:** —

## Abstract: the request, in the owner's words

> "I would train the system to also produce only text, like a pure LLM, so not only planning: practically, syntax wires go in and syntax wires come out, besides the tool wires. Do you see a problem? You can use soplang-nlu to generate the test data from text to text; prepare the specifications and the infrastructure, we will move to my DGX Spark machine. Do you see a limit? From syntax wires back to text one can go easily, even if it will not be as elegant as an LLM. How do you estimate?" ([UR-50](../UR.md#ur-50-text-out-as-a-pure-llm-syntax-wires-in-syntax-wires-out-beside-the-tool-wires))

> "Is everything committed; if I start a session there, will it know what it has to do? How big must the dataset be to reach the level of GPT-2 or GPT-3, an estimate? The idea would be that for text, simple talk, I have something decent; for solving specific problems I have the tools. So do not start from TinyStories: take a dataset of general talk, common sense, to have a base, and then train it (a kind of fine-tuning on using tools in a certain domain). The aim is to be able to make, for example, a small assistant on a web page or in a game. It will be limited but far above a classic chatbot, somewhere in the middle. How big will the models be, can they run in a browser?" ([UR-51](../UR.md#ur-51-a-small-assistant-general-simple-talk-from-a-base-model-the-domain-from-tools-in-a-browser))

> "I would like a small model that can run in the browser, 25M would be ideal. Which of the 3 strategies do you think we should start with first, could we do all 3? We will have two models, one that predicts and one that makes text from wires, you say. Cannot the one that predicts wires from text be small, I also have the schemas, can they not help? I would change the plan, so that first we make language models that hold some conversations, and then on the same model we put the calling of tools, given that for us the tools are wires. Are there no chances that a small model on wires is better than one on texts? Our models will not hold tokens or strings, at least the VSA ones will hold VSA vectors, is that not so? The search-based strategy is more complicated. Why do you not make me the estimates per each strategy, something seems off in what you say." ([UR-52](../UR.md#ur-52-language-first-then-tools-on-the-same-model-a-25m-model-estimates-per-strategy))

> "Rename that CLAUDE.md and call it START-GUIDE.md, so that I know how to start the session. I want to analyse this: a random vector says nothing about meaning (cat is no nearer to dog than to tax); it can be solved by binding the word to its kinds, taken from the knowledge base. I did not understand whether this is a real problem, why it does not learn from use when it is trained, what exactly you want to do. If on these general-talk models I do fine-tuning on tool use, do I not risk that it loses its fluency in talking? Can I do something?" ([UR-53](../UR.md#ur-53-where-a-word-gets-its-meaning-keeping-fluency-when-fine-tuning-on-tools))

> "Do it to the end. Make the syntactic analysis of the text come from outside, from the soplang-nlu library." ([UR-45](../UR.md#ur-45-the-syntactic-analysis-comes-from-outside))

This page: how the machine also writes text, as a language model does, by writing syntax wires that are then
turned back into words; where the training data comes from (soplang-nlu reads it, no labelling by hand); what
was built and measured here; what runs on the DGX Spark; the limits seen so far, and the estimates. Code:
`wirevm/wireseq.py`, `wirevm/textdata.py`, `wirevm/wirelm.py`, `spark/`. Tests: `tests/test_wireseq.py`.

## 1. The idea

Today the model reads syntax wires and writes only tool calls. Here it also writes **syntax wires**: the
sentences it means to say, in the same form soplang-nlu gives for a sentence it reads. A second model, trained on
the same readings, turns a circuit back into its words.

```
text in --soplang-nlu--> syntax wires --model--> tool calls and syntax wires --realiser--> text out
                                                         |                                   |
                                                    run by the TWires            read again by soplang-nlu:
                                                                                 the same circuit? (the check)
```

Why wires and not words: a sentence the model writes is a circuit the machine can inspect, check and keep in
WMem like any other wire; the numbers it states can come from tool calls run by the machine; and the reader gives
a free check of every sentence written: realise it, read it again, compare.

## 2. The data: soplang-nlu reads, nothing is labelled by hand

`python3 -m wirevm.textdata build` cuts texts into sentences, has soplang-nlu read each one, and writes rows of
four tasks. The discipline is that of the shared dataset (DS32): built once; the part (train or test) fixed by a
hash of the source text; a manifest in `datasets/` with counts, sources, licences, the reader and a SHA-256;
`textdata.load` refuses a file that does not match.

| Task | Input | Output | Source of the pairs |
| --- | --- | --- | --- |
| realize | the circuit of a sentence | its text | every reading is one example |
| document | — | the circuits of the sentences of a text, in order; every token learned from those before it | any corpus: what a language model learns, over wires |
| continue | the circuits of the sentences so far | the circuit of the next sentence | the same texts; test rows only, to measure `document` |
| dialogue | — | a conversation: each turn is its role (a `doc.turn` wire), then the circuits of its sentences | conversation corpora (SODA, chat data); training rows only |
| reply | the turns so far | the next turn | the same; test rows only, to measure `dialogue` |
| explain | a GSM8K question | each sentence of its worked solution: first the tool calls of that sentence, then the sentence's circuit; at the end `tool.halt` with the answer | GSM8K's solutions and their calculator notes (`<<48/2=24>>` becomes `tool.div a="48" b="2"`; a number made by an earlier call is a reference to it) |

Built here (`datasets/text-v1.json`): GSM8K, 8,792 problems, 68,402 texts read by soplang-nlu in 5 minutes on
one process; 78,368 rows. 400 problems were left out because a note is not `+ - * /` of numbers (powers,
percent signs), 5 because a sentence had no valid circuit.

| Task | Train | Test | Tokens per row (median / 90%) |
| --- | ---: | ---: | --- |
| realize | 54,202 | 5,819 | 100 / 177 |
| document | 7,849 | — | 259 / 425 |
| continue | — | 2,109 | 213 / 391 |
| explain | 7,581 | 808 | 586 / 963 |

On the DGX Spark the same command reads TinyStories (`spark/prepare-tinystories.py`; 2.7 million short stories in
simple English written by GPT-4, licence CDLA-Sharing-1.0), the corpus on which models of a few million numbers
were shown to write fluent stories. Any corpus of texts can be added the same way (`--corpus`).

## 3. Wires as tokens

`wirevm/wireseq.py` writes a wire as `<w> T:<type> K:<key> value ...`: a string as its words and `<e>`, an atom as
one token, a reference as `P:<n>`, the position of the wire it points to. Numbers are written digit by digit, so
any number can be written. A text is its words and punctuation, with a mark only where the spacing is not the
usual one, so the text comes back exactly. Both directions are exact (*measured*: 7,471 of 7,471 GSM8K circuits
and 7,473 of 7,473 texts). Nothing here knows a wire type or a key; they are tokens taken from the data.

What a model writes is turned back into wires by `tokens_to_wires`, which names every malformed piece (a pointer
to no wire, a stray token) and repairs nothing.

## 4. The model

`wirevm/wirelm.py`: a decoder-only transformer over these tokens, the input, `<sep>`, then the output, the loss on
the output. Sizes `tiny` (2 layers, width 128), `small` (6, 384), `base` (12, 768), `large` (24, 1024). On the
Spark it trains on the GPU in bfloat16; here it runs on the CPU as a smoke test.

Why a transformer and not the VSA model of DS31/DS32: one VSA vector holds a bounded number of wires before they
blur, enough for a problem, not for a story. The VSA encoding is kept where it fits: as the next comparison, each
input wire becomes one position, its VSA vector, instead of about nine tokens (section 7).

## 5. What was measured here

*Measured* on GSM8K questions read by soplang-nlu (7,471 circuits, 342,528 words):

| Question | Result |
| --- | --- |
| Which words of a text are in its circuit? | 99.93%. The reader puts every word in some wire; what is not kept is punctuation and spacing |
| Does reading the words of a circuit in the order of its wires give the text? | For 21.1% of whole questions, and for 60.9% of single sentences (1,000 test sentences). The circuit keeps the words, not all of their order: the rest must be learned |
| How much longer is a circuit than its text, in tokens? | About 5 times (median 252 against 52) |

The realiser, `tiny` (2.4M numbers), trained 4 passes on 54,202 sentences on the CPU (44 minutes), measured on
1,000 test sentences it never saw (`experiments/e9_text/cpu-realize-tiny.json`). It may write only the circuit's
own words, each once (the rule soplang-nlu's check applies to a reading), plus punctuation:

| Realiser | Same words in the same order | Exactly the text |
| --- | ---: | ---: |
| the words in the order of the wires (no model) | 60.9% | — |
| `tiny`, learned | 33.8% | 21.7% |

**The small learned realiser is worse than the wire order alone.** It skips a word, closes the sentence, then has
to put the skipped words after the stop ("Mary does her grocery on Saturday. shopping."). A model this size has
to learn every word's token to copy it; it does not. Two changes follow (section 7): the realiser should *point*
to the circuit's words instead of writing them (it then only learns order and punctuation), and it should start
from the wire order, which is already right for 61% of sentences, and learn the corrections. A first try on whole
questions, before the realisation was cut into sentences, gave 0% (whole questions are too long for this size).

What else was checked here: training and generation run end to end for every task (`document`, `continue`,
`explain`) on a tiny model for a few minutes; an untrained model gives 0% everywhere, as it must. Numbers for
these tasks come only from the Spark.

## 6. Limits seen, and estimates

| Limit | What it means | What to do |
| --- | --- | --- |
| The order of words is only partly in the circuit | following the wires gives 61% of sentences in the right order; the rest is learned. A small model writing words did worse (34%) | a realiser that points to the circuit's words and corrects the wire order; data is free and as large as the corpus |
| Punctuation is not in the circuit | commas and stops must be guessed by the realiser | measured in the realiser's exact score |
| A circuit is about 5 times longer than its text | 5 times more tokens to learn from and to write; attention costs up to 25 times more | one position per wire (its VSA vector) at the input; a key-value cache at the output |
| The model learns what the reader says, mistakes included | a wrong reading is a wrong example | accepted; a better reader of soplang-nlu gives better data with no change here |
| The rule "syntax wires come only from soplang-nlu" | still holds for the input; the output's syntax wires are written by the model | every written circuit is checked: valid wires, then realised and read again by soplang-nlu, and compared |
| Words never seen | written as `<unk>`; names and numbers of the question must be copied | a copy pointer to the words of the input (next) |
| Knowledge | a model trained on stories and GSM8K knows stories and GSM8K | the KB and the tools carry knowledge; the text model carries the language |
| The calls of `explain` hold numbers, not the machine's number wires | they run with the TWires' own functions, not yet inside the VM | write them in the machine's form (references to the lifted numbers) |

Estimates, to be replaced by the first measurements on the Spark (`spark/README.md`):

- **The way back (realise):** easier than writing text from nothing, since every word is given, but not free: 61%
  of sentences come back in the right order by the wire order alone, and a tiny model that writes words did worse.
  With a pointer to the circuit's words and hundreds of thousands of story sentences on the Spark, the expectation
  is well above 61%, not yet that it reaches every sentence; the measures are the exact share and the share read
  back to the same circuit.
- **Stories over wires (document):** by analogy with TinyStories, fluent simple sentences from a few million to a
  few tens of millions of numbers; here measured as the share of written circuits that are valid and that read back
  the same after realisation.
- **Worked solutions (explain):** low for models of this size trained on 7,581 solutions: choosing the right
  calls is the hard part, not the arithmetic, which the tools make exact. The measure is the share of right
  answers, and the share where the last call computes the answer.
- **Cost:** reading 200,000 stories in 15 to 20 minutes with 16 reader processes; `small` trains on them in under
  an hour; `base` on all 2.7 million stories in about a day.

## 7. Next

| # | Run | Why |
| --- | --- | --- |
| 1 | A realiser that points to the circuit's words, starting from the wire order | measured here: writing words, a small model does worse than the wire order |
| 2 | `spark/run.sh` with `small`, then `base` | the first measured numbers of section 6 |
| 3 | Realise what `document` and `explain` write, read it again with soplang-nlu, compare | the check of every sentence written |
| 4 | One position per input wire, its VSA vector (from `wirevm/model.py`), against about nine tokens per wire | shorter sequences; the link to DS31/DS32 |
| 5 | A copy pointer to the input's words in every task | names and numbers never seen |
| 6 | `explain` calls in the machine's form, run inside the VM, the text written from their results | text and tools in one run, as the machine works |

## 8. The goal: a small assistant, general talk from the model, the domain from tools

The owner's aim (2026-12-14): a small assistant for a web page or a game. Limited, but far above a classic chatbot:
it talks simply and sensibly from a general model, and does the work of its domain with tools. The plan:

| Phase | Data | Licence | What it gives |
| --- | --- | --- | --- |
| Base | SODA: 1.2 million everyday conversations, each grounded in a common-sense fact | CC-BY-4.0 | talk about everyday situations, feelings, reasons |
| Base | smol-smoltalk: 460,000 chats made for models under a billion numbers | Apache-2.0 | answering a user as an assistant |
| Base | TinyStories, later an encyclopedia in simple English | CDLA-Sharing-1.0; to be checked | fluent simple sentences |
| Domain | conversations of the domain with its tool calls: generated from templates (DS29) and from worked examples (`explain`) | own | the domain's work, done by tools; the domain's facts stay in the KB |

`python3 -m wirevm.textdata build --dialogues` reads conversations; `python3 -m wirevm.wirelm train --init` starts
the domain model from the base model (its vocabulary kept and extended). `spark/run.sh` runs the phases.

**How much data, against GPT-2 and GPT-3.** GPT-2 small (124 million numbers) was reproduced on 10 billion tokens
of web text, and a better recipe reached the same quality on about 1 billion; the GPT-3 models were trained on
300 billion tokens and the largest has 175 billion numbers. The estimates:

| Target | Model | Text | On the DGX Spark, as wires today | Verdict |
| --- | --- | --- | --- | --- |
| Simple, fluent talk on everyday topics (TinyStories, SODA level) | 25 to 125 million numbers | 0.3 to 1 billion words | hours to 2 days | reachable |
| GPT-2 small in general text | 124 million | 1 to 10 billion words | 2 to 17 days (5 times more tokens as wires) | reachable with one position per wire |
| GPT-2 large (1.5 billion numbers) | 1.5 billion | 10 to 30 billion words | months | not on one Spark |
| GPT-3 | 175 billion | 300 billion tokens | — | no |

The middle ground asked for is the class of the small chat models that already run in a browser (135 to 360
million numbers). They owe their quality to a great deal of carefully chosen data; ours will have less, and will
lean on tools and the KB for what it must get right.

**Size, and the browser.** A model of 25 to 135 million numbers is 25 to 135 MB with one byte per number, half
that with four bits. Small chat models of this size already run in the browser with WebGPU or WebAssembly
(Transformers.js, ONNX Runtime Web). What must also run there:

| Part | Today | In the browser |
| --- | --- | --- |
| the model that writes wires | PyTorch | exported to ONNX (to do) |
| the realiser | PyTorch | the same, or the same model with one more task |
| the reader | soplang-nlu's spacy-direct: Node and Python spaCy | not in a browser as it is. Two ways: a reader of soplang-nlu that runs in JavaScript, or the reader learned by the same kind of model (text -> wires: every reading is a free example), checked against soplang-nlu on a test set |
| the machine and its tools | Python | a JavaScript port of the core (the VM, the registry, the loop), or Python in the browser (Pyodide) |
| the KB of the domain | MemoryKB, SqliteKB | in memory, or SQLite in WebAssembly |

Speed: a sentence is about five times more tokens as wires than as text, so one position per wire matters for
the time to answer as much as for the cost of training.

## 9. Language first, then tools; the three strategies compared (2026-12-14)

The owner's revision: first a language model that holds a conversation, then tool calls on the same model, since
here tool calls are wires like any other. A model of about 25 million numbers, to run in a browser.

**What was off in section 8.** Its estimates were for the model built in `wirevm/wirelm.py`, which cuts every wire
into word tokens (5.41 tokens per word) and learns a table of word vectors, as a text model does. That is not
one of the three strategies of DS32. In those, a wire is one VSA vector: the words are atoms whose vectors come
from a seed, so the model stores no table of words and spends none of its numbers on one, and a position is a
wire, not a token. Section 8's "days" were also for a GPT-2-sized model (124 million numbers) on billions of
words; for 25 million numbers every strategy trains in hours.

*Measured* on the 60,021 GSM8K sentences of `text-v1`: 15.6 words per sentence, 0.59 wires per word, 2.64 slots
per wire. *Measured* here: spaCy's small English model, which soplang-nlu's spacy-direct reader uses for its one
parse (the rest of that reader is JavaScript rules), takes 15 MB.

**Per strategy**, for a model of 25 million numbers on 0.5 billion words of conversation and simple text (about
32 million sentences). Estimates; the assumptions are in the last column.

| | Search | Step | Plan | Tokens (`wirelm.py`, built) | Assumption |
| --- | --- | --- | --- | --- | --- |
| What it predicts | the next wire, with variants checked and voted | the next wire | the whole next sentence's circuit at once | the next word token | |
| Positions per word | 0.59 | 0.59 | 0.064 (one per sentence) | 5.41 | measured ratios |
| Training | the Step model; nothing more | about 2 hours | about 2 hours | about 7 hours | 6 x numbers x positions, plus choosing each slot's word among 30,000 by its vector; 25 TFLOPS |
| Numbers spent on a word table | 0 | 0 | 0 | about 12 of the 25 million (30,000 words x 384) | |
| Steps to write a 20-word reply | 12, times the variants | 12 | 1 or 2 | 108 | |
| Main risk | needs a check to gain anything (E8: none without one) | writing a wire's type and slots right at once; pointing to the right earlier wire | one vector must hold about 24 slot bindings: near the limit at 1,024 components; E8: Plan fails new combinations, and language is new combinations | the word table eats the model | |

Reading the corpus with soplang-nlu takes about 3 hours with 16 reader processes for all strategies alike: the
data are built once and reused by all three (the discipline of DS32).

**The order proposed.**

1. **Step first**: a transformer whose positions are the wires' VSA vectors, which predicts the next wire's vector
   and reads its type and slots back by comparing with the atoms; a reference is chosen by pointing at an earlier
   position. Trained as a language model on conversations, then fine-tuned on tool calls.
2. **Plan second**, on the same data: cheap to train; it shows whether a sentence can be decided at once.
3. **Search third**: no new training, only variants of the Step model judged by checks that need no hand rule:
   the wires are valid by the schema, the realised sentence reads back to the same circuit, the tools' results
   agree.

**Three small models, not one large.** The reader (text -> wires): small, since spacy-direct itself is a 15 MB
parse plus rules, and the schema closes the types and keys it may write; either a parser of that size with
soplang-nlu's JavaScript rules, or a model trained on readings, checked against soplang-nlu. The thinker (wires
-> wires and tool calls): the 25 million numbers. The realiser (wires -> text): small, since it points to the
circuit's words and only learns their order and punctuation.

**Can a small model on wires beat a small model on text?** Not shown; reasons both ways:

| For | Against |
| --- | --- |
| no word table: all 25 million numbers go to the layers, where a text model of that size spends about half on its table | a word's random vector says nothing of what it means (cat is no nearer to dog than to tax); the model must learn that in its layers, or the atoms must carry knowledge from the KB (a word bound to its kinds) |
| about 9 times fewer positions than tokens: a longer conversation fits in the same work | the reader's mistakes are learned too |
| grammar is the reader's and the realiser's work, not the model's | writing a wire with its slots at once is harder than writing one token |
| tool calls and checks are wires already | nobody has trained a language model this way: unproven |

The test that settles it: the same data, the same 25 million numbers, the same compute, a text model against the
Step model, both scored by how often they prefer the true next turn of a SODA conversation among four candidates
(a likelihood both can give), and a small set of replies judged side by side.

## 10. Where the meaning of a word lives; keeping fluency through fine-tuning (2026-12-14)

**Is the random vector of a word a real problem?** Partly, and less than section 9 says. A text model learns a
vector for every word from how the word is used: that is its word table. In the VSA models a word's vector is
fixed by a seed, so it is not learned from use. The layers above it still learn from use: they can learn that
"cat" and "dog" are followed by the same things. But then the knowledge of words sits in the layers and takes
their room: the saving of section 9 (no word table) is real only for the part of a word's meaning that comes
from somewhere else. A linear first layer cannot do it alone: 30,000 fixed vectors of 1,024 components leave
it 1,024 free directions for 30,000 words.

Three ways to give words their meaning without spending the model's numbers on it, to be measured against the
plain random vectors in the Step experiment:

| Way | How | Cost |
| --- | --- | --- |
| from use, without training (random indexing, the classic VSA way) | one pass over the corpus: a word's vector is the sum of the random vectors of the words around it, so words used alike get alike vectors | one pass; kept as one bit per component: about 4 MB for 30,000 words at 1,024 |
| from the KB | a word's vector bound with the vectors of its kinds from the knowledge worlds (cat: animal, pet) | nothing to train; only for words the KB knows |
| a small learned part | each word also gets a short learned code (for example 32 numbers), added to its fixed vector | about 1 million numbers for 30,000 words, against about 12 million for a full table |

**Does fine-tuning on tools make it lose its fluency?** It can: a model trained further only on new data forgets
the old. Measured here when teaching a TWire (DS29): the old families stayed at 99.5% with replay of old
examples, and fell to 88.8% without. What is done about it:

| Measure | Where |
| --- | --- |
| Replay: half of what the domain model trains on is the base conversations | `wirelm train --replay ... --replay-share 0.5`; used in `spark/run.sh domain` |
| The tool data are conversations too: the user asks, the assistant calls a tool, then answers in words | the domain's data, built as `explain` rows and as dialogues with calls |
| Measure what it kept: the domain model is scored on the conversation tests as well, against the base model | `spark/run.sh eval` |
| A gate, as in teaching a TWire: refuse a domain model that loses more than a set amount on the conversation tests | to add once the first numbers fix the amount |
| If replay is not enough: train only a small added part (an adapter) and keep the base unchanged; in a browser one base can carry several domains | to do |

