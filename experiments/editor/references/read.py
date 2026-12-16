"""Read the current message only. Save both the original and recovered readings."""
from shared import *
from sessions import all_cases

ROOT=Path(os.environ['DR'])/'reference-dialogue'
ROOT.mkdir(exist_ok=True)

if __name__=='__main__':
    values=sorted({step.text for *_,steps in all_cases() for step in steps})
    reader=Readings('rvss')
    print('texts',len(values),'uncached',sum(x not in reader.known for x in values),flush=True)
    readings=reader.read(values,jobs=8,chunk=650)
    missing=[v for v,s in zip(values,readings,strict=True) if not s]
    recovered={}
    if missing:
        backup=Readings('brainvss')
        recovered=dict(zip(missing,backup.read(missing),strict=True))
    with gzip.open(ROOT/'readings.csv.gz','wt') as f:
        writer=csv.writer(f)
        for text,sop in zip(values,readings,strict=True):
            writer.writerow([text,sop,reader.cache_key,recovered.get(text,''),backup.cache_key if not sop else ''])
    print('missing',len(missing),'remaining',sum(not v for v in recovered.values()))
