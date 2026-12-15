# Semantic-points, small check

Run on 2026-12-15 outside the working session, on two CPU cores, at the owner's request. It asks one question before
any GPU time is spent:

> If each turn of a conversation is turned into one point computed only from its syntax wires, can a small model
> predict the point of the next turn well enough to pick the real reply among other replies?

Short answer: yes when the model is trained to rank the real reply above others, no when it is trained to get close
to the real point. Most of the gain comes from the training objective. The roles help where the candidates share a
topic. A learned projection of the points onto 16 to 64 dimensions keeps or improves the result.

Nothing here is wired into `wirevm/`. No pretrained language model is used. Syntax comes only from the circuits that
soplang-nlu already wrote into `sop-llm-dataset`.

## Data

| | Modules of `sop-llm-dataset/dataset` | Conversations | Turns | Examples |
| --- | --- | ---: | ---: | ---: |
| Training | `scale-soda-0000`, `-0001`, `-0002`, rows with `split=train` | 22,024 | 162,116 | 140,092 |
| Test | `scale-soda-0120` | 8,074 | 59,695 | 5,000 drawn with a fixed seed |

That is about 2% of the 145 modules. An example is: up to four previous turns, and the turn that follows.

## What a semantic-point is

`frames.py` turns the wires of a sentence into terms `(weight, role, filler)`; `points.py` binds role and filler and
sums them into one unit vector of 1,024 components per turn.

* Roles: predicate (or negated predicate), subject, complement, argument of a be-clause, adjective, modifier of a
  clause, modifier of a noun, possessor, discourse marker, auxiliary, form of the clause, fragment.
* No positions and no syntactic keys.
* Participants are written as *self* and *other* as seen by whoever speaks next, so every turn has two points.
* The vector of a word is one of: a fixed random code (`id`); or a fixed code plus its first WordNet sense with three
  levels of hypernyms plus a co-occurrence vector counted on the training sentences (`wnco`).
* Control without roles (`bag-`): the same words, summed with no role.

Six of 162,116 training turns and none of the test turns give an empty point.

## Model and objective

Four positions (one per previous turn, with a mark for who spoke), two Transformer layers of width 384, one output
point; 3.2 million parameters; five passes; batch 512.

* `rank`: the real reply must score above the other 511 replies of the batch.
* `regress`: the output must be as close as possible (cosine) to the point of the real reply.
* `--code K`: a linear projection of every point onto K dimensions is learned together with the predictor, and the
  ranking happens in those K dimensions.

## Tests

* **Easy**: the real reply among 99 turns drawn from other test conversations. Chance 1%.
* **Same conversation**: the real reply among all other turns of its own conversation, the four shown turns included.
  Chance 13.2%.
* **Same conversation, shown turns left out**: as above, but the turns the model was shown are not candidates.
  4,895 of the 5,000 examples have at least one candidate left. Chance 23.5%.

The control `tfidf_control.py` uses no syntax and no learning: TF-IDF of the plain text.

## Results

Real reply ranked first, %.

| Variant | Easy | Same conversation | Shown turns left out |
| --- | ---: | ---: | ---: |
| Chance | 1.0 | 13.2 | 23.5 |
| TF-IDF, last turn | 15.6 | 0.0 | 25.7 |
| TF-IDF, whole context | 25.1 | 0.1 | 29.6 |
| Nearest point to the last turn, no learning | 5.6 | 1.4 | |
| Roles, `wnco`, rank | 40.5 | 34.9 | |
| Same, second seed | 40.7 | 35.4 | 69.0 |
| Roles, `id`, rank | 38.0 | 36.2 | |
| Same, second seed | 37.9 | 35.4 | 68.5 |
| No roles, `bag-wnco`, rank | 39.2 | 26.8 | 63.0 |
| Roles, `wnco`, regress | 7.6 | 27.0 | 43.9 |
| Learned code, 64 dimensions | 43.7 | 34.0 | 69.5 |
| Learned code, 16 dimensions | 33.2 | 37.6 | 66.3 |
| Learned code, 8 dimensions | 23.1 | 38.6 | 62.4 |

The last column was added afterwards by re-scoring the saved models; the model of the first `wnco` and `id` runs was
not saved. Paired differences on the easy test, with 95% intervals over the 5,000 examples:

| Difference | Points |
| --- | --- |
| rank − regress | +32.9 (+31.5 to +34.3) |
| `wnco` − `id` | +2.5 (+1.3 to +3.7); second seed +2.8 (+1.7 to +4.0) |
| roles − no roles | +1.3 (−0.1 to +2.7) |
| 64-dimension code − fixed 1,024 | +3.1 (+1.9 to +4.4) |
| 16-dimension code − fixed 1,024 | −7.3 (−8.7 to −5.9) |
| second seed − first seed, `wnco` | −0.2 (−1.1 to +0.8) |

Unpaired, the roles add about 8 points on the same-conversation test and about 6 with shown turns left out
(each ±2).

## Reading

1. **The objective decides.** Trained for closeness, the output is more similar to the real point (cosine 0.56
   against 0.16) and almost useless for telling replies apart: 7.6% on the easy test, below plain TF-IDF. Many
   replies fit one context, and the closest point to all of them resembles none in particular.
2. **Plain word overlap is a strong control.** TF-IDF of the whole context reaches 25% on the easy test. The raw
   points are a much worse matcher than TF-IDF (5.6%); the value is in the learned predictor, which is 15 points above
   TF-IDF there and 39 points above it when the candidates are the remaining turns of the same conversation.
