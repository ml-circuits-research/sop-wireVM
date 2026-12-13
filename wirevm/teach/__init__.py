"""Teaching the machine a new TWire from a small spec: generate problems, discover and verify their traces,
check the data, fine-tune the existing model, evaluate it, and keep verified examples in the benchmark.

The procedure a coding agent follows is .claude/skills/teach-twire/SKILL.md; the page for programmers is
docs/specs/DS/DS29-teaching-a-twire.md. Command line: python3 -m wirevm.teach --help.

  spec.py      the spec (SOP wires, types in schemas/teach/teach.sop) and the problems it generates
  formula.py   the answer formulas of a spec, evaluated without any TWire
  data.py      trace discovery and the data-quality gates
  train.py     the existing model, fine-tuning, closed-loop evaluation
  bench.py     the benchmark of verified examples (benchmarks/teach/)
  pipeline.py  the steps over a work directory, the learning curve, run()
"""
