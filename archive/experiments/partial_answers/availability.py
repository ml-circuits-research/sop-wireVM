"""Check for observable branches before creating any training data."""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import json
import os

from trace_access import plain,Kind,q
from prefixes import files
from experiments.matched_interventions.archive import contracts,observed

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['PDATA'])


def fields(act):
    return frozenset((act.service,k) for k in act.fields)


def informed(turn):
    facts=set()
    for f in turn['frames']:
        for a in f['actions']:
            if a['act']!='INFORM' or (f['service'],a['slot']) in facts:
                return None
            facts.add((f['service'],a['slot']))
    return facts


def logs(split):
    catalog=contracts(q.source(split)[0])
    for _,name,batch in files((split,)):
        if name=='schema.json':
            continue
        for dialog in batch:
            turns=dialog['turns']
            steps=[]
            for t in turns[1::2]:
                step=observed(t,catalog)
                steps.append(step)
                if step.kind==Kind.OPERATION:
                    break
            assert steps[-1].kind==Kind.OPERATION
            yield dialog['dialogue_id'],turns,steps


def independent(turns,steps):
    if len(steps)<3 or not all(map(plain,steps[:-1])):
        return False
    seen={(f['service'],a['slot']) for f in turns[0]['frames'] for a in f['actions'] if a['act']=='INFORM'}
    service=steps[0].action.service
    for j,s in enumerate(steps[:-1]):
        keys=fields(s.action)
        if s.action.service!=service or seen&keys or informed(turns[2*j+2])!=keys:
            return False
        seen.update(keys)
    return True


def report(split):
    groups=defaultdict(list)
    c=Counter()
    size=Counter()
    for uid,turns,steps in logs(split):
        c['dialogues']+=1
        op=steps[-1].action
        prefix=[]
        whole=independent(turns,steps)
        if whole:
            assert op and not op.transactional
            size[tuple(sorted(len(s.action.fields) for s in steps[:-1]))]+=1
            c['independent']+=1
            c['joint']+=sum(len(s.action.fields) for s in steps[:-1])<=3
        for j,s in enumerate(steps[:-1]):
            if not plain(s):
                break
            prefix.append((turns[2*j]['utterance'],s.action))
            a=fields(s.action)
            if len(a)>=2:
                c['joint_questions']+=1
                given=informed(turns[2*j+2])
                if given and given<a:
                    c['observed_partial']+=1
            nxt=steps[j+1]
            if plain(nxt):
                move=('ask',fields(nxt.action))
            elif nxt.kind==Kind.OPERATION and op and not op.transactional:
                move=('read',(op.service,op.method))
            else:
                continue
            groups[tuple(prefix)].append((uid,turns[2*j+2]['utterance'],move))
    for group in groups.values():
        if len(group)<2:
            continue
        c['same_context_and_request']+=1
        pairs=[(x[-1],y[-1]) for x,y in combinations(group,2) if x[1]!=y[1]]
        c['different_replies']+=bool(pairs)
        c['different_next_action']+=any(a!=b for a,b in pairs)
        c['ask_or_read']+=any(a[0]!=b[0] for a,b in pairs)
        c['different_next_request']+=any(a!=b and a[0]==b[0]=='ask' for a,b in pairs)
        c['disjoint_next_requests']+=any(a[0]==b[0]=='ask' and not a[1]&b[1] for a,b in pairs)
    return dict(counts=c,field_sets={str(k):v for k,v in sorted(size.items())})


if __name__=='__main__':
    result={}
    for split in ('train','dev','test'):
        result[split]=report(split)
        print(split,result[split],flush=True)
    (HERE/'availability.json').write_text(json.dumps(result,indent=2)+'\n')
