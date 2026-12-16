"""Private evidence diagnosis. No code in the dialogue policy imports this module."""
import argparse
from collections import Counter,defaultdict
from itertools import groupby
import json
from multiprocessing import get_context
from pathlib import Path

import torch

import independence as env
from independence import c,q
from archive import files
from order_probe import KEYS as ORDER,PATH as REF
from probe import category,reading,TYPES
from score_actions import publish,rows_from
from wirevm.tools.discourse import surface

HERE=Path(__file__).resolve().parent
PLAN=q.sha((HERE/'protocol.md').read_bytes())
RESULT=HERE/'results.json'
HEADER=('dialogue','long','transaction','new','method','arguments','assignment','ordinal',
        'kind','assigned','present','flags')
FLAGS=('literal','converted','other_spelling','unsupported_tokens','informed','default','enum',
       'seen','asked','replied','other_role','other_spelling_seen')
BIT={k:1<<i for i,k in enumerate(FLAGS)}
GAPS=('literal','converted','other_spelling','unsupported_tokens','informed','default','unlocated')
GROUPS=('all','independent','long','unseen','transaction')


def contains(seq,part):
    return bool(part) and any(seq[i:i+len(part)]==part for i in range(len(seq)-len(part)+1))


def seen_values():
    result=defaultdict(set)
    for uid,turns in q.source('train')[1]:
        method,values,_=next(op for text,op in turns if op)
        expressions=set()
        for t,(text,op) in enumerate(turns):
            if op:
                break
            if not t%2:
                seq=surface(text)
                expressions.update(seq[i:j] for i in range(len(seq)) for j in range(i+1,min(i+4,len(seq))+1))
        for v in values.values():
            result[v].update(expressions)
    return result


def witness(role,v,service,method,turns,observations):
    flags=set()
    spec=fields.fields[service][role]
    if v in spec['possible_values']:
        flags.add('enum')
    if v==fields.defaults[(service,method)].get(role):
        flags.add('default')
    if v in familiar:
        flags.add('seen')
    wanted=surface(v)
    for j,(words,retained,converted) in enumerate(observations):
        if contains(words,wanted):
            flags.add('literal' if Counter(wanted)<=retained else 'unsupported_tokens')
        for i,k,value in converted:
            if v==value:
                flags.add('converted' if Counter(words[i:k])<=retained else 'unsupported_tokens')
        asked=j>0 and any(a['slot']==role and a['act']=='REQUEST'
                          for f in turns[2*j-1]['frames'] if f['service']==service for a in f['actions'])
        if asked:
            flags.add('asked')
        for f in turns[2*j]['frames']:
            if f['service']!=service:
                continue
            for a in f['actions']:
                if a['slot']!=role or a['act']!='INFORM' or v not in a.get('canonical_values',[]):
                    continue
                flags.add('informed')
                if asked:
                    flags.add('replied')
                if len(a['canonical_values'])!=1:
                    continue
                for raw in a['values']:
                    phrase=surface(raw)
                    if phrase==wanted or not contains(words,phrase):
                        continue
                    if Counter(phrase)<=retained:
                        flags.add('other_spelling')
                        if phrase in familiar.get(v,()):
                            flags.add('other_spelling_seen')
                    else:
                        flags.add('unsupported_tokens')
    return flags


def inspect(uid):
    steps=c.records[uid]
    history=[env.opening(uid)]+[env.response(uid,(i,)) for i in range(len(steps)-1)]
    opts=c.views[0].project(history)
    # The checker reads the first operation only after projection.
    (service,method),values,_=c.p.ds[uid][2*len(steps)-1][1]
    contract=catalog[service,method]
    d=next((o for o in opts.decisions if o.projection.contract.name==contract.name),None)
    by_role={k:{a.value for a in cells} for k,cells in d.projection.grid.items()} if d else {}
    if d:
        for k,v in d.values.items():
            by_role[k].add(v)
    observations=[reading(t,s,origin) for t,s in history]
    turns=raw[uid]
    base=(uid,int(len(steps)>=3),int(contract.transactional),int(service in c.unseen),
          int(d is not None),len(values),int(bool(d and d.values==values)))
    data=[]
    for k,v in sorted(values.items()):
        flags=witness(k,v,service,method,turns,observations)
        if any(v in opts for role,opts in by_role.items() if role!=k):
            flags.add('other_role')
        kind=TYPES.index(category(fields.fields[service][k],v))
        ordinal=(contract.required+contract.optional).index(k)
        data.append((*base,ordinal,kind,int(bool(d and d.values.get(k)==v)),int(v in by_role.get(k,())),
                     sum(BIT[z] for z in flags)))
    return data or [(*base,-1,-1,0,0,0)]


