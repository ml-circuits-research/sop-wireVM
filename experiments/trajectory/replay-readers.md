# Reproducing the reader comparisons

Use the [trajectory preparation and original rVSS fit](method.md) first. The English spaCy worker uses spaCy 3.8.16 and en_core_web_lg 3.8.0. Set SOP_NLU_SYNTAX_PYTHON to its Python. The first run used soplang-nlu commit 162d1cf. The full archive timing uses 16 CPU workers, chunks of 4,000 and an empty dedicated cache. If the cache was previously prepared, the replay checks its digest and keeps the original timing.

```bash
source experiments/trajectory/readers.sh
WIREVM_CACHE="$BASE/direct-cache" python "$J/direct_cache.py"
FIT_PYTHON="$HOME/semsim-venv/bin/python" bash "$J/reader-fit.sh"
python "$J/reader_score.py" --publish
python "$J/reader_score.py" --verify
```

In the smaller test all four readers process the same shuffled unique texts on 16 workers. Time starts after loading the archive and initializing the empty cache. It includes parser startup and output persistence and excludes toolVSS inference. Some training and audit jobs ran concurrently. Batch throughput on this computer cannot be converted directly to browser latency. Pick a fresh directory for timing. Only the sample reader cache uses the override below.

```bash
source experiments/trajectory/readers.sh
WIREVM_CACHE="$(mktemp -d "$BASE/sample/readings.XXXXXX")" python "$J/sample.py"
python "$J/reader_score.py" --sample --publish
python "$J/reader_score.py" --sample --verify
python "$J/complement.py"
```

The verifier uses the committed ledgers without the original predictions. To recompute the last overlap check, first reproduce the sample proposals. No additional reader or scoring model is trained by that check. It asks how much a perfect choice between two already proposed calls could have gained. Such a perfect chooser is unavailable at inference.

The sample used the installed rVSS release vsa2k2hmm-d22seg-e1 and brainVSS v24-ka-c24-slim. The combVSS strategy prefers a local ensemble-specific brainVSS model. This machine selected v20-ka-c23-slim for that component. To reproduce that row set SOP_NLU_COMBVSS_MODEL to that directory and check [the three hashes](comb-model.sha256). The rVSS and spaCy training comparison is independent of that local directory.

To export and compare the first spaCy-trained fit under rVSS, run `python "$J/online.py" --transfer`. This compares streamed proposals against the already frozen crossover, with the same supplied calendar year. The distribution contains the two scorers and dictionary. It does not include the English spaCy parser.
