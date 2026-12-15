"""Freeze CLINC data, and read all prompts before fitting. No gold flag affects punctuation."""
import csv,gzip,hashlib,json,os,urllib.request
from pathlib import Path
from wirevm import reading,textdata
from wirevm.corpus import multiline
from examples import exclude,norm
from experiments.e37_planning.export import publish

ROOT=Path(__file__).parent
WORK=Path(os.getenv('E60_WORK','../external-data/wirevm/e60'))
BASE='https://raw.githubusercontent.com/clinc/oos-eval/828f8093932c8fe6ca7936c3d2e52903b1c523de/'
FILES={'data/data_full.json':'36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0',
       'LICENSE':'e6bc9e9c474700b708f568bac9e5a8a9bcb2b1dad53442f5ba449fcb848b8e76'}


def data():
    WORK.mkdir(parents=True,exist_ok=True)
    for url,h in FILES.items():
        path=WORK/Path(url).name
        if not path.exists():
            with urllib.request.urlopen(BASE+url,timeout=60) as inp:
                raw=inp.read()
            if hashlib.sha256(raw).hexdigest()!=h:
                raise ValueError(url)
            path.write_bytes(raw)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=h:
            raise ValueError(url)
    return json.loads((WORK/'data_full.json').read_text())


def run():
    src=data()
    r=reading.Readings('rvss')
    blocked=exclude()
    seen=set()
    report={}
    for split in ('train','val','test'):
        samples=[(group,n,text,category) for group in (split,'oos_'+split)
                 for n,(text,category) in enumerate(src[group])]
        keys={norm(text) for _,_,text,_ in samples}
        texts=sorted({s for _,_,text,_ in samples for s in textdata.sentences(text)})
        print('reading',split,len(texts),flush=True)
        r.read(texts,jobs=11,chunk=460)
        report[split]=dict(total=len(samples),texts=len(texts))
        count=report[split]
        records=[]
        for group,n,text,label in samples:
            parts=r.read(textdata.sentences(text))
            reason=('panel' if norm(text) in blocked else 'overlap' if norm(text) in seen else
                    'unread' if not parts or not all(parts) else 'ok')
            count[reason]=count.get(reason,0)+1
            records.append([group,n,label,reason,' || '.join((p or '').replace('\n',' ') for p in parts)])
        seen.update(keys)
        count['sha256']=publish('toolVSS/clinc-e60-'+split+'-v1',['split','row','intent','status','circuits'],records)
        print(split,count,flush=True)
    (ROOT/'input.json').write_text(json.dumps(dict(reader=r.cache_key,splits=report),indent=2)+'\n')


if __name__=='__main__':
    run()
