"""Count supervised action patterns with the same unit for old and new inputs."""
from collections import Counter
import json
import sys
from pathlib import Path
import numpy as np
from recipes import DEST, batches
from train import source
from bank import require, sha
from wirevm.sop import parse


def original():
    manifest=source('typed')[0]
    root=DEST/'typed'
    menu=json.loads((root/'menu.json').read_bytes())
    require(sha(root/'wire.npz')==manifest['arrays']['wire.npz'] and
            sha(root/'menu.json')==manifest['menu'],'Mismatched compiled edition')
    ops=menu['catalog']['ops']
    with np.load(root/'wire.npz',allow_pickle=False) as data:
        ids=data['gold']
        train=~data['dev'].astype(bool)
        actions=ids[train[ids[:,0]],2]
    stops=np.flatnonzero(actions==0)
    require(len(stops)==train.sum(),'Missing STOP')
    spans=iter(zip(np.r_[0,stops+1][:-1],stops,strict=True))
    for batch in batches('typed',menu['stamps'],Counter()):
        for session in batch:
            group=[]
            for row in session:
                if row['split']!='train' or row.get('example')=='context':
                    continue
                a,b=next(spans)
                group.append(tuple(ops[i] for i in actions[a:b]))
            if group:
                yield group
    require(next(spans,None) is None,'Missing supervised rows')


def simulated(folder):
    config=json.loads((folder/'inputs.json').read_bytes())
    path=folder/'groups.jsonl'
    require(config['purpose']=='training' and config['groups.jsonl']==sha(path),'Changed training input')
    for raw in path.read_text().splitlines():
        for session in json.loads(raw):
            group=[]
            for row in session:
                require(row['split']=='train','Wrong partition')
                if row['example']=='target':
                    require('learn_steps' not in row,'Expected full-turn supervision')
                    group.append(tuple(w.type for w in parse(row['calls'])))
            if group:
                yield group


def audit(sessions):
    pairs=Counter()
    forms=Counter()
    lengths=Counter()
    for group in sessions:
        lengths[len(group)]+=1
        forms.update(group)
        pairs.update(zip(group,group[1:]))
    def drawing(program):
        return any(a.startswith('tool.draw-') for a in program)
    mixed=sum(n for (p,q),n in pairs.items() if drawing(p)!=drawing(q))
    operations=Counter()
    for program,n in forms.items():
        for a in set(program):
            operations[a]+=n
    report=dict(requests=sum(forms.values()),forms=len(forms),sessions=sum(lengths.values()),
                requests_in_sessions={str(k):lengths[k] for k in sorted(lengths)},
                adjacent_pairs=sum(pairs.values()),distinct_adjacent_pairs=len(pairs),
                switches_drawing_other=mixed,
                multi_create=sum(n for p,n in forms.items() if p.count('tool.draw-node')+p.count('tool.draw-shape')>=2),
                multiple_arrows=sum(n for p,n in forms.items() if p.count('tool.draw-arrow')>=2),
                multiple_operations=sum(n for p,n in forms.items() if len(p)>1),
                operations_by_request=dict(sorted(operations.items())))
    return report,forms


if __name__=='__main__':
    old,base=audit(original())
    new,extra=audit(simulated(Path(sys.argv[1])))
    print(json.dumps(dict(original=old,open_and_soda=new,forms_absent_in_original=len(extra.keys()-base.keys()),
                          requests_with_new_form=sum(n for p,n in extra.items() if p not in base)),indent=2))
