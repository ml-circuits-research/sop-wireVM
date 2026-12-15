"""Separate active improvements from suppression at the first differing transition."""
from collections import Counter,defaultdict
from itertools import groupby
import json

from transition_scores import ARMS,HEAD,HERE,rows_from,q


def place(row):
    if row['opening']:
        return 'entry'
    if row['goal']==1:
        return 'switch'
    return 'active'


def delta(original,other):
    if original<2:
        return 'start'
    if other<2:
        return 'withhold'
    return 'different_method'


def matches(proposal,target):
    return (proposal<2 and target==0) or (proposal>=2 and proposal==target)


def analyse(split,report):
    ref = report[split]
    rows = rows_from('joint-transition-'+split,ref['manifest'],HEAD)
    outcome = {}
    for arm in ARMS:
        errors = defaultdict(Counter)
        matrix = defaultdict(Counter)
        for _,steps in groupby(rows,lambda r:r['dialogue']):
            reached = True
            for r in steps:
                x,y = r[arm+'_index'],r['target']
                projected = 'wait' if x==0 else 'unavailable' if x==1 else 'proposal'
                target = 'wait' if y==0 else 'unavailable' if y==1 else 'reachable'
                matrix[target][projected] += 1
                if reached and not matches(x,y):
                    cause = ('extra' if not y else 'no_method' if not r['nominated']
                             else 'different_arguments' if y==1 else 'omitted' if x<2 else 'wrong_choice')
                    errors[place(r)][cause] += 1
                    reached = False
        assert sum(sum(g.values()) for g in errors.values())+ref['complete']['totals'][ARMS.index(arm)]==ref['complete']['n']
        outcome[arm] = dict(first_obstacle=errors,decisions=matrix)
    for left in ('serial','scores'):
        changes = defaultdict(Counter)
        effects = defaultdict(Counter)
        for _,group in groupby(rows,lambda r:r['dialogue']):
            turns = list(group)
            def end(arm):
                return next((j for j,r in enumerate(turns) if not matches(r[arm+'_index'],r['target'])),len(turns))
            first,second = end(left),end('joint')
            if first==second:
                continue
            r = turns[min(first,second)]
            change = delta(r[left+'_index'],r['joint_index'])
            effect = ('gained' if second==len(turns) else 'lost' if first==len(turns)
                      else 'further' if second>first else 'earlier')
            changes[effect][change] += 1
            effects[effect][place(r)] += 1
        assert (sum(changes['gained'].values())-sum(changes['lost'].values())
                ==ref['complete']['totals'][2]-ref['complete']['totals'][ARMS.index(left)])
        outcome['joint-'+left] = dict(first_change=changes,scope=effects)
    return outcome


if __name__=='__main__':
    report = q.load(HERE/'results.json')
    out = {split:analyse(split,report) for split in ('dev','test')}
    (HERE/'breakdown.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out['test']))
