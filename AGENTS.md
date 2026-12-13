# Notes for coding agents

- **Teaching the machine a new TWire** (a new tool call, with its training data, fine-tuning, evaluation and
  benchmark examples): follow `.claude/skills/teach-twire/SKILL.md`. Your work is the TWire plugin and a small
  teaching spec; the rest is `python3 -m wirevm.teach ...` commands with data-quality gates. Background:
  `docs/specs/DS/DS29-teaching-a-twire.md`.
- Tests: `python3 -m unittest discover -s tests -p 'test_*.py'`. They must pass before and after a change.
- The design and what was measured: `docs/specs/README.md`. Report only measured numbers, with the command
  and result file that produced them.
- Generated bulk data and models go under `runs/` (ignored by git), not into the repository.
