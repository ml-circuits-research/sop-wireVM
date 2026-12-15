We trained one toolVSS policy on 14,757 reasoning, dialogue, memory and catalog examples.<br>
It answered 455/912 controlled reasoning questions with the required evidence and followed the reference noun in 274/300 selected SODA cases.<br>
Use this local checkpoint for bounded dialogue. Keep the ambiguous cases and [transfer controls](../e49_controls/README.md) in view.

## E48 · Can toolVSS choose calls for a conversation with basic reasoning?

The [checkpoint](../../models/toolVSS-e48.zip) uses the existing VSA encoder
and learned scorer. It chooses the next legal call and reference after
each execution. Its inputs contain no task label, target or future calls.
The [contracts](../../schemas/tools/conversation.sop) and [tools](../../wirevm/tools/conversation.py)
determine what each operation does. Use the [E49 audit](../e49_controls/README.md)
to distinguish decisions learned by the model from deductions inside tools.

### Which parts are supplied?

* Offline preparation selects the tool family by module. It runs the first
  operation and enumerates its continuations, then matches the terminal
  value or family against the label and replays the selected trace with
  the reference hidden. The policy gets the joint menu at test time.
  The 1,000 E44 cases use their original contexts. The policy calls
  inference as a single operation. It does not learn the internal five-call
  E46 proof sequence.
* Inference projects simple positive assertions, supported denials and
  questions. It uses only user turns for premises. The SOP engine handles
  class inheritance, exclusion, universal rules and joining a relationship
  to an object's type. Answering, acknowledging and withholding compete.
  An unfounded answer is refused. A refusal may leave an empty response.
  Short yes/no and uncertainty realizations are data in verdict.csv.
* The tone operation exposes the sign, scope and owner of a lexical cue.
  All eleven reply families are still available. The policy learns the
  family, then a deterministic rotation selects one of the existing SODA
  formulations. A successful social trace certifies execution and group
  matching only. It cannot prove that a social reaction is appropriate.
* The topic operation proposes a referenced nominal and a frame. The
  policy chooses both. The three generic question forms are manually
  selected from E47 observations. Repeating a phrase requires a source
  article. No mechanism verifies that a follow-up is useful, that a noun
  is the person's intended focus or that a question about it is natural.
* Syntax comes from soplang-nlu. The runtime uses rVSS and the E29
  decodeNL. New realizations must pass decode and reread. The proof,
  observed words, clause and subject IDs, actual calls and top competing
  choices are visible through `--explain`. Scores describe policy choices,
  not calibrated factual confidence or a causal explanation of its weights.

### Training data

The [v2 manifest](../../dataset/toolVSS/v2/manifest.csv) pins the
[compressed data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/815f7908fd2e1a11ab4cf1e515bf15300f8f0da4/dataset/toolVSS).
All 10,048 new examples passed [fresh replay and schema validation](replay.json).
The [preparation report](prepared.json) includes failed attempts.

| Source | Examples | How labels were obtained |
|---|---:|---|
| E44 and controlled WordNet worlds | 2,983 | 1,472 supported, 132 refuted, 468 unknown, 96 conflicting and 815 statements |
| SODA | 6,170 | Final source sentence to first response question with a grounded nominal |
| SODA | 697 | Single-sentence reactions matched at group level |
| Controlled tone | 198 | First-person statements and scope contrasts |
| E38 | 3,605 | Memory and owner assignments |
| E41 | 1,104 | Catalog inspection and field selection |

SODA is synthetic. Its cached inputs use spaCy-direct. The harvest filters on
reply shape before replay, deduplicates input syntax and samples some social
groups. This is a biased collection of successful routes. It estimates
neither open dialogue coverage nor autonomous discovery across all tools.
First-sentence questions can be fragments of longer replies. The 778 catalog
fixture rows provide data to the tools. They add zero training turns.

