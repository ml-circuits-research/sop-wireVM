"""Contrast the learned substitutions, typed sources alone and identical original trajectories."""
import argparse
from collections import defaultdict
from itertools import groupby
import json

from assess_frame import replayed,grade,estimates,EXACT,STOP,UNKNOWN,WRONG,FIELDS
from score_actions import publish,rows_from,HEADER
from interpret_run import HERE,STORE,c,q,SEEDS,ARM,FROZEN,FIT,PLAN,BOOK,SPLITS,binary

OUTPUT=HERE/'results.json'
KEYS=('arm',*FIELDS)
PAIRINGS={'combined_vs_original':(0,2),'typed_vs_original':(0,1),'combined_vs_typed':(1,2)}


def export(original,raw):
    for j,arm in enumerate(ARM):
        for (uid,n,base),(width,paths) in zip(original,raw[arm],strict=True):
            assert n==width
            for i,(before,after) in enumerate(zip(base,paths,strict=True)):
                assert before[0]==after[0]
                if before!=after:
                    for pos,row in enumerate(after[1:],1):
                        yield (j,uid,SEEDS[i//2],i%2,pos,*row)


def grade_all(split,ref,original,changes,meta):
    suffix={}
    for r in changes:
        k=(r['arm'],r['dialogue'],r['seed'],r['reverse'])
        seq=suffix.setdefault(k,[])
        assert r['position']==len(seq)+1
        seq.append([r[k] for k in FIELDS[-4:]])
    raw=[[],[]]
    series=defaultdict(list)
    changes_by_outcome=defaultdict(lambda:[[0]*4 for _ in range(4)])
    for (uid,it),(other,n,base) in zip(groupby(ref,key=lambda x:x['dialogue']),original,strict=True):
        assert uid==other
        item=next(it)
        depth=item['depth']
        metrics=defaultdict(list)
        tracks=[[],[]]
        for j,seed in enumerate(SEEDS):
            old=base[2*j:2*j+2]
            variants=[old]
            for arm in range(2):
                revised=[]
                for reverse,trace in enumerate(old):
                    new=suffix.pop((arm,uid,seed,reverse),None)
                    path=trace[:1]+new if new else trace
                    assert path[0]==trace[0]
                    tracks[arm].append(path)
                    revised.append(path)
                variants.append(revised)
            first=[p[0][0][2] for p in variants]
            if split=='soda':
                metrics['contact'].append([v>0 for v in first])
                metrics['operation'].append([v%4==3 for v in first])
                continue
            f,b=([grade(p[k],depth,n) for p in variants] for k in range(2))
            assert [x[1] for x in f]==[x[1] for x in b]
            robust=[x[0]==y[0]==EXACT for x,y in zip(f,b)]
            hist=[x[1]==EXACT for x in f]
            metrics['robust'].append(robust)
            for tag,outcomes in [('historical',[a[1] for a in f]),('original',[a[0] for a in f]),
                                 ('reverse',[a[0] for a in b])]:
                changes_by_outcome[tag][outcomes[0]][outcomes[2]]+=1
                for k,code in [('wrong',WRONG),('unknown',UNKNOWN),('stopped',STOP),('exact',EXACT)]:
                    metrics[tag+'_'+k].append([s==code for s in outcomes])
            if item['new']:
                metrics['unseen'].append(robust)
                metrics['unseen_strict'].append(hist)
            if depth>1:
                metrics['intervention_historical'].append(hist)
                metrics['intervention_robust'].append(robust)
            if depth>=3:
                metrics['long'].append(robust)
                metrics['long_historical'].append(hist)
                metrics['multiple'].append([ok and min(map(len,p))>=3 for ok,p in zip(robust,variants)])
        for i,group in enumerate(tracks):
            raw[i].append((n,group))
        for k,seq in metrics.items():
            series[k].append(seq)
    assert not suffix
    for arm,actual in zip(ARM,raw):
        assert len(actual)==meta[arm]['episodes'] and q.sha(binary(actual))==meta[arm]['sha256']
    report={}
    for k,values in series.items():
        stats={}
        for name,(i,j) in PAIRINGS.items():
            pairs=[[[row[i],row[j]] for row in clicks] for clicks in values]
            stats[name]=estimates(pairs)
        report[k]=stats
    if changes_by_outcome:
        order=['stopped','unknown','wrong','exact']
        for tag,changes in changes_by_outcome.items():
            for j,key in enumerate(order):
                before=sum(changes[j])/len(SEEDS)
                after=sum(row[j] for row in changes)/len(SEEDS)
                assert [before,after]==report[tag+'_'+key]['combined_vs_original']['mean']
        report['transitions']=dict(order=order,combined_vs_original=dict(changes_by_outcome))
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    meta=q.load(FROZEN)
    assert meta['parent']==q.sha(BOOK.read_bytes()) and meta['fit']==q.sha(FIT.read_bytes()) and meta['design']==PLAN
    out=dict(design=PLAN,sealed=q.sha(FROZEN.read_bytes()),seeds=list(SEEDS))
    for split in SPLITS:
        name='answer-interpretation-'+split
        ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
        base=replayed(split,ref)
        if verify:
            digest=q.load(OUTPUT)[split]['manifest']
        else:
            data=list(export(base,{a:q.load(STORE/(a+'-'+split+'.json')) for a in ARM}))
            grade_all(split,ref,base,[dict(zip(KEYS,r,strict=True)) for r in data],meta[split])
            digest=publish('toolVSS/'+name+'-v1',KEYS,data) if data else None
        result=grade_all(split,ref,base,rows_from(name,digest,KEYS) if digest else [],meta[split])
        out[split]=dict(result,manifest=digest)
        for k,v in result.items():
            if k in ('contact','operation','historical_exact','historical_wrong','robust','intervention_historical',
                     'multiple','long','original_wrong','reverse_wrong'):
                print(split,k,v['combined_vs_original']['mean'],v['combined_vs_original']['pp'],v['combined_vs_typed']['mean'],flush=True)
    if verify:
        assert q.load(OUTPUT)==out
    else:
        OUTPUT.write_text(json.dumps(out,indent=2)+'\n')
