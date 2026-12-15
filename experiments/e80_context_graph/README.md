# Dialogue history and evidence · partial results, stopped

We tested whether a small model uses earlier questions to find evidence in a supplied text.<br>
Single-reference F1 averaged within conversations was 34.99 without earlier questions and 38.34 with them.<br>
Stop here. This task does not test whether a new sequence of actions can be discovered.

[Original protocol](protocol.md) · [Schedule](schedule.md) · [Two fitted networks and a diagnostic](partial.json) · [Order intervention](intervention.json)

On 500 public validation conversations from [CoQA](https://stanfordnlp.github.io/coqa/), the paired change was +3.35 F1 points [2.58, 4.12]. Removing temporal links from the trained history network lowered later-turn F1 by 3.88 points [3.15, 4.60]. Replacing history with equally many questions from another document in the same domain reduced the score by 2.80 points. Reversing earlier questions cost 2.14 points. These latter interventions were added after scoring the two fits. The network received no previous reference answers. This single-reference local test differs from the official benchmark.

The [reader-structure comparison](measurement.md), transfer and delivery tests were cancelled before scoring. Existing rVSS readings are cached externally. There is no measured syntax gain or end-to-end chat result from this experiment. The reproduction script describes the original full schedule. The partial report records the output of `python experiments/e80_context_graph/evaluate_map.py score current history no_history` and `python experiments/e80_context_graph/intervention.py` after fitting the two arms.
