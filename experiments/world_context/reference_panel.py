"""Summarize the same 540 development sessions in short and busy boards."""
from collections import Counter,defaultdict
import json,sys
import numpy as np
from metrics import ROOT,OUT,sha,save,read

directory=ROOT/'referents'
parts=8


def panel():
    source=sha(ROOT/'dev.jsonl')
    seen=set();groups={};depths=[];errors=Counter()
    stamps={}
    for k in range(parts):
        path=directory/f'dev-{k}-{parts}.json'
        spec=read(path)
        stamps[path.name]=sha(path)
        assert spec['digest']==source
        for r in spec['rows']:
            i=r['i']
            assert i%parts==k and i not in groups
            groups[i]=r
            assert r['hashes'][0] not in seen and len(r['ids'])==len(set(r['ids']))
            seen.add(r['hashes'][0])
            depths.append(r['depth'])
            errors.update(r['errors'])
    assert set(groups)==set(range(540)) and min(depths)>100
    for i,r in groups.items():assert len(r['ids'])>=10
    stats=dict(dev=source,inputs=stamps,sessions=len(groups),turns=sum(len(r['hashes'])-1 for r in groups.values()),
        setup=sum(len(r['ids']) for r in groups.values()),duplicates=errors['Duplicate name'],
        min_wires=min(depths),max_wires=max(depths))
    return groups,stats


def load(groups,stats,model,arm):
    if arm=='roles':
        archive=read(ROOT.parent/'role-observations/twice-731'/('roles-twice-'+model)/'selected.json')['archive']
    else:
        archive=read(ROOT/'runs'/model/arm/'5/training.json')['archive']
    stats['models'][model+'/'+arm]=archive
    rows={}
    for k in range(parts):
        report=read(directory/f'dev-{k}-{parts}.json.{model}-{arm}')
        assert report['digest']==stats['dev'] and report['archive']==archive
        assert report['mode']==model and report['arm']==arm
        for row in report['rows']:
            i=row['i']
            assert i in groups and i%parts==k and len(groups[i]['hashes'])==len(row['long'])+1
            assert row['long'][0]['wires']==groups[i]['depth']
            for a,b in zip(row['short'],row['long'],strict=True):
                assert a['turn']==b['turn'] and a['operation']==b['operation'] and a['setup']==b['setup']
                assert a['expectedWires']<=100<b['expectedWires']
                key=(row['source'],row['session'],a['turn'])
                assert key not in rows
                rows[key]=dict(short=a,long=b)
    assert len(rows)==stats['turns']==2429
    assert not any(u['short']['setup'] for u in rows.values())
    assert sum(u['short']['operation']=='tool.draw-select' for u in rows.values())==269
    return rows


def compare(results,model,domain,left,right):
    assert left.keys()==right.keys()
    groups=defaultdict(list)
    for key,a in left.items():
        b=right[key]
        assert a['operation']==b['operation'] and a['setup']==b['setup']
        if a['setup']:continue
        area='drawing' if a['operation'].startswith('tool.draw-') else 'dialogue'
        for name in ('all',area,key[0],a['operation']):groups[name].append((key[:2],a,b))
    for name,pairs in sorted(groups.items()):
        for mode in ('own','restored'):
            sessions=defaultdict(list)
            for key,a,b in pairs:sessions[key].append((a[mode],b[mode]))
            totals=np.array([(len(rows),sum(x for x,y in rows),sum(y for x,y in rows)) for rows in sessions.values()])
            n,base,new=totals.sum(0)
            gained=sum(not a[mode] and b[mode] for _,a,b in pairs)
            lost=sum(a[mode] and not b[mode] for _,a,b in pairs)
            assert gained-lost==new-base
            # Cluster by whole source session and use a fixed, paired draw.
            rng=np.random.default_rng(731)
            bounds=[]
            for _ in range(20):
                x=rng.integers(len(totals),size=(500,len(totals)))
                size,l,r=totals[x].sum(1).T
                bounds.extend((r-l)*100/size)
            low,high=np.quantile(bounds,[.025,.975])
            row=dict(model=model,comparison=domain,group=name,state=mode,requests=n,base=base,candidate=new,
                base_pct=round(100*base/n,2),candidate_pct=round(100*new/n,2),wins=gained,losses=lost,
                ci_low=round(low,2),ci_high=round(high,2),sessions=len(sessions),
                complete_base=sum(all(x for x,y in rows) for rows in sessions.values()),
                complete_candidate=sum(all(y for x,y in rows) for rows in sessions.values()))
            results.append(row)
            if name=='all':print(model,domain,mode,n,base,new,gained,lost)


def main():
    experiments='--referents' in sys.argv
    returns='--returns' in sys.argv
    roles='--roles' in sys.argv
    assert sum((roles,returns,experiments))<=1
    groups,stats=panel()
    results=[]
    stats['models']={}
    for model in ('toolVSS','wireVSS'):
        control=load(groups,stats,model,'short-returns' if returns else 'steps')
        def subset(d,k):return {u:row[k] for u,row in d.items()}
        if returns:
            trial=load(groups,stats,model,'mixed-returns')
            for size in ('short','long'):
                compare(results,model,'returns-'+size,subset(control,size),subset(trial,size))
            continue
        public=control if model=='wireVSS' else load(groups,stats,model,'growth')
        compare(results,model,'public-short-to-long',subset(public,'short'),subset(public,'long'))
        if roles:
            trial=load(groups,stats,model,'roles')
            for size in ('short','long'):
                compare(results,model,'public-to-roles-'+size,subset(public,size),subset(trial,size))
        if experiments:
            trial=load(groups,stats,model,'referents')
            for size in ('short','long'):
                compare(results,model,'steps-to-referents-'+size,subset(control,size),subset(trial,size))
    name='panel-roles' if roles else 'panel-returns' if returns else 'panel-referents' if experiments else 'panel-public'
    save(name+'.csv',results)
    (OUT/(name+'.json')).write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':main()
