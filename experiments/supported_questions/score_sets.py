"""Reconstruct the two trajectories, then resample dialogue ids across all policy seeds."""
import argparse
from collections import defaultdict
from itertools import groupby
import json

import grade_meaning as prior
from assess_frame import grade,estimates,replayed,FIELDS,STOP,UNKNOWN,WRONG,EXACT
from navigate import SEAL,FIT,FROZEN,binary,SPLITS,SEEDS
from targets import HERE,STORE,c,q,PLAN
from score_actions import HEADER,publish,rows_from

OUT=HERE/'results.json'


def previous(split):
    ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
    digest=q.load(prior.OUTPUT)[split]['manifest']
    changed={}
    if digest:
        for r in rows_from('answer-interpretation-'+split,digest,prior.KEYS):
            if r['arm']==1:
                seq=changed.setdefault((r['dialogue'],r['seed'],r['reverse']),[])
                assert r['position']==len(seq)+1
                seq.append([r[k] for k in FIELDS[-4:]])
    original=[]
    for (uid,records),(other,width,paths) in zip(groupby(ref,key=lambda x:x['dialogue']),replayed(split,ref),strict=True):
        assert uid==other
        opening=next(records)
        kept=[t[:1]+changed.pop((uid,SEEDS[j//2],j%2),t[1:]) for j,t in enumerate(paths)]
        original.append((uid,opening['depth'],opening['new'],width,kept))
    assert not changed
    assert q.sha(binary([(n,ts) for uid,d,new,n,ts in original]))==q.load(FROZEN)[split]['combined']['sha256']
    return original


def export(old,live):
    for (uid,depth,new,n,base),(w,paths) in zip(old,live,strict=True):
        assert w==n
        for j,(before,after) in enumerate(zip(base,paths,strict=True)):
            if before!=after:
                for i,entry in enumerate(after):
                    yield uid,SEEDS[j//2],j%2,i,*entry


def evaluate(split,old,rows,meta):
    diff={}
    for r in rows:
        seq=diff.setdefault((r['dialogue'],r['seed'],r['reverse']),[])
        assert r['position']==len(seq)
        seq.append([r[k] for k in FIELDS[-4:]])
    seen=[]
    scores=defaultdict(list)
    for uid,depth,new,n,base in old:
        paths=[diff.pop((uid,SEEDS[j//2],j%2),t) for j,t in enumerate(base)]
        seen.append((n,paths))
        metrics=defaultdict(list)
        for j in range(len(SEEDS)):
            pair=[v[2*j:2*j+2] for v in (base,paths)]
            for a,b in pair:
                assert a[0]==b[0]
                if all(r[-1].bit_count()<=1 for r in a):
                    assert a==b
            first=[p[0][0] for p in pair]
            assert first[0][0]==first[1][0]
            if split=='soda':
                assert depth==n==0 and all(len(t)==1 and not t[0][3] for v in pair for t in v)
                metrics['contact'].append([r[2]>0 for r in first])
                metrics['immediate'].append([r[2]%4==3 for r in first])
                continue
            forward,reverse=([grade(v[k],depth,n) for v in pair] for k in range(2))
            assert [i[1] for i in forward]==[i[1] for i in reverse]
            exact=[i[1]==EXACT for i in forward]
            robust=[i[0]==r[0]==EXACT for i,r in zip(forward,reverse)]
            metrics['robust'].append(robust)
            for tag,results in (('historical',[i[1] for i in forward]),('original',[i[0] for i in forward]),
                                ('reverse',[i[0] for i in reverse])):
                for k,status in (('exact',EXACT),('wrong',WRONG),('unknown',UNKNOWN),('stop',STOP)):
                    metrics[tag+'_'+k].append([s==status for s in results])
            if new:
                metrics['unseen'].append(robust)
                metrics['unseen_strict'].append(exact)
            if depth>1:
                metrics['prior_exchange'].append(robust)
                metrics['prior_strict'].append(exact)
            if depth>=3:
                metrics['long'].append(robust)
                metrics['long_strict'].append(exact)
                metrics['long_first'].append([bool(r[3]) for r in first])
                metrics['long_first_strict'].append([r[3]==1 for r in first])
                metrics['multiple'].append([ok and min(map(len,v))>=3 for ok,v in zip(robust,pair)])
                metrics['one'].append([ok and min(map(len,v))==2 for ok,v in zip(robust,pair)])
        for k,entries in metrics.items():
            scores[k].append(entries)
    assert not diff and len(seen)==meta['episodes'] and q.sha(binary(seen))==meta['sha256']
    results={k:estimates(v) for k,v in scores.items()}
    if split!='soda':
        assert all(abs(x-y-z)<1e-5 for x,y,z in zip(*(results[k]['mean'] for k in ('long','multiple','one'))))
        for key in ('long','multiple','robust','historical_exact','historical_wrong','original_wrong','reverse_wrong'):
            assert results[key]['mean'][0]==q.load(prior.OUTPUT)[split][key]['combined_vs_original']['mean'][1]
    return results


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    meta=q.load(SEAL)
    assert meta['design']==PLAN and meta['fit']==q.sha(FIT.read_bytes()) and meta['parent']==q.sha(FROZEN.read_bytes())
    out=dict(design=PLAN,seeds=list(SEEDS),sealed=q.sha(SEAL.read_bytes()))
    for split in SPLITS:
        tag='supported-questions-'+split
        old=previous(split)
        if verify:
            digest=q.load(OUT)[split]['manifest']
        else:
            rows=list(export(old,q.load(STORE/(split+'.json'))))
            evaluate(split,old,[dict(zip(FIELDS,r,strict=True)) for r in rows],meta[split])
            digest=publish('toolVSS/'+tag+'-v1',FIELDS,rows)
        result=evaluate(split,old,rows_from(tag,digest,FIELDS),meta[split])
        out[split]=dict(result,manifest=digest)
        for k,v in result.items():
            print(split,k,v['mean'],v['pp'],flush=True)
    if verify:
        assert q.load(OUT)==out
    else:
        OUT.write_text(json.dumps(out,indent=2)+'\n')
