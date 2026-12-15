"""Audit information requirements of the archived catalog task, without a model."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random

from necessity import Node, requirement
from wirevm import Refused
from wirevm.tools import route

SOURCE = '73069c17c3637c1ef6d7582ff06b811e82fd5ccfce462c419fa8e2dc0f33b3c6'


def tree(kb, prompt, visible, blocked, wanted, origin):
    root = route.begin(kb, prompt, visible)
    # Scope is the complete catalog subgraph, including actual say and halt.
    # A single source per action is enforced below. No private key in the menu.
    def visit(vm, obs):
        if vm.halted:
            ready, = [w for w in vm.wmem.values() if w.type == 'dialog.ready']
            ok = ready.get('text') == wanted and vm.proof.get('source') == origin
            return Node(obs, accepted=ok)
        if len(vm.trace) >= 4:
            raise ValueError('catalog contract changed, cannot certify exhaustion')
        menu = [(a, args) for a, args in vm.candidates(route.NAMES) if a not in blocked]
        if not menu:
            return Node(obs, accepted=False)
        if len({a for a,_ in menu}) != len(menu):
            raise ValueError('multiple bindings, expose arguments explicitly')
        edges = []
        for name, args in menu:
            copy = vm.fork()
            try:
                made = copy.step(copy.call(name, **args))
            except Refused:
                child = Node('refusal', accepted=False)
            else:
                # Values returned by inspection are public. Stable row IDs are not.
                result = [copy.wmem[k] for k in made]
                observation = json.dumps([(w.type,list(w.strings())) for w in result])
                child = visit(copy, observation)
            edges.append((name,child))
        return Node(obs,tuple(edges))
    return visit(root,prompt)


def main():
    path = Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))/'e41/fixtures.json'
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError('fixture version changed')
    data = json.loads(raw)
    rows = {f'k.{i}':r for i,r in enumerate(data['catalog'])}
    ids = list(rows)
    random.Random(2001).shuffle(ids)
    ids = ids[-100:]
    fields = ['address','city']
    kb = dict(catalog=rows,fields=fields,clarify=data['clarify'],
              certified={k:dict(sop=v,output=k) for k,v in data['outputs'].items()})
    counts = {}
    blind = Counter()
    for i, key in enumerate(ids):
        other = next(k for k in ids[i+1:]+ids[:i] if all(rows[k][f]!=rows[key][f] for f in fields))
        f, g = fields[i%2],fields[1-i%2]
        prompt = list(data['query'].values())[4*(i%2)+(i//2)%4]
        def world(seen, blocked=(), multiple=False):
            target = data['clarify'] if multiple else rows[key][f]+'.'
            return tree(kb,prompt,seen,blocked,target,None if multiple else (key,f))
        shown = world([(key,f)])
        hidden = world([(key,g)])
        ambiguous = world([(key,f),(other,f)],multiple=True)
        disabled = world([(key,f)],('tool.reuse',))
        impossible = world([(key,g)],('tool.lookup',))
        for label, roots in [('visible_hidden',[shown,hidden]),
                             ('visible_hidden_ambiguous',[shown,hidden,ambiguous]),
                             ('disable_reuse',[shown,disabled]),
                             ('disable_lookup_hidden',[hidden,impossible])]:
            counts.setdefault(label,Counter())[requirement(roots)]+=1
        # Constructive stronger witness. A constant operation sequence works
        # in all three single-item solvable worlds, irrespective of the menus.
        for root in (shown,hidden,disabled):
            node = root
            for name in ('tool.inspect','tool.lookup','tool.say','tool.halt'):
                node = dict(node.edges)[name]
            blind['attempts']+=1
            blind['successes']+=int(node.accepted)
    result = dict(source=SOURCE,groups=counts,constant_path=blind)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
