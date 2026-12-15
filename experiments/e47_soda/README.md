We ran the E46 question filter over the original SODA training conversations.<br>
One sentence projected as the required question, and the full prior context failed verification.<br>
Use SODA for dialogue moves and a separate source for controlled proofs.

## E47 · How often does the E46 grammar apply?

[Scan](scan.py) verifies the compressed inputs through the corpus loader and
uses the train split of all 145 scale-soda modules. SODA contains synthetic
dialogues. Modules 0–119 are development sources. Modules 120–144 are held
out from selection of follow-up patterns. They have been used in earlier
diagnostics and are not a fresh independent corpus.

| [Population](population.json) | Development | Held |
|---|---:|---:|
| Context to reply transitions | 5,785,367 | 1,143,746 |
| Different speakers | 5,756,120 | 1,137,837 |
| Interrogative input sentences with a “who” nominal | 18,126 | 3,563 |
| Also contain a verb in the supported lexicon | 213 | 48 |
| Full question projected | 1 | 0 |
| Certified complete histories | 0 | 0 |
| One-sentence replies present in the E42 phrase bank | 19,560 | 3,955 |

The strict check applies the E46 three-wire shape to archived spaCy-direct
circuits and requires every earlier premise to project. Its zero coverage
does not establish absence of inference in SODA. No free choice of relevant
history, temporal reasoning or resolution of reported speech was available.
Phrase membership alone carries no evidence of a correct choice.

Separately, we scanned short first-sentence questions that share a literal
nominal head with the other turn's final sentence. The development counts
include 3,423 occurrences of “what kind of *” and 1,493 of “what *”.
The star can also be a pronoun. These frequencies inspired the three
single-slot frames in [E48](../e48_reasoning/README.md). E48 rechecks
speaker changes, syntax and realization before retaining supervision.

With the sibling dataset repository and E48 prerequisites, run

```sh
PYTHONPATH=. python experiments/e47_soda/scan.py
```
