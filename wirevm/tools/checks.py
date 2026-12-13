"""Checks: tools that judge a finished run without an answer key, and what a wire in force demands.

A check takes the machine after tool.halt and returns the reason the run is wrong, or None. The thinking loop
(wirevm/think.py) only calls them and counts votes; what makes an answer implausible is said here.
"""
from ..twires import TWIRES, register_check, register_in_force


def _unit(vm, wire_id, memo):
    """What a number counts, when that is known: the unit of a number of the text; for a sum or a difference
    of two numbers of one unit, that unit."""
    if wire_id in memo:
        return memo[wire_id]
    w = vm.wmem[wire_id]
    unit = w.get('unit')
    by = w.get('by')
    if unit is None and by:
        call = next(c for c in vm.trace if c.id == by)
        if call.type in ('tool.add', 'tool.sub'):
            a, b = _unit(vm, call.get('a'), memo), _unit(vm, call.get('b'), memo)
            unit = a if a and a == b else None
    memo[wire_id] = unit.lower() if unit else None
    return memo[wire_id]


def units_agree(vm):
    memo = {}
    for c in vm.trace:
        if c.type in ('tool.add', 'tool.sub'):
            a, b = _unit(vm, c.get('a'), memo), _unit(vm, c.get('b'), memo)
            if a and b and a != b:
                return f'{c.type} of {a} and {b}'
    return None


def _asked(vm):
    for w in vm.wmem.values():
        if w.type == 'syntax.nominal' and [d.lower() for d in w.all('dependent')][:2] == ['how', 'many']:
            return w
    return None


def count_is_whole(vm):
    if not isinstance(vm.answer, (int, float)) or _asked(vm) is None:
        return None
    if vm.answer < 0:
        return 'a negative count'
    if abs(vm.answer - round(vm.answer)) > 1e-9:
        return 'a count that is not whole'
    return None


def answer_unit_fits(vm):
    asked = _asked(vm)
    if asked is None or not isinstance(vm.answer, (int, float)):
        return None
    unit = _unit(vm, vm.answer_wire, {})
    if unit and unit != asked.get('head', '').lower():
        return f'the answer counts {unit}, the question asks for {asked.get("head")}'
    return None


def answer_is_computed_or_found(vm):
    """A number of the text given back as it stands answers nothing."""
    if isinstance(vm.answer, (int, float)) and vm.origin.get(vm.answer_wire) == 'problem':
        return 'the answer is a number of the text'
    return None


def lookups_used(vm):
    used = {ref for c in vm.trace for _, ref in c.refs()}
    for c in vm.trace:
        if TWIRES[c.type].tier >= 1 and not TWIRES[c.type].pure and c.type != 'tool.halt':
            brought = [i for i, via in vm.origin.items() if via == c.id]
            if brought and not any(i in used for i in brought):
                return f'{c.type} brought nothing that was used'
    return None


def fact_fits_question(vm):
    if isinstance(vm.answer, (int, float)) or vm.answer_wire is None or not vm.is_fact(vm.answer_wire):
        return None
    question = next((c for c in reversed(list(vm.wmem.values()))
                     if c.type == 'syntax.clause' and c.get('form') == 'interrogative'), None)
    if question is None:
        return None
    words = set()

    def collect(i, seen):
        if i in seen or i not in vm.wmem:
            return
        seen.add(i)
        w = vm.wmem[i]
        words.update(v.lower() for _, v in w.strings())
        for _, ref in w.refs():
            collect(ref, seen)
    seen = set()
    collect(question.id, seen)
    for w in vm.wmem.values():                              # relations that start inside the question
        if w.type == 'syntax.relation' and w.get('from') in seen:
            collect(w.id, seen)
    fact = vm.wmem[vm.answer_wire]
    if fact.type.rsplit('.', 1)[-1].lower() not in words:
        return 'the fact is not of the kind the question asks for'
    values = [str(v).lower() for _, _, v in fact.slots]
    if not any(v in words for v in values):
        return 'the fact is not about what the question names'
    if all(v in words for v in values):
        return 'the fact only repeats the question'
    return None




# ---- what is in force: a wire of the session that every answer must respect ------------------------------
def _bound(vm, wire):
    """`@c1 vm.bound unit="pencils" maximum=100`: an answer that counts that unit stays within the bounds."""
    if not isinstance(vm.answer, (int, float)):
        return None
    asked = _asked(vm)
    unit = wire.get('unit')
    if unit and asked is not None and asked.get('head', '').lower() != unit.lower():
        return None
    low, high = wire.get('minimum'), wire.get('maximum')
    if high is not None and vm.answer > float(high):
        return f'above the limit of {high} in force'
    if low is not None and vm.answer < float(low):
        return f'below the limit of {low} in force'
    return None


for _check in (units_agree, count_is_whole, answer_unit_fits, answer_is_computed_or_found, lookups_used, fact_fits_question):
    register_check(_check)
register_in_force('vm.bound', _bound)
