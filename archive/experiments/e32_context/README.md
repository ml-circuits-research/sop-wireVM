# E32 · Longer sources and multipart requests

We prepared 192 English requests with 348 questions about 12 held-out articles.<br>
All 108 distinct texts passed rVSS reading, including the 36 source segments.<br>
Report request completion, source proximity and correctness separately for all six E29 arms.

[Questions](questions.csv) and [article digests](panel.json) define the panel.
The first three segments of each article form a short passage. The longer inputs
combine three or six article openings, with the relevant article placed first or
last. The same distractors move as a block. These are controlled mixed passages,
not entire continuous documents. The corpus was reserved from E29 adaptation.
General pretraining exposure is unknown.

The closed condition omits the passage. The single-question version adds it.
Paraphrases reword the questions. Two, three and reversed conditions ask for
multiple answers. Longer prompts keep the same three questions. A new session
starts for each request. All six arms get identical rVSS readings. The wire
models report whether the full evidence segment was in the 160-position window
at generation start. The circuit model bundles the whole turn into one point.

[score.py](score.py) counts answer clues, including alternative expressions.
A clue alone may be irrelevant or negated. [judge.py](judge.py) separately asks
the local blind reviewer for supported, wrong, missing and uncertain counts,
complete requests and additional unsupported assertions. A single reviewer
is fallible. Twelve articles give a diagnostic view of the requested behaviors.

Run prepare.py with rVSS, then score.py on CPU with the six E29 tags listed in
judge.py, then judge.py while the local review server is active.
