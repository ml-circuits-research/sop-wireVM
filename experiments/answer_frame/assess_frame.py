"""Compare the actual trajectories with both binding views. Retain changed traces losslessly."""
import argparse
from itertools import groupby
from collections import defaultdict
import json

from repeat_scores import estimates,traces,KEYS,COLUMNS,OUT,RESULT
from score_actions import HEADER,publish,rows_from
from replay_frame import q,HERE,BOOK,SEEDS,STORE,SPLITS,SEALED,PLAN,binary

FRAME=HERE/'results.json'
FIELDS=('dialogue','seed','reverse','position','size','choice','kind','sources')
STOP,UNKNOWN,WRONG,EXACT=range(4)


def replayed(split,ref):
    first=rows_from('independent-requests-'+split,q.load(RESULT)[split]['manifest'],KEYS)
    other=rows_from('independent-repeats-'+split,q.load(OUT)[split]['manifest'],COLUMNS)
    records=list(traces(first,other))
    assert q.sha(binary([(n,t) for _,n,t in records]))==q.load(BOOK)[split]['sha256']
    return [(uid,n,[r for i,r in enumerate(t) if i%4<2]) for uid,n,t in records]


def export(original,changed):
    for (uid,n,earlier),(width,now) in zip(original,changed,strict=True):
        assert n==width
        for j,(prior,trace) in enumerate(zip(earlier,now,strict=True)):
            assert prior[:2]==trace[:2]
            if prior!=trace:
                for i,entry in enumerate(trace[2:],2):
                    yield (uid,SEEDS[j//2],j%2,i,*entry)


def grade(path,depth,width):
    consumed=0
    strict=True
    for i,(size,selected,kind,mask) in enumerate(path):
        assert 0<=selected<size and kind in (0,1,6,3,7) and (kind==0)==(selected==0)
        assert 0<=mask<1<<max(depth,1) and consumed&mask==0
        if mask:
            if mask>>width:
                assert mask==consumed+1
            else:
                assert kind==1 and mask.bit_count()<=3
            if kind%4==3:
                assert i==len(path)-1 and mask==1<<(depth-1)
                if kind==7:
                    assert i>0 and path[i-1][2]==6
            else:
                assert kind in (1,6) and i<len(path)-1
            strict &= mask==1<<i
            consumed|=mask
        else:
            assert i==len(path)-1
    if mask:
        assert consumed==(1<<depth)-1 and kind%4==3
        status=EXACT
    else:
        status=STOP if kind==0 else WRONG if kind%4==3 else UNKNOWN
    return status,status if strict else UNKNOWN


def compare(split,ref,original,changes,meta):
    revised={}
    for r in changes:
        key=(r['dialogue'],r['seed'],r['reverse'])
        seq=revised.setdefault(key,[])
        assert r['position']==len(seq)+2
        seq.append([r[k] for k in FIELDS[-4:]])
    raw=[]
    totals=defaultdict(list)
    for (uid,records),(other,width,earlier) in zip(groupby(ref,key=lambda r:r['dialogue']),original,strict=True):
        assert uid==other
        opening=next(records)
        depth=opening['depth']
        metrics=defaultdict(list)
        now=[]
        for j,seed in enumerate(SEEDS):
            pair=earlier[2*j:2*j+2]
            options=[]
            for reverse,trace in enumerate(pair):
                tail=revised.pop((uid,seed,reverse),None)
                changed=trace[:2]+tail if tail else trace
                assert trace[:2]==changed[:2]
                options.append(changed)
                now.append(changed)
            versions=(pair,options)
            first=[g[0][0][2] for g in versions]
            assert first[0]==first[1]
            if split=='soda':
                metrics['contact'].append([k>0 for k in first])
                metrics['operation'].append([k%4==3 for k in first])
                continue
            f,r=([grade(t[k],depth,width) for t in versions] for k in range(2))
            assert [v[1] for v in f]==[v[1] for v in r]
            robust=[a[0]==b[0]==EXACT for a,b in zip(f,r)]
            hist=[v[1]==EXACT for v in f]
            metrics['robust'].append(robust)
            metrics['historical'].append(hist)
            metrics['historical_wrong'].append([v[1]==WRONG for v in f])
            for tag,g in (('original',f),('reverse',r)):
                for name,code in (('wrong',WRONG),('unknown',UNKNOWN),('stopped',STOP),('exact',EXACT)):
                    metrics[tag+'_'+name].append([v[0]==code for v in g])
            if opening['new']:
                metrics['unseen'].append(robust)
            if depth>=3:
                reached=[min(map(len,p))>=3 for p in versions]
                assert reached[0]==reached[1]
                metrics['reached'].append(reached)
                metrics['long'].append(robust)
                metrics['long_historical'].append(hist)
                metrics['multiple'].append([a and b for a,b in zip(robust,reached)])
                metrics['long_wrong'].append([v[0]==WRONG for v in f])
        raw.append((width,now))
        for k,v in metrics.items():
            totals[k].append(v)
    assert not revised and meta['episodes']==len(raw) and q.sha(binary(raw))==meta['sha256']
    report={k:estimates(v) for k,v in totals.items()}
    prev=q.load(OUT)[split]
    for k,m in report.items():
        old=dict(original_wrong='wrong',reverse_wrong='wrong_reverse').get(k,k)
        if old in prev:
            assert [a[0] for a in m['seeds']]==[a[0] for a in prev[old]['seeds']]
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    sealed=q.load(SEALED)
    assert sealed['plan']==PLAN and sealed['parent']==q.sha(BOOK.read_bytes())
    output=dict(plan=PLAN,sealed=q.sha(SEALED.read_bytes()),seeds=list(SEEDS),parent=q.sha(OUT.read_bytes()))
    from independence import c
    for split in SPLITS:
        name='answer-frame-'+split
        ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
        original=replayed(split,ref)
        if not verify:
            raw=list(export(original,q.load(STORE/(split+'.json'))))
            compare(split,ref,original,[dict(zip(FIELDS,x,strict=True)) for x in raw],sealed[split])
            digest=publish('toolVSS/'+name+'-v1',FIELDS,raw) if raw else None
        else:
            digest=q.load(FRAME)[split]['manifest']
        stats=compare(split,ref,original,rows_from(name,digest,FIELDS) if digest else [],sealed[split])
        print(split,{k:(v['mean'],v['pp']) for k,v in stats.items()},flush=True)
        output[split]=dict(stats,manifest=digest)
    if verify:
        assert q.load(FRAME)==output
    else:
        FRAME.write_text(json.dumps(output,indent=2)+'\n')
