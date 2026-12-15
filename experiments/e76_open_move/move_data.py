"""Index known previous system moves. A user label is a target only."""
import csv,hashlib,json,os,sys,tarfile
from pathlib import Path
from experiments.e37_planning.services import source,revision
from experiments.e37_planning.export import publish
from wirevm.reading import Readings
from wirevm import textdata
from bootstrap import published

P = Path(__file__).resolve().parent
WORK = Path(os.environ.get('E76','../external-data/wirevm/e76'))
SPLITS = ('train','dev','test')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def moves(turn):
    return '+'.join(sorted(set(a['act'] for frame in turn['frames'] for a in frame['actions']))) or '_'


def extract():
    ref = json.loads((P.parent/'e37_planning/services.json').read_text())
    assert digest(source.read_bytes())==ref['archive_sha256']
    rows = {s:[] for s in SPLITS}
    with tarfile.open(source,'r|gz') as archive:
        for m in archive:
            path = m.name.split('/')
            if len(path)!=3 or path[1] not in rows or not path[2].startswith('dialogues_'):
                continue
            for d in json.load(archive.extractfile(m)):
                for j,(left,right) in enumerate(zip(d['turns'],d['turns'][1:]),1):
                    if left['speaker']!='SYSTEM' or right['speaker']!='USER':
                        continue
                    text = ' '.join(right['utterance'].split())
                    if len(text.split())<=5:
                        rows[path[1]].append([d['dialogue_id'],j,moves(left),text,moves(right)])
    out = dict(revision=revision,archive=ref['archive_sha256'],protocol=digest((P/'protocol.md').read_bytes()))
    for split in SPLITS:
        domain = 'toolVSS/short-moves-'+split+'-v1'
        records = sorted(rows[split])
        assert len(set((r[0],r[1]) for r in records))==len(records)
        out[split] = dict(domain=domain,n=len(records),dialogs=len(set(r[0] for r in records)),
                         sha=publish(domain,['dialogue','turn','previous','utterance','target'],records))
    (P/'data.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out,flush=True)


def get(s):
    spec = json.loads((P/'data.json').read_text())[s]
    yield from published(spec['domain'],spec['sha'])


def read():
    reader=Readings('rvss')
    ts=sorted({t for split in SPLITS for r in get(split) for t in textdata.sentences(r['utterance'])})
    unseen=[t for t in ts if t not in reader.known]
    print('unique',len(ts),'uncached',len(unseen),flush=True)
    for i in range(0,len(unseen),8000):
        reader.read(unseen[i:i+8000],jobs=15,chunk=120)
        print('read',min(i+8000,len(unseen)),flush=True)
    rows=[[t,(reader.known[t] or '').replace('\n',' ')] for t in ts]
    domain='toolVSS/short-moves-syntax-v1'
    report=dict(domain=domain,n=len(rows),reader=reader.cache_key,empty=sum(not r[1] for r in rows),
                sha=publish(domain,['utterance','syntax'],rows))
    (P/'read.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    for op in sys.argv[1:]:
        {'extract':extract,'read':read}[op]()
