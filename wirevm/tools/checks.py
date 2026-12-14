"""What a wire in force demands of an answer.

A constraint said in the session and kept in force (vm.bound: "the answer is at most 100") is applied to every
finished run. No check written by hand judges a run: the earlier ones ("a count must be whole", ...) are in
experiments/baseline_m0/checks_m0.py, only to reproduce experiment E5.
"""
from ..twires import register_in_force


def _bound(vm, wire):
    """`@c1 vm.bound unit="pencils" maximum=100`: an answer that counts that unit stays within the bounds."""
    if not isinstance(vm.answer, (int, float)):
        return None
    unit = wire.get('unit')
    halt = vm.trace[-1] if vm.trace and vm.trace[-1].type == 'tool.halt' else None
    stated = vm.wmem[halt.get('answer')].get('unit') if halt and halt.get('answer') in vm.wmem else None
    if unit and stated and stated.lower() != unit.lower():       # the answer says it counts something else
        return None
    low, high = wire.get('minimum'), wire.get('maximum')
    if high is not None and vm.answer > float(high):
        return f'above the limit of {high} in force'
    if low is not None and vm.answer < float(low):
        return f'below the limit of {low} in force'
    return None


register_in_force('vm.bound', _bound)
