"""Build the case-by-case audit of the actual pair shipped by nlu-demo."""
import json
from release_review import site, data, lookup
from metrics import read, save, sha, OUT

release = 'ce85e76758bfaa5d'
cases = OUT.parents[1]/'use_cases/results'


def build():
    metadata=json.loads((site/'build/manifest.mjs').read_text().removeprefix('export default ').strip().rstrip(';'))
    assert metadata['release']==release
    table=lookup(data(cases/'matrix.csv'),'case')
    base=lookup(data(OUT/'base-exposure.csv'),'case')
    wire=lookup([r for r in data(OUT/'review-public.csv') if r['model']=='wireVSS'],'case')
    tool=lookup([r for r in data(OUT/'review-roles.csv') if r['model']=='toolVSS'],'case')
    observed={(r['case'],r['split']):r for r in data(cases/'coverage.csv')}
    roles=read(OUT/'roles-toolVSS.json')
    steps=read(OUT/'test-steps-wireVSS.json')
    assert table.keys()==wire.keys()==tool.keys()==base.keys()
    assert len(observed)==5*len(table)
    archives={}
    for model,check in [('wireVSS',steps),('toolVSS',roles)]:
        entry=metadata['active'][model]
        archive=site/'model-comparison/build'/(entry['name']+'.zip')
        assert sha(archive)==entry['sha256']==check['archive']
        archives[model]=entry['sha256']
    results=[]
    for case,record in table.items():
        w,t,b=wire[case],tool[case],base[case]
        assert t['archive']==archives['toolVSS'] and w['archive']==archives['wireVSS']
        assert record['train']==w['base_requests']==t['base_requests']==b['train']
        assert b['toolVSS']==t['presentations'] and int(t['epochs'])==5
        assert int(t['both'])==int(record['long_train'])==0
        assert all(t[k]==w[k] for k in ('area','observable','question','base_texts','base_worlds'))
        out={k:w[k] for k in ('case','area','question','observable','base_requests','base_texts','base_worlds')}
        out.update(toolVSS_presentations=b['toolVSS'],toolVSS_long=0,
                   wireVSS_presentations=int(b['wireVSS'])+int(w['slots']),wireVSS_long=w['both'],
                   wireVSS_extra=w['slots'],wireVSS_extra_texts=w['distinct_text'])
        for split in ('dev','test','supplement'):
            r=observed[case,split]
            assert record[split]==w[split]==t[split]==r['requests']
            n=int(r['requests'])
            out[split]=n
            out[split+'_long']=int(r['both'])
            for model,row in [('toolVSS',t),('wireVSS',w)]:
                ok=int(row[split+'_ok'])
                assert 0<=ok<=n
                out[split+'_'+model+'_ok']=ok
                out[split+'_'+model+'_pct']=round(ok*100/n,2) if n else ''
        out['no_base']=int(not int(record['train']))
        out['no_eval']=int(not any(out[s] for s in ('dev','test','supplement')))
        results.append(out)
    allrow=results[0]
    assert allrow['case']=='all'
    assert int(allrow['toolVSS_presentations'])==5*904035
    assert allrow['wireVSS_presentations']==4*904035+89893
    assert int(allrow['wireVSS_long'])==62931
    assert allrow['dev_toolVSS_ok']==roles['curve'][roles['selected']-1]
    assert allrow['test_toolVSS_ok']==sum(roles['test']['groups'][k]['candidate'] for k in ('draw','dialog'))
    assert allrow['test_wireVSS_ok']==sum(steps['groups'][k]['success'] for k in ('draw','dialog'))
    save('review-'+release+'.csv',results)
    print(len(results),{k:allrow[k] for k in ('base_requests','test','test_long','test_toolVSS_ok','test_wireVSS_ok')})
    print('Rows without supervision in the base or without evaluation',sum(r['no_base'] for r in results),sum(r['no_eval'] for r in results))


if __name__=='__main__':
    assert __debug__
    build()
