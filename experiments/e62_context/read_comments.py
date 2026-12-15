"""Read complete messages with the actual chat sentence splitter. Store only counts in the model."""
import os,hashlib,csv,gzip,json
from pathlib import Path
from wirevm.reading import Readings
from wirevm.textdata import sentences
from emotions import comments,fetch
from examples import norm,exclude

WORK=Path(os.getenv('E62_WORK','../external-data/wirevm/e62'))
ROOT=Path(__file__).parent


def run():
    WORK.mkdir(parents=True,exist_ok=True)
    fetch()
    held=exclude()
    for split in ('dev','test'):
        held.update(norm(t) for _,t,_ in comments(split))
    r=Readings('rvss')
    manifest=dict(reader=r.cache_key)
    for split in ('train','dev','test'):
        rows=list(comments(split))
        eligible=[(uid,t,s) for uid,t,s in rows if split!='train' or norm(t) not in held]
        texts=sorted({part for _,text,_ in eligible for part in sentences(text)})
        print(split,len(rows),len(eligible),len(texts),flush=True)
        r.read(texts,jobs=12,chunk=550)
        invalid=0
        h=hashlib.sha256()
        with gzip.open(WORK/(split+'.csv.gz'),'wt') as out:
            w=csv.writer(out,lineterminator='\n')
            w.writerow(['source','sign','circuits'])
            for uid,t,label in eligible:
                circuits=r.read(sentences(t))
                if not circuits or not all(circuits):
                    invalid+=1
                    circuits=[]
                line=[uid,label if label in ('positive','negative') else 'other',' || '.join(c.replace('\n',' ') for c in circuits)]
                w.writerow(line)
                h.update(json.dumps(line).encode())
        manifest[split]=dict(raw=len(rows),retained=len(eligible),excluded=len(rows)-len(eligible),
                             unread=invalid,sentences=len(texts),sha256_rows=h.hexdigest())
        print(manifest[split],flush=True)
    (ROOT/'comments.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    run()