def derive(split):
    global fields,origin,raw,catalog
    env.setup(split)
    raw={d['dialogue_id']:d['turns'][:2*len(c.records[d['dialogue_id']])-1]
         for _,name,ds in files((split,)) if name!='schema.json' for d in ds}
    fields=q.policy.base.policy.dialogue.sources
    origin=q.policy.base.evidence.origin
    catalog={x.name:x for x in c.views[0].catalog}
    with get_context('fork').Pool(14) as pool:
        return [r for rows in pool.imap(inspect,c.p.ds,chunksize=5) for r in rows]


def bucket(flags):
    return next((k for k in GAPS[:-1] if flags&BIT[k]),GAPS[-1])


def report(split,rows):
    order={r['dialogue']:r for r in rows_from('request-order-'+split,q.load(REF)[split]['manifest'],ORDER)}
    counts={k:Counter() for k in GROUPS}
    types={k:defaultdict(Counter) for k in GROUPS}
    masks=dict(grid=0,literal=BIT['literal'],spelling=BIT['other_spelling'],conversions=BIT['converted'],
               raw=BIT['unsupported_tokens'],statement=BIT['informed'],default=BIT['default'])
    for uid,it in groupby(rows,key=lambda r:r['dialogue']):
        items=list(it)
        m=items[0]
        items=[v for v in items if v['ordinal']>=0]
        assert len(items)==len({v['ordinal'] for v in items})==m['arguments']
        assert all(v['assigned']<=v['present']<=m['method'] for v in items)
        missing=[v for v in items if not v['present']]
        if uid in order:
            o=order[uid]
            assert (o['forward_nominated'],o['forward_all_values'],o['forward_offered'])==(
                m['method'],int(m['method'] and not missing),m['assignment'])
        groups=['all']
        if uid in order:groups.append('independent')
        if m['long']:groups.append('long')
        if m['new']:groups.append('unseen')
        if m['transaction']:groups.append('transaction')
        for group in groups:
            b=counts[group]
            b['calls']+=1
            if not m['method']:
                b['method_absent']+=1
                continue
            b['exact_assignment']+=m['assignment']
            b['arguments']+=len(items)
            b['absent']+=len(missing)
            b['incomplete']+=bool(missing)
            for v in missing:
                f=v['flags']
                why=bucket(f)
                types[group][TYPES[v['kind']]][why]+=1
                b[why]+=1
                for k,flag in BIT.items():
                    if f&flag:b['any_'+k]+=1
                if why=='other_spelling':
                    b['known_output']+=bool(f&(BIT['seen']|BIT['enum']))
                    b['known_pair']+=bool(f&BIT['other_spelling_seen'])
            mask=0
            for k,flag in masks.items():
                mask|=flag
                b['up_to_'+k]+=all(v['flags']&mask for v in missing)
            basic=BIT['literal']|BIT['converted']
            b['observable']+=all(v['flags']&basic for v in missing)
            b['known_spelling']+=all(v['flags']&(basic|BIT['other_spelling_seen']) for v in missing)
            b['public_spelling']+=all(v['flags']&basic or (v['flags']&BIT['other_spelling'] and
                                        v['flags']&(BIT['enum']|BIT['seen'])) for v in missing)
    assert counts['independent']['calls']==len(order)
    for b in counts.values():
        assert sum(b[k] for k in GAPS)==b['absent']
        assert b['calls']==b['method_absent']+b['incomplete']+b['up_to_grid']
    return dict(counts=counts,types=types)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    out=dict(protocol=PLAN,reference=q.sha(REF.read_bytes()),flags=BIT,kinds=list(TYPES),bins=list(GAPS))
    if not verify:
        familiar=seen_values()
    for split in ('dev','test'):
        name='value-origin-'+split
        if verify:
            digest=q.load(RESULT)[split]['manifest']
        else:
            data=derive(split)
            report(split,[dict(zip(HEADER,r,strict=True)) for r in data])
            digest=publish('toolVSS/'+name+'-v1',HEADER,data)
        result=report(split,rows_from(name,digest,HEADER))
        out[split]=dict(result,manifest=digest)
        for k in ('independent','all'):
            print(split,k,result['counts'][k],result['types'][k],flush=True)
    if verify:
        assert q.load(RESULT)==out
    else:
        RESULT.write_text(json.dumps(out,indent=2)+'\n')
