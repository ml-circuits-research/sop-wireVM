"""Retrospective bounds for a single decision from an identical opening."""
import argparse
from collections import Counter,defaultdict
from itertools import combinations
import json
from multiprocessing import get_context
from pathlib import Path
import torch

from archive import episodes,files
from independence import c,q,block,Act,Kind
from interpret_run import SEEDS,all_models
from simulate import public_choice
from score_actions import rows_from,publish,HEADER
from assess_frame import replayed

HERE=Path(__file__).resolve().parent
PLAN=q.sha((HERE/'protocol.md').read_bytes())
OUT=HERE/'results.json'
LIMIT=c.MAX_FIELDS
BASE=1<<32
HEADER_OUT=('dialogue','opening','depth','projection','kind','target','destination','union_id','bundles',
            'width','offered','options',*(f'seed_{n}' for n in SEEDS))


def pack(items):
    assert all(0<v<BASE for v in items)
    return sum(x*BASE**i for i,x in enumerate(items))


def unpack(value):
    result=[]
    while value:
        value,code=divmod(value,BASE)
        result.append(code)
    return result


def alternatives(steps,width):
    first=steps[0]
    if not first.action or first.examples:
        return []
    opts=[first.action]
    for size in range(1,min(width,LIMIT)+1):
        for group in combinations(steps[:width],size):
            keys=[k for item in group for k in item.action.fields]
            if len(keys)<=LIMIT:
                ask=Act.ask(first.action.service,keys)
                if ask!=first.action:
                    opts.append(ask)
    assert len(opts)==len(set(opts))
    return opts


def nominate(text):
    view=c.views[0]
    menu=view.observe([(text,c.p.syntax[text])],[])
    return menu.choices,tuple(public_choice(menu,actor) for actor in policies)


def derive(split):
    global policies
    live=split!='train'
    if live:
        c.init(split)
        policies=all_models()[::2]
        steps,source=c.records,c.p.ds
        ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
        traces={uid:(n,[p[0] for p in paths[::2]]) for uid,n,paths in replayed(split,ref)}
        texts=list(dict.fromkeys(seq[0][0] for seq in source.values()))
        with get_context('fork').Pool(12) as pool:
            observed=dict(zip(texts,pool.map(nominate,texts,chunksize=8),strict=True))
    else:
        schema,records=q.source(split)
        steps,source=episodes(split,schema),dict(records)
    widths={r['dialogue_id']:block(r['turns'],steps[r['dialogue_id']])
            for _,name,rows in files((split,)) if name!='schema.json' for r in rows}
    ids=defaultdict(dict)
    def number(k,v):
        table=ids[k]
        return table.setdefault(v,len(table)+1)
    result=[]
    for uid,seq in source.items():
        text=seq[0][0]
        path=steps[uid]
        first=path[0]
        dest=seq[2*len(path)-1][1][0]
        requests=[step.action for step in path[:-1] if step.kind==Kind.REQUEST]
        known=all(requests)
        union=frozenset((a.service,k) for a in requests for k in a.fields) if known else None
        bundles=tuple(sorted((a.service,a.fields) for a in requests)) if known else None
        width=widths[uid]
        opts=alternatives(path,width)
        code=lambda a:number('action',a)
        encoded=[code(a) for a in opts]
        picks=[-1]*len(SEEDS)
        offered=-1
        if live:
            menu,indices=observed[text]
            offered=sum(1<<i for i,a in enumerate(opts) if a in menu)
            w,prior=traces[uid]
            assert w==width
            picks=[]
            for j,(size,pick,kind,mask) in enumerate(prior):
                assert size==len(menu) and pick==indices[j]
                act=menu[pick]
                assert int(act.kind)+4*int(act.transactional)==kind
                assert (act in opts)==bool(mask)
                assert bool(opts and act==opts[0])==(mask==1)
                picks.append(code(act))
        result.append((uid,number('text',text),len(path),number('projected',first),int(first.kind),
                       encoded[0] if encoded else 0,number('destination',dest),
                       number('union',union) if known else 0,number('bundles',bundles) if known else 0,
                       width,offered,pack(encoded),*picks))
    return result


def group_type(group):
    if len({r['destination'] for r in group})>1:
        return 'destination'
    if any(not r['bundles'] or r['kind']!=Kind.REQUEST for r in group):
        return 'other'
    if len({r['union_id'] for r in group})>1:
        return 'different_fields'
    if len({r['bundles'] for r in group})>1:
        return 'grouping'
    return 'order'


def stats(rows,live):
    groups=defaultdict(list)
    for r in rows:
        groups[r['opening']].append(r)
    report=Counter()
    observed=defaultdict(lambda:[0]*len(SEEDS))
    categories=defaultdict(Counter)
    for group in groups.values():
        n=len(group)
        report['openings']+=1
        report['dialogues']+=n
        freq=Counter(r['projection'] for r in group)
        report['projected_unavoidable']+=n-max(freq.values())
        if len(freq)>1:
            report['projected_conflicts']+=n
        supported=[r for r in group if r['target']]
        report['supported']+=len(supported)
        conflict=len({r['target'] for r in supported})>1
        if conflict:
            details=categories[group_type(supported)]
            details['groups']+=1
            details['dialogues']+=len(supported)
        for mode in ('historical','independent'):
            sets=[]
            for r in group:
                opts=unpack(r['options'])
                assert r['target']==(opts[0] if opts else 0) and r['offered']<1<<len(opts)
                if mode=='historical':
                    opts=opts[:1]
                sets.append([(i,k) for i,k in enumerate(opts) if k])
            for offered in ((False,True) if live else (False,)):
                key=mode+('_offered' if offered else '_contract')
                accepted=[{k for i,k in opts if not offered or r['offered']&(1<<i)}
                          for opts,r in zip(sets,group,strict=True)]
                possible=sum(bool(v) for v in accepted)
                best=max(Counter(k for v in accepted for k in v).values(),default=0)
                report[key+'_unavailable']+=n-possible
                report[key+'_conflicts']+=possible-best
                report[key+'_best']+=best
                if conflict and not offered:
                    details[mode+'_unavoidable']+=possible-best
                if offered:
                    for j,seed in enumerate(SEEDS):
                        pick,={r['seed_'+str(seed)] for r in group}
                        success=sum(pick in v for v in accepted)
                        assert success<=best
                        observed[mode][j]+=success
    for k in report:
        if k.endswith('_best'):
            key=k[:-5]
            assert report[k]+report[key+'_conflicts']+report[key+'_unavailable']==len(rows)
    return dict(counts=report,conflicting_supported=categories,matched=observed)


def summarize(split,rows):
    assert len(rows)==len({r['dialogue'] for r in rows})
    for r in rows:
        assert (r['offered']==-1)==(split=='train')
        assert r['width']==0 or 2<=r['width']<r['depth']
    return {k:stats(sub,split!='train') for k,sub in
            [('all',rows),('long',[r for r in rows if r['depth']>=3])]}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    result=dict(plan=PLAN,seeds=list(SEEDS))
    for split in ('train','dev','test'):
        name='indistinguishable-openings-'+split
        if verify:
            digest=q.load(OUT)[split]['manifest']
        else:
            data=derive(split)
            summarize(split,[dict(zip(HEADER_OUT,row,strict=True)) for row in data])
            digest=publish('toolVSS/'+name+'-v1',HEADER_OUT,data)
        report=summarize(split,rows_from(name,digest,HEADER_OUT))
        result[split]=dict(report,manifest=digest)
        print(split,report,flush=True)
    if verify:
        assert q.load(OUT)==result
    else:
        OUT.write_text(json.dumps(result,indent=2)+'\n')
