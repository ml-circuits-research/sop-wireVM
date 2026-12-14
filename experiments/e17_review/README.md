# E17 · Matched comparisons and blind review

We checked SODA regeneration, compressed reads and the training inputs of the BPE and wireVSS controls.<br>
All 126 rebuilt CSV parts were byte-identical. The BPE control has 12,900,480 parameters and wireVSS has 12,900,672.<br>
Keep the final test panel sealed during development and score the three conversation systems on the same turns.

[Download the 30-response offline questionnaire](review-30.html) and open the file in a browser.
Only the last response is rated. Save the CSV locally. Model identities and the random key are kept
separate. These are human test judgments. They are excluded from training.

The [frozen test](holdout.csv) contains 20 four-turn conversations. Check it with
`sha256sum -c holdout.sha256` from this directory before running the final comparison.
The 131 social turns in E13–E16 remain a separate development panel.
