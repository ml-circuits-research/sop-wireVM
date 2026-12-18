"""Summarize the same request IDs for every arm, after verifying hashes and scope."""
from collections import Counter,defaultdict
from hashlib import sha256
import csv,json,os,sys
from pathlib import Path

ROOT=Path(os.environ['WORKDIR'])
OUT=Path(__file__).with_name('results')
MODES=('toolVSS','wireVSS')
ARMS=('original','history','combined','compound','retained')
read=lambda file:json.loads(file.read_bytes())
sha=lambda file:sha256(file.read_bytes()).hexdigest()


def save(filename,records):
    with (OUT/filename).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def results(mode,arm,inputs):
    folder=ROOT/'runs'/mode/arm/'5'
    if arm in ('compound','retained','steps'):
        pages=[read(folder/f'shard-{k}.json') for k in range(6)]
        for k,p in enumerate(pages):
            assert p['shard']==k and p['size']==6
            assert all(t['id']%6==k for t in p['rows'])
        parts=[r for p in pages for r in p['parts']]
        if arm=='compound':
            # The original sharded audit predates argument logging.
            # Require an identical replay for every field it did record.
            full=read(ROOT/f'parts-{mode}-{arm}.json')
            assert len(full)==len(parts)
            for before in parts:
                after=full[before['id']]
                assert all(after[k]==v for k,v in before.items())
            parts=full
    else:
        pages=[read(ROOT/('release-'+mode+'.json') if arm=='released' else folder/'probes.json')]
        parts=read(ROOT/f'parts-{mode}-{arm}.json')
    archive=pages[0]['archive']
    for p in pages:assert (p['model'],p['arm'],p['archive'],p['inputs'])==(mode,arm,archive,inputs)
    rows=[r for p in pages for r in p['rows']]
    data={(r['area'],r['slice'],r['id']):r for r in rows}
    assert len(data)==len(rows)==1013 and len(parts)==53
    assert sorted(r['id'] for r in parts)==list(range(53))
    for r in parts:
        k=data['multipart',r['category'],r['id']]
        assert k['ok']==(r['strict'] and r['answer']) and k['strict']==r['strict'] and k['answer']==r['answer']
        assert not r['boundPrefix'] or r['prefix']
        k.update(prefix=r['prefix'],bound=r['boundPrefix'])
    return archive,data,sorted(parts,key=lambda r:r["id"])


def run(steps=False):
    OUT.mkdir(exist_ok=True)
    inputs=[sha(ROOT/name) for name in ('panel.json','multi-dev.json')]
    seen={k:set(read(ROOT/(k+'-seen.json'))) for k in ('recall','edit')}
    versions=read(ROOT/'runs/completed.json')+read(ROOT/'runs/compound.json')+read(ROOT/'runs/retained.json')
    assert len(versions)==10
    arms=ARMS
    if steps:
        arms=(*ARMS,'steps')
        versions+=read(ROOT/'runs/steps.json')
    dev=[]; probes=[];multi=[];double=[]
    for mode in MODES:
        group=[v for v in versions if v['model']==mode]
        assert [r['arm'] for r in group]==list(arms)
        control=None;orders=set()
        for arm in (*arms,'released'):
            archive,data,parts=results(mode,arm,inputs)
            for row in parts:
                if row['category']!='two-questions':continue
                expected=row['expected'].splitlines()
                shown=row['visible'].splitlines()
                assert len(expected)==len(set(expected))==2
                double.append(dict(model=mode,arm=arm,session=row['session'],question=row['query'],
                     expected=' / '.join(expected),displayed=' / '.join(shown),error=row['error'] or '',
                     exact=row['strict'] and row['answer'],same_lines_unordered=Counter(expected)==Counter(shown),
                     repeated=len(shown)>1 and len(set(shown))==1,
                     lookups=' / '.join(a.get('subject','')+' '+a.get('field','') for op,a in
                         zip(row['actual'],row['actualArgs'],strict=True) if op=='tool.frame-lookup')))
            if arm!='released':
                trial=next(v for v in group if v['arm']==arm)
                folder=ROOT/'runs'/mode/arm/'5'
                train=read(folder/'training.json')
                stats=read(folder/'development.json')
                assert train['archive']==stats['archive']==sha(folder/'model.zip')==archive
                assert train['updates']-train['initial_steps']==352 and train['turns']==89893
                orders.add((train['order'],train['initial'],train['initial_steps']))
                counts=stats['groups']
                assert counts['all']['success']==trial['curve'][-1]['score']
                assert trial['best']['score']==max(t['score'] for t in trial['curve'])
                dev.append(dict(model=mode,arm=arm,epoch=5,selected=trial['best']['epoch'],
                                parent_score=trial['curve'][0]['score'],
                                **{key:counts[key]['success'] for key in ('draw','dialog','supplement','all')},
                                archive=archive,order=train['order']))
            if control is None:control=data
            assert data.keys()==control.keys()
            by=defaultdict(list)
            for k,t in data.items():
                by[t['area']+'/'+t['slice']].append(k)
                if t['area']=='multipart':by['multipart/all'].append(k)
                else:
                    condition='seen' if t['id'] in seen[t['area']] else 'unseen'
                    by[t['area']+'/'+t['slice']+'/'+condition].append(k)
            for area,ids in sorted(by.items()):
                items=[data[k] for k in ids]
                probes.append(dict(model=mode,arm=arm,area=area,correct=sum(t['ok'] for t in items),
                    total=len(items),refusals=sum(bool(t['issue']) for t in items),
                    gains_vs_original=sum(data[k]['ok'] and not control[k]['ok'] for k in ids),
                    losses_vs_original=sum(control[k]['ok'] and not data[k]['ok'] for k in ids),archive=archive))
                if area=='multipart/all':
                    multi.append(dict(model=mode,arm=arm,total=len(items),**{
                        k:sum(t[k] for t in items) for k in ('strict','answer','ok','prefix','bound')}))
        assert len(orders)==1
    assert len(double)==12*len(MODES)*(len(arms)+1)
    save('double-questions.csv',double)
    save('development.csv',dev);save('probes.csv',probes);save('multipart.csv',multi)
    (OUT/'inputs.json').write_text(json.dumps(dict(inputs=inputs,measurements=versions),indent=2)+'\n')
    for row in dev:print(row['model'],row['arm'],row['all'],row['selected'])

if __name__=='__main__':run('--steps' in sys.argv)
