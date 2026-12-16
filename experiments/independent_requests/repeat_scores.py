"""Score each paired seed separately and resample dialogue identities across all five."""
import argparse
from collections import defaultdict
from itertools import groupby
import json
import numpy as np

from repeat_live import BOOK,SEEDS,binary,DESIGN,REPEAT
from assess_paths import audit,KEYS,HEADER,HERE,SPLITS,STORE,c,q,rows_from,publish,EXACT,WRONG,RESULT

OUT = HERE/'replication.json'
COLUMNS = ('dialogue','width','seed','position')+tuple(
    a+'_'+k for a in ('base','base_reverse','augmented','augmented_reverse')
    for k in ('size','choice','kind','sources'))


def export(paths,ref):
    for (uid,_),(n,traces) in zip(groupby(ref,key=lambda r:r['dialogue']),paths,strict=True):
        for z,seed in enumerate(SEEDS[1:],1):
            batch=traces[4*z:4*z+4]
            for i in range(max(map(len,batch))):
                yield uid,n,seed,i,*(x for t in batch for x in (t[i] if i<len(t) else [-1]*4))


def traces(first,other):
    for (uid,it),(tag,batch) in zip(groupby(first,key=lambda x:x['dialogue']),
                                    groupby(other,key=lambda x:x['dialogue']),strict=True):
        assert uid==tag
        rows=list(it)
        n=rows[0]['width']
        paths=[[] for _ in range(4)]
        for x in rows:
            paths[x['policy']*2+x['reverse']].append([x[k] for k in KEYS[-4:]])
        for j,(seed,samples) in enumerate(groupby(batch,key=lambda x:x['seed']),1):
            assert seed==SEEDS[j]
            group=[[] for _ in range(4)]
            for i,r in enumerate(samples):
                assert r['position']==i and r['width']==n
                events=[r[k] for k in COLUMNS[4:]]
                for k in range(4):
                    entry=events[4*k:4*k+4]
                    if entry[0]==-1:
                        assert entry==[-1]*4
                    else:
                        assert len(group[k])==i
                        group[k].append(entry)
            paths.extend(group)
        assert len(paths)==4*len(SEEDS)
        yield uid,n,paths


def estimates(values):
    x=np.array(values,dtype=int)
    assert x.shape==(len(x),len(SEEDS),2)
    diff=(x[:,:,1]-x[:,:,0]).sum(1)
    d,n=np.unique(diff,return_counts=True)
    samples=np.random.default_rng(731).multinomial(len(diff),n/len(diff),size=10000)@d
    low,high=np.percentile(samples,[2.5,97.5])
    return dict(dialogues=len(x),seeds=x.sum(0).tolist(),mean=x.sum(0).mean(0).tolist(),
                pp=[round(float(t)*100/len(x)/len(SEEDS),4) for t in (diff.sum(),low,high)])


def stopped_first(a,b):
    for x,y in zip(a,b):
        if x!=y:
            return x[2]==0
    raise AssertionError('equal trace cannot have different outcome')


def rate(split,obs,ref,meta):
    total=defaultdict(list)
    raw=[]
    for (uid,n,paths),(tag,seq) in zip(obs,groupby(ref,key=lambda x:x['dialogue']),strict=True):
        assert uid==tag
        raw.append((n,paths))
        previous=list(seq)
        opening=previous[0]
        metrics=defaultdict(list)
        for j,seed in enumerate(SEEDS):
            rows=paths[j*4:j*4+4]
            scored=[audit(t,previous,n,j==0 and k<2) for k,t in enumerate(rows)]
            fwd,rev=scored[::2],scored[1::2]
            for k in (0,2):
                assert rows[k][0]==rows[k+1][0] and scored[k]['strict']==scored[k+1]['strict']
                if not scored[k]['combined']:
                    assert rows[k]==rows[k+1]
            if split=='soda':
                metrics['contact'].append([v['opening']>0 for v in fwd])
                metrics['operation'].append([v['opening']%4==3 for v in fwd])
                continue
            wins=[x['result']==EXACT and y['result']==EXACT for x,y in zip(fwd,rev)]
            exact=[x['strict']==EXACT for x in fwd]
            metrics['robust'].append(wins)
            metrics['historical'].append(exact)
            metrics['historical_wrong'].append([x['strict']==WRONG for x in fwd])
            metrics['wrong'].append([x['result']==WRONG for x in fwd])
            metrics['wrong_reverse'].append([x['result']==WRONG for x in rev])
            if opening['new']:
                metrics['unseen'].append(wins)
            if opening['depth']>=3:
                metrics['long'].append(wins)
                metrics['long_historical'].append(exact)
                multiple=[ok and min(len(rows[k]),len(rows[k+1]))>=3 for k,ok in zip((0,2),wins)]
                metrics['multiple'].append(multiple)
                metrics['single'].append([ok and not more for ok,more in zip(wins,multiple)])
                gains=[a and not b for a,b in zip(wins,wins[::-1])]
                metrics['exclusive'].append(gains)
                via=[]
                for k,win in enumerate(gains):
                    if not win:
                        via.append(False)
                        continue
                    loser=1-k
                    order=int(fwd[loser]['result']==EXACT)
                    via.append(stopped_first(rows[2*loser+order],rows[2*k+order]))
                metrics['replaced_stop'].append(via)
        for k,vs in metrics.items():
            total[k].append(vs)
    assert meta['episodes']==len(raw) and meta['sha256']==q.sha(binary(raw))
    stats={k:estimates(v) for k,v in total.items()}
    first=q.load(RESULT)[split]
    for k,m in stats.items():
        old=dict(contact='opening_contact',operation='opening_operation',wrong='original_wrong',
                 wrong_reverse='reverse_wrong').get(k,k)
        if old in first:
            assert m['seeds'][0]==first[old]['totals']
    return stats


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    meta=q.load(BOOK)
    assert meta['design']==DESIGN and meta['fit']==q.sha(REPEAT.read_bytes()) and meta['seeds']==list(SEEDS)
    record=dict(design=DESIGN,sealed=q.sha(BOOK.read_bytes()),seeds=list(SEEDS),first=q.sha(RESULT.read_bytes()))
    for split in SPLITS:
        name='independent-repeats-'+split
        old=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
        first=rows_from('independent-requests-'+split,q.load(RESULT)[split]['manifest'],KEYS)
        if verify:
            digest=q.load(OUT)[split]['manifest']
        else:
            raw=list(export(q.load(STORE/('repeated-'+split+'.json')),old))
            rate(split,traces(first,[dict(zip(COLUMNS,r,strict=True)) for r in raw]),old,meta[split])
            digest=publish('toolVSS/'+name+'-v1',COLUMNS,raw)
        results=rate(split,traces(first,rows_from(name,digest,COLUMNS)),old,meta[split])
        record[split]=dict(results,manifest=digest)
        print(split,{k:(v['mean'],v['pp']) for k,v in results.items()},flush=True)
    if verify:
        assert q.load(OUT)==record
    else:
        OUT.write_text(json.dumps(record,indent=2)+'\n')
