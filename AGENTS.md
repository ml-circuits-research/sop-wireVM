# Notes for coding agents

- **Two rules bound the code** (`docs/specs/DS/DS30-core-and-tools.md`; `tests/test_architecture.py` enforces them).
  (1) The syntactic analysis comes from soplang-nlu: write text, never syntax wires; circuits come through
  `wirevm/reading.py`. (2) All processing goes in tools (`wirevm/tools/`: TWires, loaders, checks). The core
  (`vm.py`, `twires.py`, `think.py`, `search.py`, `policy.py`) manages the machine, searches over variants and
  queries the model; put no logic for solving a kind of request there.

- **Teaching the machine a new TWire** (a new tool call, with its training data, fine-tuning, evaluation and
  benchmark examples): follow `.claude/skills/teach-twire/SKILL.md`. Your work is the TWire tool module and a small
  teaching spec; the rest is `python3 -m wirevm.teach ...` commands with data-quality gates. Background:
  `docs/specs/DS/DS29-teaching-a-twire.md`.
- Tests: `python3 -m unittest discover -s tests -p 'test_*.py'`. They must pass before and after a change. They
  run on readings kept in `readings/`; if a change makes them read new texts, run `python3 -m wirevm.reading`
  with `SOPLANG_NLU_ROOT` set, and commit the file it writes.
- The design and what was measured: `docs/specs/README.md`. Report only measured numbers, with the command
  and result file that produced them.
- Generated bulk data and models go under `runs/` (ignored by git), not into the repository.
