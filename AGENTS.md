# Notes for coding agents

- **Two rules bound the code** (`docs/specs/DS/DS30-core-and-tools.md`; `tests/test_architecture.py` enforces them).
  (1) The syntactic analysis comes from soplang-nlu: write text, never syntax wires; circuits come through
  `wirevm/reading.py`. (2) All processing goes in tools (`wirevm/tools/`: TWires, loaders, checks). The core
  (`vm.py`, `twires.py`, `think.py`, `search.py`, `model.py`) manages the machine, searches over variants and
  queries the model; put no logic for solving a kind of request there. The model names no key and no wire type,
  and no check is written by hand (`docs/specs/DS/DS32-three-architectures.md`). `experiments/baseline_m0/` is
  an archive of the first model, kept only to reproduce E1 to E7; do not import it from `wirevm/`.

- **Teaching a numeric TWire in the arithmetic benchmark** (a new tool call, with its training data, fine-tuning, evaluation and
  benchmark examples): follow `.claude/skills/teach-twire/SKILL.md`. Your work is the TWire tool module and a small
  teaching spec; the rest is `python3 -m wirevm.teach ...` commands with data-quality gates. Background:
  `docs/specs/DS/DS29-teaching-a-twire.md`.
- **Stateful dialogue and diagram tools** use the editor pipeline. Declare wire contracts under `schemas/tools`, implement operations in `wirevm/tools`, and use `experiments/editor` for real reader inputs, verified multi-turn execution, shared training data and comparisons. Test effects and role-swapped situations on each model’s own history. See `experiments/editor/varied/README.md`.
- Tests: `python3 -m unittest discover -s tests -p 'test_*.py'`. They must pass before and after a change. They
  run on readings kept in `readings/`; if a change makes them read new texts, run `python3 -m wirevm.reading`
  with `SOPLANG_NLU_ROOT` set, and commit the file it writes.
- Training and test data for comparing tool models: the shared dataset `datasets/mix-v1` (`wirevm/datasets.py`),
  built once, labels verified by replay, checked against its manifest when loaded. Add kinds there, not
  per experiment.
- Text in, text out (the model also writes syntax wires): `wirevm/wireseq.py`, `wirevm/textdata.py`,
  `wirevm/wirelm.py` (needs PyTorch); design: `docs/specs/DS/DS33-text-out.md`.
- **On the DGX Spark** (a machine with an NVIDIA GPU, where the large runs happen): start with `spark/README.md` and follow it in order.
- The design and what was measured: `docs/specs/README.md`. Report only measured numbers, with the command
  and result file that produced them.
- For chat use [DS34](archive/docs/specs/DS/DS34-chat.md). Keep raw data, reader caches and experimental
  checkpoints in `../external-data/wirevm`. Commit processed domain CSVs in `dataset/` with a manifest
  and up to 1,000 physical lines including the header. Keep compact distributions of milestone models.
