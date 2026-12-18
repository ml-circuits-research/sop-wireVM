# Separate batches for reviewed simulations

This loader takes the exact stream and review report from [curate.py](../simulated_conversation/training.md).
It checks the selected turns, executes each recipe in the typed JS encoder and builds a small table of symbols independent of the original corpus.
It reuses the original ordered catalogue, role IDs and batch implementation. It creates no development or test examples.

## CPU verification

Start in the WireVM root. The original reference round must have a verified role table in `$R/bank` and a signed typed menu. The direct test also needs the separate human Terra and assistant Sol pilot. No provider credentials are required.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/references:experiments/compare:experiments/editor:$PYTHONPATH"
export R="$(realpath "$DR")/references-round"
CUDA_VISIBLE_DEVICES='' python -B experiments/augmentation/test_bank.py -v
```

The test uses temporary placeholder verdicts solely to exercise data loading. It checks all three encodings against the original catalogue prefix and runs untrained toolVSS and wireVSS on CPU to verify the pointer masks. Allocation is redirected from CUDA to CPU only in the test. There are no parameter updates. The test also rejects changed stream hashes and a missing role vocabulary.

For a reviewed selection, set `GROUPS_FILE` and `REPORT_FILE` to the JSONL stream and JSON report. The following command validates one encoding without launching training or opening the original training arrays. It reads the original menu and role codes from the verified metadata and reference edge table.

```bash
CUDA_VISIBLE_DEVICES='' python -B experiments/augmentation/bank.py \
  --groups "$GROUPS_FILE" --report "$REPORT_FILE" --variant linked
```

## In a pworker training job

```python
from bank import AugmentationBank

extra = AugmentationBank(base, groups_path, report_path)
indices = extra.train
batch = extra.batch(indices[:batch_size])
```

Here `base` is an already loaded `References(variant)` with `variant` set to `linked`, `twice` or `separate`. Use the same policy and loss for both banks. Call each bank's batch function separately. Row indices refer to that bank only. The loader supplies `train`, `lens`, `actions`, `roles`, `menu` and `metadata`. The parallel `examples` list maps every index to the source module, session and original zero-based turn. The training loop owns the schedule, control arm and optimizer.

The native encoder receives committed context turns and targets in session order. Context updates the world and contributes zero decisions. Counts of each target's calls and STOP must agree with the selection report. Each session's dynamic symbols and gold row indices are remapped into a common augmentation table. The padding symbol and immutable catalogue remain first. The original `references/recode.mjs` reconstructs local addresses and sparse edges in a temporary directory. The JS-provided bipolar atoms and normal BIND/BUNDLE implementation produce the vectors. Catalogue symbols must match the existing base tensors before the bank is used. The loader never invokes the original corpus loader and never attributes the new data to its digest.

The linked variants keep the full original role order even when only a few roles appear. A role absent from that table uses ID zero as in `references/propagation.mjs`. The report records its code and count in the unique symbol table. For example, the first three positions of `draw.layout.order` produce such codes in the human Terra pilot. Keep both unknown-role rows of the message embedding neutral at zero in both training arms. A nonzero learned default would influence every previously unseen relation. The separate variant has no message table.

## Incomplete requests

For a reviewed partial request, the JS encoder first verifies the complete replay,
including the originally issued STOP. The training loader selects the approved
decision rows by their actual positions before batching. It leaves the wires,
references, observations and effects available at their original times.
The causal graph only exposes each decision's past. Loss divides by the selected
decision count. An entire request can contribute just one useful call. See the
[annotation format](../simulated_conversation/training.md#supervision-inside-a-request).
