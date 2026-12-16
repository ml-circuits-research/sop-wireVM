# E24 · Controlled exercise diagnostics

We tried six and twelve wireVSS layers on 100 scripted tasks with 64 training examples each.<br>
The two models matched 312 and 330 of 800 reformulated requests with spaCy inputs, despite matching 391 and 390 of 400 sampled training requests.<br>
Keep these as instruction diagnostics. Use [E25](../e25_point/README.md) for general conversation quality.

The original request for quality dimensions was misread as a request for a list of tasks.
The [catalogue](tasks.csv) tests ten families of exercises. Its aggregate exact-match score
is a poor proxy for conversational plausibility. Each module is independently available
from the [compressed dataset](../../dataset/README.md). The knowledge module reuses E23
facts already seen during training. Colors and other values can recur across splits.

We start with E23 Continue 8. The larger model adds a block with zero residual outputs
after every existing block. An assertion checks identical initial hidden states.
Both models see 16 passes in the same order with matching rehearsal batches.
A training-only choice of which shared literals are pointer targets applies to both models.
At inference the model receives ordinary SOP history only. The comparison uses 6,400
training examples (68,980 wires including 18,703 answer wires) and 400 calibration
examples. Each model sees 487,210 supervised wires including rehearsal over 4,000 updates.
The [results](results.json) count lowercase text matches ignoring punctuation.

| Reader | Layers | Training sample /400 | Calibration /400 | Reformulated /800 | Same literal multiset /800 |
|---|---:|---:|---:|---:|---:|
| spaCy | 6 | 391 | 386 | 312 | 313 |
| spaCy | 12 | 390 | 383 | 330 | 331 |
| rVSS | 6 | 386 | 379 | 299 | 300 |
| rVSS | 12 | 380 | 376 | 320 | 321 |

The larger run ends at training loss 0.072 and calibration loss 0.550, compared with
0.189 and 0.540 after one pass. The high training accuracy and large drop on changed
wording suggest a generalization problem. Single-seed results cannot establish a
capacity limit. The planned 8 and 32 example variations were dropped.

From the repository root, use the pinned modules and previously prepared E18 and E23 assets.
Only rebuilding source CSVs from scratch requires running make.py with --restore and then
without flags. The first invocation recovers the source patterns from the dataset.
The second reruns spaCy and requires the E23 source data.

```sh
T=experiments/e24_hundred
python "$T/suite.py"
python "$T/capacity.py" 6x64 12x64
python "$T/run.py" spacy initial 6x64-800 6x64-3200 12x64-3200
python "$T/run.py" rvss 6x64-3200 12x64-3200
python "$T/grade.py"
```