[Training](training.json) used eight epochs with batch size 24. We added
1,996 presentations splitting facts across history with a fixed acknowledgment.
The controlled tone rows received weight eight and SODA social reactions
weight three. This gave 35,461 weighted decisions per epoch. The standalone
model ZIP is 3,900,445 bytes. It also requires the reader, 1.3 MB WordNet
companion and supporting rules. No browser deployment changed.

### Interpretable lexical evidence

The [GoEmotions source](https://github.com/google-research/google-research/tree/7951440944924ac61b6e2f9a2a3c715834005c40/goemotions)
provides labeled English comments and a polarity mapping. We counted
each word at most once per training comment, using all 43,410 comments.
The [table](../../worlds/dialogue/affect.csv) stores positive, negative
and other counts. A word needs at least 12 occurrences, at least 55%
in the dominant polarity and at least a threefold lead over the opposite.
The first 72% cutoff excluded many familiar negative words. We adjusted it
using training counts. The table has 254 entries, including some spurious
associations. It does not establish the speaker's emotional state.

[Single-clause detection](emotion-test.json) issued 27 signs for 5,427
test comments with 24 matches. After inspecting that result we applied the
same table [clause by clause](emotion-clauses.json), yielding 161 signs
and 139 matches. Mixed signs, reported clauses, non-speaker subjects,
questions and negations can suppress a sign. The test labels describe whole
comments, so comparison with an individual clause is approximate. The second
measurement is exploratory on the same split. Only 3% received a sign.

### Frozen evaluation and limitations

[Full results and failures](evaluation.json) give credit for the answer and
required tool evidence. Uncertainty requires a withholding action on unknown,
conflicting or multiple evidence. Every unsupported reading, false definite
claim and empty output remains in the denominator.

| Test | Outcome |
|---|---:|
| Factual or uncertainty response in one message | 455/912 |
| Multi-turn final response | 250/712 |
| Correct acknowledgment at every step and correct final response | 190/712 |
| Direct held tone prompts, normal / cues masked | 35/40 vs 0/40 |
| Scope contrasts, normal / cues masked | 42/48 vs 40/48 |
| Selected SODA noun follow-ups, same noun / exact text | 274/300 vs 223/300 |
| Selected SODA social responses, same group / exact text | 194/273 vs 86/273 |

The 40 tone examples are five phrasings of only eight adjectives held out
of the controlled tone templates. The same weights were used with and
without cue fields, so masking also introduces an unfamiliar state.
Four scope contrasts still triggered a positive or negative response.
The SODA test uses modules 120–144 with normalized input circuits from the
training module removed and a maximum of 300 examples per family.
Of 273 social prompts, 235 belong to thanks. The single-message evaluation
had 175 empty replies. Eight explicit denials disagreed with the intended
conflict label because the taxonomy missed the kitten-to-mammal relation.
The original scores include the prior turn-loss issue measured in E49.

### Reproduction

Run from the code repository root with its Python dependencies, Node and
sibling soplang-nlu, soplang-words-lib and sop-llm-dataset checkouts.
Training from the published inputs needs no original SODA or GoEmotions
download, local E41 working files or external reader process. It uses
the packaged v1 decoder. Running the following fit command writes the ZIP
and training report. In the same environment a second run with an empty
cache and no SOPLANG_NLU_ROOT produced a byte-identical ZIP.

```sh
export PYTHONPATH=.:experiments/e48_reasoning OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
export SOPWORLD_ROOT=../soplang-words-lib
python experiments/e48_reasoning/fit.py
export SOPLANG_NLU_ROOT=../soplang-nlu WIREVM_CACHE=../external-data/wirevm/e43/cache
python -m wirevm.converse --strategy toolVSS --models models/toolVSS-e48.zip --explain
```

To regenerate the rows and evaluate, follow E41 for its fixture snapshot
and E43 for the pinned WordNet source, then run

```sh
E=experiments/e48_reasoning
python "$E/emotions.py"
python "$E/measure.py"
python "$E/cases.py"
python "$E/harvest.py"
python "$E/prepare.py"
python "$E/check.py"
python "$E/archive.py"
python "$E/benchmark.py" --warm
python "$E/benchmark.py"
```
