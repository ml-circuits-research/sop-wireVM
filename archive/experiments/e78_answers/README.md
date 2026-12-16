# E78 · What survives a clarification?

We replayed the bot's own questions and changed the preceding user message while holding the short reply constant.<br>
All 22 question and reply combinations gave a single output each across contexts. After “Really?” and “Yes.” all 276 replies were “That's a relief.”<br>
Keep the original user's proposition available for interpreting the answer. Separate the corpus-provided question from the bot's own question in training and reporting.

## Where the information is lost

[The E73 parent](../e73_grounding/README.md) stores both sides in dialogue history. The common social [features](../../wirevm/tools/routing.py) include the current user utterance and words of the latest **assistant** turn. They have no general input for the preceding user's proposition. Separate memory, rule, session instruction and recency mechanisms can consult context. The result here does not mean all history is empty.

The [protocol](protocol.md) was saved at the start of the audit, after inspecting action counts and individual examples. The eleven probes had already been tried on a few messages. They are diagnostic inputs, not a fresh holdout. No model was fitted. We changed no published behavior.

## Replays

The [archived E75 sample](../e75_persona/sample.json) contains 5,000 individual messages from separate synthetic SODA conversations. Each starts with an empty bot session. The parent chose 42 distinct output texts. The most common reply “That makes sense.” occurred 2,069 times (41.38%). Starting from an empty session favors the first wording in a family. The percentage is not a repeat rate within a long conversation.

Of 652 answers containing a question, 276 were “Really?” and 231 were “What do you mean?”. Every one of the 507 first replies was reproduced. For each one we submitted each of 11 fixed user continuations separately through the public Python session interface. These are controlled counterfactuals. Some constant replies would be appropriate. There was no variation within a single question and probe, including when excluding the nine unread original messages. Across [5,577 second replies](probes.json) none was empty and none cited the initial turn in the returned source evidence.

| User continuation | After “Really?” | After “What do you mean?” |
|---|---|---|
| Yes. | That's a relief. | That's cool. |
| No, I changed my mind. | That makes sense. | That makes sense. |
| Actually, I was wrong. | That sounds really tough. | That sounds really tough. |
| What did you just ask? | I'm not sure. | I'm not sure. |

[All 22 groups](probes.csv) · [Coverage](coverage.json) · [Published ledgers](https://github.com/ml-circuits-research/sop-llm-dataset/blob/b80ca3408b892da92bcd1038713174e9aabec4dd/dataset/toolVSS/ANSWERS.md)

## Which continuations are grounded in an actual transcript?

For 503 of the 652 questions there was another speaker's turn and a subsequent answer by the original speaker. In 12 the bot's question matched the other speaker's entire turn after normalizing case and whitespace. Three additional matches concerned its last sentence alone. These counts measure alignment, not adequacy. A different question can be equally good. We replayed [all twelve complete matches](aligned.csv) and show the actual bot reply beside the source continuation where present. For example after “I want you to run away with me.” the bot replied “That makes sense.” The sample size does not justify a quality estimate.

## Data available for training

Search the existing SODA modules for four consecutive alternating turns, with a certified question as the last sentence of turn two. Keep the full turns, question family and source coordinates. Overlapping windows are possible. Split by original modules. The questions in [these tables](tables.json) were asked by a source character, without running the policy. They cannot be reported as successful tool executions.

| Modules | Sequences | Conversations | Standalone inventory question |
|---|---:|---:|---:|
| 0–99 | 38,374 | 37,368 | 21,973 |
| 100–119 | 8,002 | 7,780 | 4,758 |
| 120–144 | 9,390 | 9,122 | 5,430 |

A broad claim about social coherence would require improvement when the bot picks its own questions. The aligned examples alone cannot establish this. The archived modules have been used in other studies. No external pretrained language model was used.

## Reproduction

Run `bash experiments/e78_answers/replay.sh` from the project root with the pinned sibling datasets and the E73 Python environment. Use `--collect` to regenerate the four-turn windows and coverage table first. The scripts verify cohort IDs, read the pinned rVSS inputs and check the exact question before using a recorded continuation. [SODA source and CC BY 4.0 attribution](https://github.com/ml-circuits-research/sop-llm-dataset/blob/b80ca3408b892da92bcd1038713174e9aabec4dd/README.md#attribution).
