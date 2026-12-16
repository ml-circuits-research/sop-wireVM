"""Isolate service observations, messages, and targets. No text leaves the source cache."""
import hashlib,json,os,sys,tarfile,time,gzip
from pathlib import Path
from experiments.e37_planning.services import source,revision

HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('E82','../external-data/wirevm/e82'))
SPLITS=['train','test']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def samples(d):
    turns=d['turns']
    for i,t in enumerate(turns):
        if not i or t['speaker']!='USER' or turns[i-1]['speaker']!='SYSTEM':
            continue
        offered=[f for f in turns[i-1]['frames'] if f.get('service_results')]
        if len(offered)!=1:
            continue
        o,=offered
        service=o['service']
        def fields(frames):
            return [[a['slot'],a['canonical_values']] for f in frames if f['service']==service
                    for a in f['actions'] if a['slot'] and a['canonical_values']]
        utterance=' '.join(t['utterance'].split())
        obs=dict(service=service,visible=fields([o]),rows=o['service_results'],utterance=utterance)
        goals={(f['service'],s) for f in t['frames'] for s in f['state']['requested_slots']}
        target=sorted(k for s,k in goals if s==service)
        answer=fields(turns[i+1]['frames']) if i+1<len(turns) and turns[i+1]['speaker']=='SYSTEM' else []
        yield dict(dialogue=d['dialogue_id'],turn=i,obs=obs,requested=target,outside=len(goals)-len(target),answer=answer)


def prepare():
    ref=json.loads((HERE.parent/'e37_planning/services.json').read_text())
    assert sha(source.read_bytes())==ref['archive_sha256']
    data={s:dict(schema={},rows=[]) for s in SPLITS}
    with tarfile.open(source,'r|gz') as archive:
        for m in archive:
            p=m.name.split('/')
            if len(p)!=3 or p[1] not in data:
                continue
            x=data[p[1]]
            if p[2].startswith('dialogues_'):
                for d in json.load(archive.extractfile(m)):
                    x['rows'].extend(samples(d))
            if p[2]=='schema.json':
                for s in json.load(archive.extractfile(m)):
                    x['schema'][s['service_name']]={f['name']:f['description'] for f in s['slots']}
    report=dict(archive=ref['archive_sha256'],revision=revision)
    for s,x in data.items():
        x['rows'].sort(key=lambda r:(r['dialogue'],r['turn']))
        assert all(r['obs']['service'] in x['schema'] for r in x['rows'])
        b=json.dumps(x,sort_keys=True,separators=(',',':')).encode()
        (CACHE/(s+'.json.gz')).write_bytes(gzip.compress(b,mtime=0))
        report[s]=dict(sha=sha(b),turns=len(x['rows']),sessions=len({r['dialogue'] for r in x['rows']}))
    (HERE/'source.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


def load(s):
    b=gzip.decompress((CACHE/(s+'.json.gz')).read_bytes())
    assert sha(b)==json.loads((HERE/'source.json').read_text())[s]['sha']
    return json.loads(b)


def texts(data):
    for fields in data['schema'].values():
        yield from fields.values()
    for r in data['rows']:
        yield r['obs']['utterance']


def read():
    from wirevm.reading import Readings
    r=Readings('rvss')
    messages=sorted(set(t for s in SPLITS for t in texts(load(s)) if t))
    missing=[t for t in messages if t not in r.known]
    start=time.time()
    jobs=int(os.getenv('OBS_JOBS',5))
    print(r.cache_key,len(messages),len(missing),flush=True)
    for i in range(0,len(missing),4000):
        chunk=missing[i:i+4000]
        r.read(chunk,jobs=jobs,chunk=900)
        print(i+len(chunk),len(missing),round(time.time()-start,1),flush=True)
    report=dict(reader=r.cache_key,n=len(messages),failed=sum(not r.known[t] for t in messages),
                sha=sha(json.dumps([(t,r.known[t]) for t in messages]).encode()))
    (HERE/'syntax.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    for op in sys.argv[1:]:
        {'prepare':prepare,'read':read}[op]()
