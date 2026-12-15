"""Offline operations. A requirement is a hypothesis and can never serve as evidence."""
from collections import Counter
from itertools import product

from .. import VM, Refused, schema, parse
from ..twires import register, TWIRES
from .ontology import fact, ROOT, OutsideFragment

CONTRACT = ROOT/'schemas/tools/proofs.sop'
NAMES = schema.add_file(CONTRACT)
TYPES = {(r.get('of'),r.get('key')):r.get('to') for r in parse(CONTRACT.read_text())
         if r.type=='core.slot' and r.get('to')}


def emit(vm, call, tag, **fields):
    w = fact(vm.new_id('d'), tag, **fields)
    if any(a.type==w.type and a.slots==w.slots for a in vm.wmem.values()):
        raise Refused('already known')
    vm.into_wmem(w,call.id)
    vm.proof[w.id] = dict(via=call.type, inputs=[v for _,v in call.refs()])
    return w.id


def propose(vm, call, goal, link):
    if link.get('predicate')!=goal.get('predicate'):
        raise Refused('unrelated predicate')
    return [emit(vm,call,'need',kind=goal.get('kind'),**dict(link.strings()))]


def lineage(vm, call, need, member):
    if need.get('object')!=member.get('entity'):
        raise Refused('different entity')
    child, parent = member.get('kind'), need.get('kind')
    for w, proof in vm.kb.taxonomy([child]):
        if w.get('parent')==parent:
            wid = emit(vm, call, 'isA', child=child, parent=parent)
            vm.proof[wid]['edges'] = proof['from']
            return [wid]
    raise Refused('missing path')


def inherit(vm, call, member, edge):
    if member.get('kind')!=edge.get('child'):
        raise Refused('incompatible class')
    return [emit(vm,call,'instanceOf',entity=member.get('entity'),kind=edge.get('parent'))]


def confirm(vm, call, need, member):
    if need.get('object')!=member.get('entity') or need.get('kind')!=member.get('kind'):
        raise Refused('unsatisfied requirement')
    return [emit(vm,call,'witness',subject=need.get('subject'),object=need.get('object'))]


def execute(vm, call):
    fn = OPERATIONS[call.type]
    return fn(vm, call, **{k:vm.wmem[v] for k,v in call.refs()})


OPERATIONS = {'tool.propose':propose, 'tool.lineage':lineage,
              'tool.inherit':inherit, 'tool.confirm':confirm}
assert set(NAMES)==set(OPERATIONS)
for op in NAMES:
    register(op, None, execute, tier=3)


class ProofVM(VM):
    def fork(self):
        child = super().fork()
        child.ctxt = dict(self.ctxt)
        return child

    def candidates(self, names):
        # Index by the reference types declared in SOP before taking products.
        by_type = {}
        for w in self.wmem.values():
            by_type.setdefault(w.type, []).append(w.id)
        for name in names:
            keys = [k for k,_ in TWIRES[name].params]
            pools = [by_type.get('logic.witness' if name=='tool.halt' else TYPES[name,k], [])
                     for k in keys]
            for values in product(*pools):
                args = dict(zip(keys, values))
                if not self.check(self.call(name, **args)):
                    yield name, args

    def check(self, call):
        if call.type not in (*NAMES,'tool.halt'):
            return 'not in the proof vocabulary'
        if (len(call.slots)!=len(call.refs()) or
            sorted(k for k,_ in call.refs())!=sorted(k for k,_ in TWIRES[call.type].params)):
            return 'only the declared references are allowed'
        error = super().check(call)
        if error:
            return error
        if call.type=='tool.halt':
            if self.wmem[call.get('answer')].type!='logic.witness':
                return 'only a proved witness may be returned'
        elif any(self.wmem[ref].type!=TYPES[call.type,key] for key,ref in call.refs()):
            return 'argument type'
        return None


def start(engine, premises, question):
    vm=ProofVM(kb=engine.nouns)
    for i,sop in enumerate(premises):
        w, source = engine.lift(sop, f'p{i}', False)
        if w.type not in ('logic.link','logic.instanceOf','logic.isA'):
            raise OutsideFragment('expected positive, unqualified premises')
        vm.into_wmem(w, 'problem')
        vm.proof[w.id] = dict(source=source)
    q, source = engine.lift(question, 'q', True)
    if q.type!='logic.who':
        raise OutsideFragment('expected a question with one open subject')
    vm.into_wmem(q,'problem')
    vm.proof[q.id] = dict(source=source)
    return vm


def discover(initial, hint=None, budget=128, depth=5):
    """Best-first enumeration. The optional hint can only reorder existing choices."""
    import heapq
    frontier = [(0,0,0,initial)]
    stats=Counter()
    while frontier:
        rank,steps,_,vm=heapq.heappop(frontier)
        if steps>=depth:
            continue
        for name,args in vm.candidates(['tool.halt',*NAMES]):
            if stats['tried']>=budget:
                return None,stats,'budget'
            if name=='tool.propose' and any(w.type=='logic.need' for w in vm.wmem.values()):
                continue  # one open question
            stats['tried']+=1
            child=vm.fork()
            try:
                made=child.step(child.call(name,**args))
            except Refused:
                stats['refused']+=1
                continue
            if child.halted:
                return child,stats,'complete'
            priority=rank
            if hint and name=='tool.propose':
                priority=int(child.wmem[made[0]].get('subject')!=hint)
            heapq.heappush(frontier,(priority,steps+1,stats['tried'],child))
    return None,stats,'unproved'


def replay(initial, trace):
    """Use a clean machine and only the selected operation names and argument IDs."""
    if initial.trace or initial.halted:
        raise Refused('expected an unused machine')
    for c in trace:
        error = initial.check(c)
        if error:
            raise Refused(error)
        initial.step(initial.call(c.type, **dict(c.refs())))
    if not initial.halted:
        raise Refused('incomplete proof')
    used = {w.id for w in initial.support(initial.answer_wire)}
    if 'q' not in used or any(c.id not in used for c in initial.trace[:-1]):
        raise Refused('unused call or missing question')
    return initial


def certify(engine, premises, question, trace):
    """Recompute using fresh inputs. Check uniqueness and the witness against SOP inference."""
    vm = replay(start(engine, premises, question), trace)
    for wid, entry in vm.proof.items():
        if 'edges' in entry:
            w = vm.wmem[wid]
            if not engine.verify_path((w.get('child'),w.get('parent')), {'from':entry['edges']}):
                raise Refused('unverified taxonomy path')
    evidence = engine.ask(premises, question)
    w = vm.wmem[vm.answer_wire]
    if (evidence.get('status')!='supported' or evidence.get('bindings')!=[w.get('subject')]
            or not any(parse(p['sop'])[0].slots==w.slots for p in evidence['proofs'])):
        raise Refused('ambiguous or unconfirmed answer')
    return vm, evidence
