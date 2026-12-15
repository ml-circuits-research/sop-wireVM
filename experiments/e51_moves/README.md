We tested prediction of a reply family from a user turn and the preceding response.<br>
At epoch 2 the classifier matched 6,088/9,024 SODA labels and 1,757/2,122 practice labels.<br>
Treat this as a diagnostic. Actual dialogue requires tools, executable routes and a separate test.

# E51 · Speech acts

The unit is the opening phrase of a SODA reply or a full response in a practice module. 237,545 training rows were selected. Supplementary memory, reasoning, social and catalog rows brought the classifier input to 249,213 rows. A training row does not establish that any tool answered correctly. Practice modules contain template repetition. Family labels were assigned to frequent forms by hand. The learned score is a small hashed feature classifier, separate from the E48 policy. No free text generation.

Run from the repository root with E38 frequency counts available and the v2 dataset mounted.

```bash
export PYTHONPATH=.:experiments/e51_moves:experiments/e48_reasoning
for phase in mine phrases select_data features learn; do python experiments/e51_moves/$phase.py; done
```

[Selection](selection.json) · [Phrase checks](phrase-validation.json) · [Training](training.json)
