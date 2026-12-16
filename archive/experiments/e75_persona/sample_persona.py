"""Select a fresh sample by hash. Exclude all E74 conversations and longer E66 sessions."""
import csv,json,os,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus,textdata
from wirevm.reading import Readings
from wirevm.converse import read_turns
from bootstrap import published
from experiments.e37_planning.export import publish

P = Path(__file__).resolve().parent
WORK = Path(os.environ.get('E75','../external-data/wirevm/e75'))
OLD = P.parent/'e74_topics'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def subset(i):
    spec = json.loads((OLD/'read.json').read_text())
    old = {r['uid'] for r in published(spec['index'],spec['index_sha'])}
    for path in [OLD/'panel.csv',P.parent/'e66_reactions/long-sources.csv']:
        with path.open() as f:
            old.update(r['uid'] for r in csv.DictReader(f))
    choices = []
    for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
        if uid in old:
            continue
        h = digest(('persona-field|'+uid).encode())
        j = int(h[32:],16)%len(turns)
        choices.append((h[:32],i,uid,j,turns[j]['text']))
    return sorted(choices)[:200]


def main():
    with ProcessPoolExecutor(12) as pool:
        rows = [row for subset_rows in pool.map(subset,range(120,145)) for row in subset_rows]
    assert len({r[2] for r in rows})==len(rows)==5000
    domain = 'toolVSS/persona-sample-v1'
    spec = dict(domain=domain,sha=publish(domain,'hash module uid turn text'.split(),rows),n=len(rows),
                generator=digest(Path(__file__).read_bytes()),protocol=digest((P/'protocol.md').read_bytes()))
    (P/'sample.json').write_text(json.dumps(spec,indent=2)+'\n')
    print(spec,flush=True)
    reader = Readings('rvss')
    texts = [r[-1] for r in rows]
    reader.read([s for t in texts for s in textdata.sentences(t)],jobs=14,chunk=80)
    turns = read_turns(texts,reader=reader)
    syntax = [[r[2],i,(g or '').replace('\n',' ')] for r,t in zip(rows,turns)
              for i,g in enumerate(t['circuits'] or [''])]
    domain = 'toolVSS/persona-readings-v1'
    result = dict(domain=domain,sha=publish(domain,['uid','sentence','syntax'],syntax),n=len(syntax),
                  reader=reader.cache_key,unread=sum(not t['circuits'] or not all(t['circuits']) for t in turns))
    (P/'readings.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    main()
