"""Index observed contexts by reply family, using only the SODA development modules."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,hashlib,json,os,re
from pathlib import Path
from wirevm import corpus

ROOT=Path(__file__).parent
WORK=Path(os.environ.get('E51_WORK','../external-data/wirevm/e51'))
BANK=ROOT/'sources.csv'
PRACTICE=('practice-continuity','paired-social','social-practice','paired-polarity')


def norm(s):
    return ' '.join(re.findall(r"[a-z0-9]+(?:'[a-z]+)?",s.lower()))


def build_bank():
    soda=json.loads((WORK.parent/'e38/frequent.json').read_text())
    originals=sorted({t['text'] for mod in PRACTICE for _,s,ts in corpus.load(mod) if s=='train'
                      for t in ts if t['role']=='assistant'})
    if len(originals)!=102:
        raise ValueError('changed practice modules')
    with BANK.open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('family','source','rank','text'))
        for r in csv.DictReader((ROOT/'families.csv').read_text().splitlines()):
            for src in ('soda','practice'):
                for idx in map(int,r[src].split()):
                    w.writerow([r['act'],src,idx,soda[idx][0] if src=='soda' else originals[idx]])


def bank():
    return list(csv.DictReader(BANK.read_text().splitlines()))


def scan(i):
    mod=f'scale-soda-{i:04}' if isinstance(i,int) else i
    raw=mod in PRACTICE
    mapping={norm(r['text']):r['family'] for r in bank() if r['source']==('practice' if raw else 'soda')}
    seen=set()
    stats=Counter()
    with gzip.open(WORK/(mod+'.csv.gz'),'wt',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        for uid,split,ts in corpus.load(mod):
            if split!='train':
                continue
            for n,(user,target) in enumerate(zip(ts,ts[1:])):
                if target['role']==user['role'] or (raw and user['role']!='user'):
                    continue
                phrase=target['text'] if raw else target['texts'][0]
                if len(phrase)>126 or len(user['text'])>300:
                    continue
                act=mapping.get(norm(phrase))
                if not act or not all(user['circuits']):
                    continue
                prompt=norm(user['text'])
                if not prompt:
                    continue
                previous=ts[n-1]['texts'][-1] if n else ''
                key=(prompt,act)
                if key in seen:
                    continue
                seen.add(key)
                writer.writerow([mod,uid,n,act,user['text'],previous,phrase,
                                 json.dumps(user['circuits'],separators=(',',':'))])
                stats[act]+=1
    return stats


def read(mod):
    with gzip.open(WORK/(mod+'.csv.gz'),'rt') as f:
        yield from csv.reader(f)


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    if not BANK.exists():
        build_bank()
    parts=[*range(120),*PRACTICE]
    with ProcessPoolExecutor(10) as pool:
        stats=list(pool.map(scan,parts))
    report=dict(soda=sum(stats[:120],Counter()),practice=sum(stats[120:],Counter()))
    (ROOT/'mined.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:sum(s.values()) for k,s in report.items()},flush=True)
