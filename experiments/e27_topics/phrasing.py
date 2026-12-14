"""Control the phrasing. Use held subjects with opening and follow-up frames present in training."""
import probe,sys,os,json,hashlib
from domain import data,follow,work,root
from wirevm import reading
from concurrent.futures import ThreadPoolExecutor
original=probe.cases
def cases():
    for d,group,v,kind,*_ in original():
        # Identical opening for both trajectories, including lost and recovered objects.
        initial=data[d][1][0][0].split('|')[0].replace('#',v)
        index=int((kind=='positive')!=(d=='belongings'))
        update=follow[d][index][1].split('|')[0]
        yield d,group,v,kind,initial,update
def prepare():
    items=list(cases())
    texts=sorted({s for *_,q,r in items for s in [q,r]})
    for reader in ('rvss','spacy-direct'):
        os.environ['WIREVM_READER']=reader
        parsed=dict(zip(texts,reading.read(texts,jobs=2),strict=True))
        assert all(parsed.values())
        rows=[dict(input=[parsed[s]],turn=str(i+1)) for *_,q,r in items for i,s in enumerate([q,r])]
        (probe.work/(reader+'-inputs.json')).write_text(json.dumps(rows))
        print(reader,len(rows),hashlib.sha256(json.dumps(items).encode()).hexdigest(),flush=True)
if __name__=='__main__':
    probe.cases=cases
    probe.work=work/'control'
    probe.work.mkdir(exist_ok=True)
    (work/'control-meta').mkdir(exist_ok=True)
    if sys.argv[1]=='prepare':prepare()
    else:
        with ThreadPoolExecutor(5) as pool:
            jobs=[pool.submit(probe.run,t,r,work/'control-meta') for t in sys.argv[1:] for r in ('rvss','spacy-direct')]
            for job in jobs:job.result()
