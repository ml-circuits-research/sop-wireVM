"""Estimate smoothed feature likelihoods from checked speech actions and v2 controls."""
import csv,gzip,hashlib,io,json
from collections import Counter,defaultdict
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from itertools import groupby
import numpy as np
import examples as e
from wirevm import parse,serialize
from wirevm.tools import chat,toolvss,dialogue,routing
from wirevm.corpus import multiline
from archive import records,fixtures
from experiments.e37_planning.export import publish

ROOT,WORK=e.ROOT,e.WORK
DEP=['schemas/tools/chat.sop',*['worlds/dialogue/'+k for k in ('session.csv','viewpoint.csv','persona.csv','limits.csv',
     'constraints.csv','english-verbs.zip')]]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(policy,path):
    buf=io.BytesIO()
    np.savez_compressed(buf,**policy)
    with ZipFile('models/toolVSS-e48.zip') as z:
        manifest=json.loads(z.read('manifest.json'))
        data={n:z.read(n) for n in manifest['sha256']}
        assert all(digest(v)==manifest['sha256'][k] for k,v in data.items())
    data.update({'bank.csv':e.BANK.read_bytes(),'acts.npz':buf.getvalue()})
    manifest.update(format=3,sha256={k:digest(v) for k,v in data.items()})
    manifest['dependencies'].update({k:digest(Path(k).read_bytes()) for k in DEP})
    data['manifest.json']=json.dumps(manifest,sort_keys=True).encode()
    with ZipFile(path,'w') as z:
        for name,b in data.items():
            z.writestr(ZipInfo(name),b,compress_type=ZIP_DEFLATED)


def archive_examples(name):
    source='toolVSS/'+name+'-e56-v1'
    path=Path('../sop-llm-dataset/dataset')/source
    if not (path/'manifest.csv.gz').exists():
        rows=list(csv.reader(gzip.open(WORK/(name+'.csv.gz'),'rt')))
        assert rows[0]==e.HEADER
        publish(source,e.HEADER,rows[1:])
    raw=gzip.decompress((path/'manifest.csv.gz').read_bytes())
    assert raw==(Path('dataset')/source/'manifest.csv').read_bytes()
    for part in csv.DictReader(io.StringIO(raw.decode())):
        data=gzip.decompress((path/part['part']).read_bytes())
        assert digest(data)==part['sha256_uncompressed']
        assert data.count(b'\n')==int(part['records'])+1<=1000
        yield from csv.DictReader(io.StringIO(data.decode()))


def sample():
    from experiments.e56_policy.archived import ReplayVM
    kb=e.bot.kb
    for name in ('social','persona'):
        for r in archive_examples(name):
            vm=toolvss.begin(kb,multiline(r['input']),0,machine=ReplayVM)
            for call in parse(multiline(r['calls'])):
                vm.step(vm.call(call.type,**dict(call.refs())))
            assert vm.halted
            check=e.example(vm,[r['source'],r['id'],r['turn']],r['act'],r['previous'],multiline(r['input']))
            assert check==[r[k] for k in e.HEADER]
            assert vm.wmem[vm.trace[1].get('source')].get('group')==r['act']
            yield name,r['act'],routing.evidence(vm,r['previous'])
    last=None
    for row in records('memory'):
        if row['session']!=last:
            last=row['session']
            history={}
        t=multiline(row['syntax'])
        vm=toolvss.begin(kb,t,int(row['turn']),history,machine=ReplayVM)
        if row['task']=='note':
            keys=chat.take(vm,'listen',next(iter(vm.wmem)))
            chat.perform(vm,'ack',next(k for k in keys if vm.wmem[k].get('group')=='ack'))
            yield 'memory','ack',routing.evidence(vm)
            dialogue.commit(vm,history)
        elif row['task']=='question':
            chat.recall(vm)
            ready=next(w for w in vm.wmem.values() if w.type=='dialog.ready')
            assert kb['certified'][ready.get('text')]['output']==row['response']
            yield 'memory','@consult',routing.evidence(vm)
    data,queries,_=fixtures()
    for r in records('catalog'):
        attached=toolvss.attach(data,[v.split('/') for v in r['visible_fields'].split()])
        vm=toolvss.begin(kb,queries[r['prompt']],entries=attached,machine=ReplayVM)
        yield 'catalog','@inspect',routing.evidence(vm)
    for row in records('reason'):
        t=multiline(row['input'])
        vm=toolvss.begin(kb,t,machine=ReplayVM)
        yield 'reason','@infer',routing.evidence(vm)
    for row in records('social'):
        if row['family'].startswith('mood-'):
            act={'negative':'support','confirm':'ack'}.get(row['target'],row['target'])
            vm=toolvss.begin(kb,multiline(row['input']),machine=ReplayVM)
            yield 'mood',act,routing.evidence(vm)


def fit(out):
    e.setup()
    labels=Counter()
    origins=Counter()
    counts=defaultdict(Counter)
    context=defaultdict(Counter)
    for src,act,(features,key) in sample():
        origins[src]+=1
        labels[act]+=1
        if key>=0:
            context[key][act]+=1
        for f in features:
            counts[f][act]+=1
        if sum(labels.values())%10000==0:
            print(sum(labels.values()),flush=True)
    names=sorted(labels)
    vocab=sorted(k for k,v in counts.items() if sum(v.values())>=3)
    matrix=np.array([[counts[k][a] for a in names] for k in vocab],dtype=np.float64)
    freq=np.array([labels[a] for a in names])
    # Dirichlet smoothing towards the empirical action prior. Aggregate per-feature log lifts.
    prior=freq/freq.sum()
    alpha=len(names)
    post=(matrix+alpha*prior)/(matrix.sum(axis=1,keepdims=True)+alpha)
    weights=np.log(post/prior)
    scales=np.maximum(abs(weights).max(axis=0),1e-8)/127
    idx=sorted(context)
    votes=np.array([[context[k][a] for a in names] for k in idx],dtype=np.int32)
    policy=dict(names=np.array(names),vocab=np.array(vocab,np.int32),weights=np.round(weights/scales).astype(np.int8),
                scales=scales.astype(np.float32),bias=np.log(prior).astype(np.float32),contexts=np.array(idx),votes=votes)
    save(policy,out)
    report=dict(labels=labels,origins=origins,rows=sum(labels.values()),features=len(vocab),states=len(idx),
                sha256=digest(out.read_bytes()),bytes=out.stat().st_size)
    (ROOT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    fit(WORK/'toolVSS-e56.zip')
