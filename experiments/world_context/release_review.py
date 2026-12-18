"""Review one published pair. Join scored requests and actual exposure by stable case ID."""
import csv,json
from pathlib import Path
from hashlib import sha256
from metrics import OUT,read,save

arms={'wireVSS':'steps','toolVSS':'growth'}
site=Path('../nlu-demo/docs')
expected='0603b0aac9ef98fc'


def data(path):
    with path.open() as f:return list(csv.DictReader(f))


def lookup(rows,key):
    index={r[key]:r for r in rows}
    assert len(index)==len(rows)
    return index


def build():
    manifest=json.loads((site/'build/manifest.mjs').read_text().removeprefix('export default ').strip().rstrip(';'))
    assert manifest['release']==expected
    master=lookup(data(OUT.parents[1]/'use_cases/results/matrix.csv'),'case')
    definitions=lookup(data(OUT.parents[1]/'use_cases/cases.csv'),'id')
    release=[]
    for model,arm in arms.items():
        inputs,=[r for r in read(OUT/f'{arm}-inputs.json') if r['model']==model]
        report=read(OUT/f'test-{arm}-{model}.json')
        entry=manifest['active'][model]
        archive=site/'model-comparison/build'/(entry['name']+'.zip')
        assert sha256(archive.read_bytes()).hexdigest()==entry['sha256']==report['archive']==inputs['best']['archive']
        assert inputs['curve'][-1]['score']==inputs['best']['score']
        review=lookup(data(OUT/('review-growth.csv' if arm=='growth' else 'review.csv')),'case')
        assert master.keys()==review.keys()
        records=data(OUT/f'cases-{arm}-dev.csv')+data(OUT/f'cases-{arm}-test.csv')
        records=[r for r in records if r['model']==model]
        scores={(r['case'],r['split']):r for r in records}
        assert len(scores)==len(records)==3*len(master)
        assert int(scores['all','dev'][arm])==inputs['best']['score']
        assert int(scores['all','test'][arm])==sum(report['groups'][k]['success'] for k in ('draw','dialog'))
        assert int(scores['all','supplement'][arm])==report['groups']['supplement']['success']
        for key,r in review.items():
            a=master[key]
            assert a['train']==r['base_train']
            d=definitions.get(key)
            row=dict(case=key,model=model,continuation=arm,area=r['area'],
                     question=r['question'],observable=d['observable'] if d else key,
                     base_requests=int(a['train']),base_texts=int(a['distinct_train_text']),
                     base_worlds=int(a['distinct_train_world']))
            for k in ('slots','distinct_text','source_sessions','ten_prior','over_100','both','facts_and_nodes','recall_gap'):
                row[k]=int(r[k])
            assert row['both']<=min(row['over_100'],row['ten_prior'])<=row['slots']
            for split in ('dev','test','supplement'):
                v=scores[key,split]
                assert v['requests']==a[split] and v['train']==a['train']
                n,ok=int(v['requests']),int(v[arm])
                assert 0<=ok<=n
                if split in r:
                    assert n==int(r[split]) and ok==int(r[split+'_'+model+'_ok'])
                row[split]=n
                row[split+'_ok']=ok
                row[split+'_pct']=round(100*ok/n,2) if n else ''
            row['release']=expected
            row['archive']=entry['sha256']
            release.append(row)
    release.sort(key=lambda r:list(master).index(r['case']))
    save('review-public.csv',release)
    print('Release',expected,'rows',len(release))
    for r in release:
        if r['case'] in ('all','joint','correct-pronoun','ambiguous','two-reports'):
            print(*(r[k] for k in ('case','model','slots','both','dev','dev_ok','test','test_ok')))


if __name__=='__main__':build()
