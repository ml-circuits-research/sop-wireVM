"""Manual memory management, off by default.

The first versions keep WMem append-only and let the run time promote wires into CTXT (vm.promote), so that
the model learns to reason before it learns to manage memory (docs/vision/01-machine.md). These two TWires are
for the later experiment in which WMem has a small capacity:

  @t1 tw.drop wire=$w4        take a wire out of WMem
  @t2 tw.save wire=$r1        copy a wire of WMem into CTXT
"""
from ..twires import register


def _drop(vm, call):
    ref = call.get('wire')
    del vm.wmem[ref]
    return []


def _save(vm, call):
    w = vm.wmem[call.get('wire')]
    vm.ctxt.setdefault(w.id, w)
    return []


register('tw.drop', [('wire', 'wire')], _drop, tier=3)
register('tw.save', [('wire', 'wire')], _save, tier=3)
