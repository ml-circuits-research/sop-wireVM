We held the request fixed and varied the information available to toolVSS.<br>
The isolated model chose the right action, source and reply in 100/100 triples.<br>
Test the same decisions inside the common dialogue strategy before drawing conclusions.

## E41 · Does a tool result change the next call?

The [source](../e37_planning/README.md#external-dialogue-source-audit) provides
recorded restaurant data. We construct three controlled scenarios per selected
record. The same user request asks for the city or street address. A forced
inspection returns either a single visible field or two possible records.
Every state offers exactly the same three next actions. A failed call ends
the run. No retry is allowed. The evaluation requires the selected operation,
source record, requested field and realized answer, or the clarification
from SODA when there are two records.

| Visible information | Required behavior | Correct / 100 |
|---|---|---:|
| Requested field already present | Reuse the field | 100 |
| Only the other field present | Look up the requested field in the local snapshot | 100 |
| Two restaurants | Ask which one | 100 |

[Preparation](prepare.py) uses a pinned revision of the SGD training data.
468/500 records passed exact rVSS, decodeNL and rereading checks for both fields.
The simulator holds out 100 record IDs as primary targets. Values such as
city names may repeat. Four request forms per field are shared across splits.
The exercise starts after a previous result has been attached. There is no
test of resolving an arbitrary restaurant mention here. It does not call
a live service or establish any general dialogue benchmark.

[Discovery](run.py) executes the three legal alternatives. It checks the
answer circuit and evidence and minimizes external reads when outcomes are
equivalent. Each of 368 training records produces three verified examples.
The [measured run](results.json) includes search, training and testing after
preparation. [Native validation](native.json) checked all 300 held-out runs.
The [joint toolVSS strategy](../e42_toolvss/README.md) uses a wider menu.

```sh
export PYTHONPATH=.:experiments/e37_planning:experiments/e38_dialogue
export SOPLANG_NLU_ROOT=../soplang-nlu WIREVM_CACHE=../external-data/wirevm/e38/cache
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
mkdir -p ../external-data/wirevm/e41
python experiments/e41_route/prepare.py
python experiments/e41_route/run.py
node experiments/e38_dialogue/verify.mjs <../external-data/wirevm/e41/runs.jsonl
```