3. **Roles matter when the topic is shared.** They add little against replies of other conversations and 6 to 8 points
   inside one conversation.
4. **Synonym information adds little**: +2.5 on the easy test, nothing inside a conversation.
5. **The model repeats what was just said.** With the shown turns among the candidates it falls from 69% to 35%. It
   was never trained against them: the negatives are other replies of the batch. The full experiment should add the
   shown turns as negatives.
6. **A small learned code is enough for the order of a conversation.** Sixteen learned dimensions keep 66% against
   69% inside a conversation and lose 7 points against other conversations. Sixty-four dimensions are better than
   the fixed 1,024 on the easy test.

## What the 16 learned dimensions look like

`results/legend-wnco-code16.json` lists, for each axis (ordered by spread over 90,223 distinct real replies of at most 90 characters), the real replies
at both ends and how well the axis is predicted (correlation between predicted and real value on the test).

| Axis | Predicted | One end | Other end |
| ---: | ---: | --- | --- |
| 1 | 0.69 | "It sounds like you had a long day." | "I don't know. I just don't feel well." |
| 2 | 0.68 | "Maybe you should try to calm down. …" | "Hey there! I'm so glad we were able to meet up." |
| 3 | 0.65 | "Yeah, that makes sense. I'll definitely look into that opt…" | "Hey, I wanted to talk to you about what happened." |
| 4 | 0.60 | "Thanks, Teddy. That means a lot." | "Just some basics like eggs, milk, bread, and fruit." |
| 5 | 0.54 | "It feels great! I've been wanting to do this for a while…" | "Alright, bye Roxy." |
| 7 | 0.54 | "You're welcome. It was my pleasure." | "Not really. What's up?" |
| 13 | 0.37 | "Yes, you did." | "So, what do you want to talk about, Mom?" |
| 16 | 0.32 | "What is it, Gloria?" | "That's all we can ask for, son." |

They read as kinds of reply: about the other or about oneself, greeting, agreeing, thanking, closing, asking back,
opening a topic. They do not hold what the conversation is about. The axes are an ordering by spread of a space the
training fixes only up to rotation, so the names are given by a reader, not by the model.

## What it would say

`results/examples-*.json` and the `examples` of `results/legend-*.json` hold, for the first 12 test contexts, the three
nearest real replies from the training turns. Two of them, from the full `wnco` model:

* "Wow, I can't believe I made it to the top!" / "Good job, Denisse! You've been working really hard in training and
  it's paid off." → "Thank you, coach. I couldn't have done it without your support."
* "I came to see you. I missed you." / "I'm sorry, Disha, but I've moved on. …" → "Oh, come on. What happened?"

## Limits

* It chooses among real replies. It does not compose a reply, and the predicted point is too far from the real one to
  be decoded into wires.
* Chosen replies carry names and details of other conversations ("Take care of yourself, Jaivon."), and the bank
  holds whatever SODA holds.
* 2% of the data, one small model, two seeds for two variants and one for the rest.
* `frames.py` is a simplification written for this check; it is not DS28.
* Ranking tests are not a test of conversation. No blind reading by the owner was done.
* The co-occurrence table is rebuilt in every process and its floats differ slightly: re-scoring a saved model gives
  the same figure within 0.2 points.

## Close earlier work in this repository

The first circuitVSS pilot (DS34, section B) also chose a whole training circuit and was trained by contrast; it used
one point per sentence built from types, keys and offsets, and scored below TF-IDF in its four-way test (512 against
802 of 1,576). E19 predicted one point per reply, trained by closeness, and decoded it. The tests differ from the ones
here, so the figures cannot be put side by side.

## Reproduce

```sh
pip install numpy torch scikit-learn nltk simplemma      # WordNet: nltk corpus "wordnet"
SP_DATASET=/path/to/sop-llm-dataset/dataset SP_OUT=out SP_NLTK=/path/to/nltk_data SP_THREADS=2 bash run_all.sh
python3 -I run.py wnco --load out/model-wnco-seed2.pt --tag eval-wnco-seed2   # re-score a saved model
```

Each training run takes about ten minutes on two cores and under 7 GB of memory.

## Proposed full experiment: "semantic-points, predicting the reply on SODA" (semanticVSS)

1. Write the protocol before training: data, tests, measures, variants.
2. Repeat this small check with the session's own code. If the figures clearly differ from the table above, find the
   difference before using the GPU.
3. Train on modules 0–119 and test on 120–144, two seeds, with results also recorded at 3, 12, 40 and 120 modules.
   Add the shown turns as negatives. Variants: no roles; fixed word codes; co-occurrence without WordNet; closeness;
   learned code of 16 and of 64 dimensions. Controls: TF-IDF of the whole context on every test.
4. Replies on the 1,992-reply SODA panel used so far: how many distinct texts (50 to 66 today), how many replies carry
   a name or content word with no support in the conversation, and 20 blind pairs for the owner against the current
   candidate.
5. Only then wire it into toolVSS, as a tool that proposes candidates which the existing checks accept or refuse.

Stop conditions:

* Step 3: the main variant is not above TF-IDF on the two same-conversation tests (the interval of the difference
  includes zero). Closed.
* Step 3: no clear growth from 3 to 120 modules. The representation is the limit, not the data; report it and add no
  data.
* Step 3: roles or WordNet bring no clear difference. Continue with the simpler variant.
* Step 4: 15 or more of 20 is clearly better and step 5 follows; 11 to 14 is inconclusive and nothing is wired; 10 or
  fewer does not help.
