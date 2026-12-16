"""Count observation-identical prefixes before a request and actual policy exposure."""
import argparse
from collections import Counter,defaultdict
from itertools import combinations
import json

from archive import episodes
from openings import q,HERE,Kind
from score_sets import previous,SEEDS
from interpret_run import c,env,Interpreted,model,all_models
from simulate import public_choice
import torch

REPORT=HERE/'branches.json'
PLAN=q.sha((HERE/'branches.md').read_bytes())


def difference(a,b):
    if (a.kind,a.service,a.method)!=(b.kind,b.service,b.method):
        return 'direction'
    if a.fields!=b.fields:
        return 'fields'
    if a.arguments!=b.arguments:
        return 'values'
    return 'identical'


def observations(source,records):
    groups=defaultdict(list)
    for uid,turns in source.items():
        steps=records[uid]
        prefix=[]
        for j,item in enumerate(steps[:-1]):
            if item.examples or not item.action:
                break
            prefix.append((turns[2*j][0],item.action))
            nxt=steps[j+1]
            if item.kind==Kind.REQUEST and not nxt.examples and nxt.action:
                groups[tuple(prefix)].append((uid,turns[2*j+2][0],nxt.action))
    return groups


def live(split,groups,records):
    prior={uid:paths[::2] for uid,depth,new,n,paths in previous(split)}
    c.init(split)
    actor=all_models()[::2]
    view=Interpreted(c.views[0],*model())
    @torch.inference_mode()
    def replay(uid,depth):
        own=[]
        history=[]
        result={}
        for seed,(path,net) in enumerate(zip(prior[uid],actor,strict=True)):
            if not all(i<len(path) and path[i][3]==1<<i for i in range(depth)):
                continue
            if not history:
                history=[env.opening(uid)]
                own=[step.action for step in records[uid][:depth]]
                history.extend(env.response(uid,(i,)) for i in range(depth))
                menu=view.observe(history,own)
            pick=public_choice(menu,net)
            assert path[depth][:2]==[len(menu.choices),pick]
            act=menu.choices[pick]
            result[seed]=act
        return result
    items={(uid,len(prefix)) for prefix,seq in groups.items() if len(seq)>1 for uid,_,_ in seq}
    return {k:replay(*k) for k in sorted(items)}


def summarize(split):
    schema,turns=q.source(split)
    records=episodes(split,schema)
    groups=observations(dict(turns),records)
    reached=live(split,groups,records) if split!='train' else {}
    pairs=Counter()
    positions=defaultdict(set)
    ids=defaultdict(set)
    exposure=Counter()
    outcomes=[Counter() for _ in SEEDS]
    categories=defaultdict(Counter)
    by_type=defaultdict(lambda:[Counter() for _ in SEEDS])
    methods=defaultdict(Counter)
    support=defaultdict(Counter)
    for i,(prefix,seq) in enumerate(groups.items()):
        for (left,lt,l),(right,rt,r) in combinations(seq,2):
            assert left!=right
            kind=difference(l,r)
            name=('same_reply_' if lt==rt else 'different_reply_')+kind
            pairs[name]+=1
            positions[name].add(i)
            ids[name].update((left,right))
            if lt==rt or kind not in ('direction','fields'):
                continue
            positions['branch'].add(i)
            ids['branch'].update((left,right))
            pairs['branch']+=1
            typ=kind if kind=='direction' else 'fields_'+l.kind.name.lower()
            categories[typ][i]+=1
            methods[typ][tuple(sorted(((l.service,l.method),(r.service,r.method))))]+=1
            if split=='train':
                continue
            a,b=(reached[uid,len(prefix)] for uid in (left,right))
            assert set(a)==set(b)
            exposure[len(a)]+=1
            for seed,x in a.items():
                y=b[seed]
                for k in (outcomes[seed],by_type[typ][seed]):
                    k['reached']+=1
                    k['changed']+=difference(x,y) in ('direction','fields')
                    k['shape']+=all(difference(g,h) in ('values','identical') for g,h in ((x,l),(y,r)))
                    k['exact']+=x==l and y==r
                if x==l and y==r:
                    support[typ][i]+=1
    counts={k:dict(pairs=pairs[k],prefixes=len(positions[k]),dialogues=len(ids[k])) for k in sorted(pairs)}
    out=dict(observations=sum(map(len,groups.values())),prefixes=len(groups),
             repeated=sum(len(v)>1 for v in groups.values()),contrasts=counts)
    out['types']={t:dict(pairs=sum(v.values()),prefixes=len(v),largest_prefix=max(v.values()),
                         method_groups=len(methods[t]),largest_method_group=max(methods[t].values()))
                  for t,v in sorted(categories.items())}
    if split!='train':
        for t,stats in out['types'].items():
            stats['seeds']=[{k:v[k] for k in ('reached','changed','shape','exact')} for v in by_type[t]]
            stats['prefixes_with_exact_pair_in_any_run']=len(support[t])
        out.update(exposure={str(k):v for k,v in sorted(exposure.items())},
                   seeds=[{k:v[k] for k in ('reached','changed','shape','exact')} for v in outcomes])
    return out


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    result=dict(plan=PLAN,seeds=list(SEEDS))
    for split in ('train','dev','test'):
        result[split]=summarize(split)
        print(split,result[split],flush=True)
    if verify:
        assert q.load(REPORT)==result
    else:
        REPORT.write_text(json.dumps(result,indent=2)+'\n')
