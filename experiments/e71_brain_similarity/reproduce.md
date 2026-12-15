# E71 reproducibility

Use the sop-wireVM checkout with its sibling sop-llm-dataset and [soplang-nlu 162d1cf3](https://github.com/ml-circuits-research/soplang-nlu/tree/162d1cf3d21a15c12bc76e4c0b3a54442ff67ce3). Use the same Python environment as wireVM with NumPy and CPU PyTorch. CUDA is optional for large matrix products. The CLINC replay requires the [pinned E60 raw input](../e60_intents/read.py) in external storage. E54 needs the existing WordNet 3.1 data to rebuild its supported keys. The dataset repository supplies the archived syntax, SODA construction text and compressed CSVs. No E70 encoder files or inference runtime are needed.

Start in the root of sop-wireVM. Keep this experiment's reader cache separate from the application. Use a new E71 directory for a fresh run. Reusing a partially written directory is supported by bulk.py with the same pinned release. Its worker count only changes scheduling. The independent audit reads trace IDs and labels in their original order.

```bash
export D=experiments/e71_brain_similarity E71=../external-data/wirevm/e71
export SOPLANG_NLU_ROOT=../soplang-nlu E60_WORK=../external-data/wirevm/e60
export PYTHONPATH=".:$D:experiments/e70_semantics:experiments/e54_expect:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$E71"
python "$D/audit71.py"
python "$D/asset.py"
```

The audit rechecks component outcomes, source omissions, citations, world groups, top-five hits and 20,000-draw intervals. It uses the recorded candidate IDs without performing another search. asset.py restores the 128-coordinate float16 matrix and vocabulary from the published decimal CSVs, checks both hashes and builds a deterministic zip under E71. To reconstruct from all 120 SODA modules instead, run the two construction commands below in a clean work directory. The published table is the portable source of exact float16 values, since randomized SVD with a fixed seed can still vary by numerical backend.

```bash
python "$D/counts.py"
python "$D/asset.py" export
```

To replay, keep the same environment and released station and reader files. No tracing or data generation modifies a toolVSS policy. Only the first command of the construction step needs the complete archived SODA text. The protocol was committed before reading, calibration was fixed before any held-out scoring, and the long reader runs overlapped one another. The commands are shown sequentially for simplicity.

```bash
python "$D/inputs.py" train memory
python "$D/stars71.py" train memory
python "$D/calibrate.py"
python "$D/bulk.py" trap intent event
python "$D/stars71.py" trap intent
python "$D/stream.py"
python "$D/recall.py"
python "$D/diagnose.py"
python "$D/traps.py"
python "$D/actions.py"
python "$D/consequences.py" index
python "$D/consequences.py"
python "$D/audit71.py"
python "$D/differences.py"
python "$D/tables.py"
taskset -c 9 python "$D/latency.py"
python -m unittest discover -s tests -p 'test_*.py'
```

Use an available CPU instead of 9 on a smaller machine. The ranking scripts use float32 exhaustive search and retain the original order to break exact ties. Published compressed files are immutable. For a different numerical backend, use a scratch checkout of the dataset and a separate output version when investigating floating point drift. The frozen reports remain the reference for this run.

## Details of the adapter

The JS adapter calls the brainVSS reader with a single greedy reading. It uses normalForm then treeOf and stores the original reader inputs for recomputing E1 kinds. A null or invalid tree supplies no B, C or E point. D can still use the word cutter. In E60 the action policy can independently give an answer when no vector neighbor is available. Missing support is retained in the test denominator. No lower-ranked fallback reader is substituted.

stars71.py stores B, the kind tree, the bag and the distributional tree separately as float32 real and imaginary parts. rank.py recombines them into the two-channel points only on demand. E has fixed seeded projections and a 128-dimensional SODA lookup table. All caches and the zip are external. The repo distributes the compressed word data as CSV and an integrity manifest.
