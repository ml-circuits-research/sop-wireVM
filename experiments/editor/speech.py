"""Reuse original train-only user texts and the speech family of archived actions."""
from traces import *
DOMAINS=('social-e56-v1','persona-e56-v1','clinc-e60-train-v1')
BASE=WORK.parent.parent

def rows():
    lookup={}
    for path in sorted((BASE/'e53').glob('scale-soda-*.csv.gz'))+[BASE/'e51/train.csv.gz']:
        with gzip.open(path,'rt') as f:
            for mod,uid,n,act,text,*_ in csv.reader(f):
                lookup[mod,uid,n]=text
    clinc=json.loads((BASE/'e60/data_full.json').read_text())
    with (HERE.parent/'e60_intents/intents.csv').open() as f:
        target={r['intent']:r['action'] for r in csv.DictReader(f)}
    for r in records('toolVSS/'+DOMAINS[2]):
        if r['intent'] not in target or r['status']!='ok':
            continue
        assert r['split']=='train'
        text,label=clinc['train'][int(r['row'])]
        assert label==r['intent']
        yield 'clinc',r['row'],text,target[label],r['circuits']
    needed={(r['source'],r['id'],r['turn']) for r in records('toolVSS/'+DOMAINS[1])}
    for mod in sorted({s[0] for s in needed}):
        for path in sorted((DATA/mod).glob('part-*.csv.gz')):
            with gzip.open(path,'rt') as f:
                for r in csv.DictReader(f):
                    k=(mod,r['item'],r['turn'])
                    if k in needed and r['split']=='train':
                        lookup[k]=r['text']
    for ds in (DOMAINS[1],DOMAINS[0]):
        for r in records('toolVSS/'+ds):
            k=(r['source'],r['id'],r['turn'])
            if k[0].startswith('scale-'):
                assert int(k[0].split('-')[-1])<120
            yield ('soda' if k[0].startswith('scale-') else 'practice'),':'.join(k),lookup[k],r['act'],r['input']

def produce():
    for source,uid,text,act,syntax in rows():
        def make():
            if act not in REPLIES:
                raise Refused('unsupported speech act')
            ep=Episode(source,uid,scene_for(uid,[]))
            ep.turn(text,lambda vm:utter(vm,act),syntax)
            return ep
        yield uid,make

if __name__=='__main__':
    output('speech',produce())
