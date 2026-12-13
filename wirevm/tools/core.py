"""The minimal TWire set: four computations, the two lookups and the end of a run."""
from ..twires import P, register
from ..vm import Refused


def _halt(vm, call):
    ref = call.get('answer')
    vm.answer = vm.read_answer(ref)
    vm.answer_wire = ref
    vm.halted = True
    return []


def _kb_find(vm, call):
    if vm.room() <= 0:
        raise Refused('working memory is full')
    if vm.kb is None:
        return []
    made = []
    for w in vm.kb.find(vm.words_of(call.get('about')), vm.k):
        if vm.room() > 0 and vm.into_wmem(w, call.id):
            made.append(w.id)
    return made


def _ctx_find(vm, call):
    """Statements of CTXT that share a word with the referred wire: the most recent first, at most k
    statements, each brought whole (a statement is the wires that hang together through references)."""
    if vm.room() <= 0:
        raise Refused('working memory is full')
    words = {x.lower() for x in vm.words_of(call.get('about'))}
    made, statements = [], 0
    for w in reversed(list(vm.ctxt.values())):
        if w.id in vm.wmem or not words & {v.lower() for _, v in w.strings()}:
            continue
        group = [x for x in vm.statement(w.id) if x.id not in vm.wmem]
        if len(group) > vm.room():
            break
        for x in group:
            vm.into_wmem(x, call.id)
            made.append(x.id)
        statements += 1
        if statements == vm.k:
            break
    return made


NUM2 = [('a', 'num'), ('b', 'num')]
register('tool.add', None, pure=lambda a, b: a + b, fp=lambda a, b: (a + b) % P, solve=lambda a, t: t - a, commutative=True)
register('tool.sub', None, pure=lambda a, b: a - b, fp=lambda a, b: (a - b) % P, solve=lambda a, t: a - t)
register('tool.mul', None, pure=lambda a, b: a * b, fp=lambda a, b: a * b % P, solve=lambda a, t: t / a if a else None,
         commutative=True)
register('tool.div', None, pure=lambda a, b: a / b if b else None, fp=lambda a, b: a * pow(b, P - 2, P) % P if b else None,
         solve=lambda a, t: a / t if t else None)
register('tool.halt', None, _halt)
register('tool.kb-find', None, _kb_find, tier=1)
register('tool.ctx-find', None, _ctx_find, tier=2)
