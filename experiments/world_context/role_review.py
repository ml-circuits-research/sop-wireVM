"""One row per use case per role model, from the exact weighted training order and paired predictions."""
from collections import Counter,defaultdict
import csv,json
from hashlib import sha256
import numpy as np
from metrics import ROOT,OUT,read,sha,save,MODES
from outcomes import CAT,reference_index,workbook,index_cases,classify,tag_prior,markers,source
from role_data import schedule

folder=ROOT.parent/'role-observations'
def selected(mode):return folder/'twice-731'/('roles-twice-'+mode)

def coverage(public=False):
    info,menu=source('typed')
    with (CAT/'cases.csv').open() as f:rules=index_cases(csv.DictReader(f))
    names=[row['id'] for row in menu['public']]
    with np.load(folder/'training-input/wire.npz') as data:
        raw={k:data[k] for k in ('module','dev','weights','source_lens')}
    counts={}
    for mode in MODES:
        path=selected(mode)
        n=read(path/'selected.json')['selected']
        if public and mode=='wireVSS':
            path=ROOT.parent/'seed-731'/'twice-wireVSS'
            parent=read(path/'selected.json')
            trial,=[r for r in read(OUT/'steps-inputs.json') if r['model']==mode]
            assert parent['selected']==trial['curve'][0]['epoch']==4
            assert parent['archive']==trial['curve'][0]['archive']
            n=parent['selected']
        index=np.zeros(len(raw['dev']),dtype=int)
        for i in range(n):
            order=np.concatenate(schedule(raw,False,i)).astype('<i4')
            stamp=read(path/str(i+1)/'training.json')
            assert sha256(order.tobytes()).hexdigest()==stamp['order']
            assert len(order)==stamp['turns']==904035
            index+=np.bincount(order,minlength=len(index))
        assert np.array_equal(index>0,~raw['dev'].astype(bool))
        counts[mode]=index
    totals=defaultdict(Counter)
    i=0
    for part,row in workbook(ROOT.parent/'coverage',info,()):
        if part not in ('train','dev'):break
        assert raw['dev'][i]==(part=='dev')
        i+=1
        if part=='dev':continue
        src,sid,turn,clock,n,_,targets,_,_,text,q,gap,claims,nodes,context=row
        if clock==len(context):
            session=src,sid
            prior=[]
        tag_prior(prior,context)
        assert (src,sid)==session and len(prior)==clock
        ops=tuple(menu['ops'][v[1]][5:] for v in targets)
        args=[{k:names[j] if 0<=j<len(names) else j for k,j in zip(menu['slots'][v[1]],v[2:])} for v in targets]
        flags=markers(ops,args,prior,clock,n,q,claims,nodes)
        labels=classify(flags,rules)|set(ops)|{f for f in flags if f.startswith('@')}|{'all'}
        for tag in labels:
            record=totals[tag]
            record['rows']+=1
            for mode,index in counts.items():
                record[mode]+=int(index[i-1])
    assert i==len(raw['dev'])
    with (CAT/'results/matrix.csv').open() as f:matrix=list(csv.DictReader(f))
    assert set(totals).issubset(r['case'] for r in matrix)
    for r in matrix:assert totals[r['case']]['rows']==int(r['train']),r['case']
    print('Presentations',totals['all'])
    if public:
        for r in matrix:assert not int(r['long_train'])
        save('base-exposure.csv',[dict(case=r['case'],train=r['train'],
            **{mode:totals[r['case']][mode] for mode in MODES}) for r in matrix])
    else:
        (ROOT/'roles-coverage.json').write_text(json.dumps(totals))


def build():
    trained=read(ROOT/'roles-coverage.json')
    with (CAT/'results/coverage.csv').open() as f:stats={r['case']:r for r in csv.DictReader(f) if r['split']=='train'}
    with (OUT/'review-public.csv').open() as f:records=list(csv.DictReader(f))
    results={}
    for row in records:
        case,mode=row['case'],row['model']
        info=read(OUT/f'roles-{mode}.json')
        data=stats[case]
        assert int(data['requests'])==int(row['base_requests'])==trained[case].get('rows',0)
        output={k:row[k] for k in ('case','model','area','question','observable','base_requests','base_texts','base_worlds')}
        output.update(epochs=info['selected'],presentations=trained[case].get(mode,0),archive=info['archive'])
        for k in ('source_sessions','previous_10','world_over_100','both'):output[k]=data[k]
        results[mode,case]=output
    for split,parts in [('dev',['dev']),('test',['test','supplement'])]:
        index=reference_index(parts)
        for mode in MODES:
            root=selected(mode)
            info=read(OUT/f'roles-{mode}.json')
            path=root/str(info['selected'])/'development.jsonl' if split=='dev' else root/'selected-test.jsonl'
            assert sha(path)==info[split]['traces'][-1]
            seen=set()
            total=Counter()
            correct=Counter()
            for line in path.open():
                row=json.loads(line)
                if row.get('domain')=='paired':continue
                key=row['source'],row['session'],row['turn']
                part,_,labels=index[key]
                assert key not in seen
                seen.add(key)
                for case in labels:
                    total[case,part]+=1
                    correct[case,part]+=int(row['ok'])
            assert seen==index.keys()
            for row in records:
                if row['model']!=mode:continue
                case=row['case']
                output=results[mode,case]
                for part in parts:
                    n,ok=total[case,part],correct[case,part]
                    assert n==int(row[part])
                    output[part]=n
                    output[part+'_ok']=ok
                    output[part+'_pct']=round(100*ok/n,2) if n else ''
                    output[part+'_before_ok']=row[part+'_ok']
    save('review-roles.csv',list(results.values()))


if __name__=='__main__':
    import sys
    assert __debug__
    if sys.argv[1:]==['--counts']:coverage()
    elif sys.argv[1:]==['--public-counts']:coverage(public=True)
    else:build()
