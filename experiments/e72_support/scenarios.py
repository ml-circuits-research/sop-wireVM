"""Deterministic counterfactual simulator. These labels are unavailable at inference."""
import csv
import hashlib
import itertools
import json
import os
from pathlib import Path
from collections import Counter
from wirevm.reading import Readings
from wirevm.corpus import multiline
from experiments.e37_planning.export import publish
from bootstrap import published

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get('E72','../external-data/wirevm/e72'))
VALUES = {
    'train':'Leo Luca Zoe Lily Nina Eric Ben Isabel Marcus Adam Alice Amelia Victor Ella Oscar Sophia Emma Adrian Julian Tony John Felix Theo Lucas'.split(),
    'calibration':'Beth Ian George Lucy Ruth Eli Sam Jack Grace Harry Kate Miles'.split(),
    'test':'Maya Simon Iris Louis Elena Hugo Nora Owen Hazel Leon Adele Aaron Vera Scott Daisy Colin'.split()
}
OWNERS = ['user','assistant']
SPLITS = list(VALUES)
POSITIVES = ['Who is {p} {f}?','What is {p} {f} called?','Do you remember {p} {f}?',
             'Do you know the name of {p} {f}?','Who was {p} {f}?',
             'Do you remember who {p} {f} is?', 'Could you tell me the name of {p} {f}?',
             'Can you remind me of {p} {f}\'s name?', 'Do you know who {p} {f} is?']
NEGATIVES = ['How is {p} {f}?','Do you like {p} {f}?','Have you met {p} {f}?',
             'When did {p} {f} arrive?', 'Where is {p} {f}?','Is {p} {f} here?',
             'Who called {p} {f}?','What does {p} {f} do?', 'What is {p} {f} doing?',
             'Do you know where {p} {f} lives?', 'How old is {p} {f}?',
             'Do you remember what {p} {f} said?', 'What is the address of {p} {f}?',
             'Who is {p} {f} helping?', 'Why is {p} {f} upset?']
TEST_WORDING = ['Who is {p} {f}?', 'Do you remember {p} {f}?',
                'Could you remind me who {p} {f} is?', 'What was the name of {p} {f}?']
FACTS = [('direct','{P} {f} is {v}.'),('reverse','{v} is {p} {f}.'),
         ('correction','Actually, {p} {f} is {v}.'),('aside','Well, {v} is {p} {f}.'),
         ('denial','{P} {f} is not {v}.'),('reported','Someone said {p} {f} is {v}.'),
         ('hedged','Maybe {v} is {p} {f}.'),('action','{v} called {p} {f}.'),
         ('comparison','{P} {f} likes {v}.'),('uncertain','{v} might be {p} {f}.'),
         ('nonfact','Is {v} {p} {f}?')]
FILLER = ['I went for a walk.', 'I am learning to play the piano.', 'Thanks.', 'It was a long day.']
CONTROL = ['{P} {f} is not {v}.', 'Perhaps {v} is {p} {f}.', 'I heard that {v} is {p} {f}.',
           '{P} {f} visited {v}.', 'Actually, {v} is {p} {f}.', '{P} {f} is {v}.']
TEST_OTHER = ['What is the age of {p} {f}?','Is {p} {f} still here?','How does {p} {f} feel?',
              'Do you recall when {p} {f} arrived?']
TRAIN_SHA = '085636d8e62f4daf546d3e34f72898fe2d2aa1674fe48ab4bcc3ba6e1bfc7c50'


def roles(split):
    with (ROOT/'roles.csv').open() as f:
        return [(r['role'],r['alternate']) for r in csv.DictReader(f) if r['split']==split]


def form(pattern,owner,field,value=''):
    p = ('my','your')[owner]
    return pattern.format(P=p.title(),p=p,f=field,v=value)


def corpus(split):
    assert split in ('train','calibration')
    values = VALUES[split]
    for i,(field,alias) in enumerate(roles(split)):
        for who in range(2):
            for j,(kind,pattern) in enumerate(FACTS):
                value = values[(3*i+who+5*j)%len(values)]
                text = form(pattern,who,field,value)
                yield ['fact',field,who,kind,value,text]
            for good,patterns in enumerate([NEGATIVES,POSITIVES]):
                for j,pattern in enumerate(patterns):
                    noun = [field,alias][(i+j+who)%2]
                    yield ['question',field,who,'identity' if good else 'unrelated','',form(pattern,who,noun)]


def cases():
    fields = roles('test')
    names = VALUES['test']
    for i,who,inverted,wording,renamed,swap in itertools.product(
            range(len(fields)),range(2),range(2),range(len(TEST_WORDING)),range(2),range(2)):
        field,alias = fields[i]
        other = fields[(i+7)%len(fields)][0]
        v = [names[(3*i+(j^swap))%len(names)] for j in range(4)]
        facts = [form(FACTS[inverted][1],j%2,field if j<2 else other,v[j]) for j in range(4)]
        order = (2,1,0,3) if (i+swap)%2 else (0,3,2,1)
        prompt = form(TEST_WORDING[wording],who,alias if renamed else field)
        idx = '-'.join(map(str,[i,who,inverted,wording,renamed,swap]))
        yield [idx,field,who,inverted,wording,renamed,swap,order.index(who),v[who],
               *[facts[j] for j in order],prompt]


def controls():
    for i,(field,_) in enumerate(roles('test')):
        for who in range(2):
            first,second = (VALUES['test'][(i+who+j)%len(VALUES['test'])] for j in range(2))
            original = form(FACTS[0][1],who,field,first)
            query = form(TEST_WORDING[0],who,field)
            for j,kind in enumerate(['withdraw','uncertain','reported','action','correction','replace']):
                history = [original] if kind in ('withdraw','correction','replace') else []
                value = first if j<4 else second
                history.append(form(CONTROL[j],who,field,value))
                yield [field,who,kind,second if j>=4 else '',*history,*['']*(2-len(history)),query]
            for j,t in enumerate(TEST_OTHER):
                yield [field,who,'other'+str(j),'',original,'',form(t,who,field)]


def archive():
    sets = {s:[w for pair in roles(s) for w in pair] for s in SPLITS}
    for x,y in itertools.combinations(SPLITS,2):
        assert not set(sets[x])&set(sets[y]) and not set(VALUES[x])&set(VALUES[y])
    report = {}
    for split in SPLITS:
        if split=='test':
            data = list(cases())
            header = ['id','field','owner','inverted','pattern','renamed','swap','target','value','s0','s1','s2','s3','question']
        else:
            data = list(corpus(split))
            header = ['task','field','owner','kind','value','text']
        groups = [(split,header,data)]
        if split=='test':
            groups += [('controls',['field','owner','kind','expected','first','second','question'],list(controls()))]
        for name,header,data in groups:
            domain = 'toolVSS/support-'+name+'-v1'
            report[name] = dict(domain=domain,rows=len(data),sha=publish(domain,header,data))
    report['protocol'] = hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest()
    report['generator'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    path = ROOT/'frozen.json'
    if path.exists():
        assert report==json.loads(path.read_text())
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


def data(split):
    spec = json.loads((ROOT/'frozen.json').read_text())[split]
    yield from published(spec['domain'],spec['sha'])


def read():
    texts = set(FILLER)
    for split in ['train','calibration','test','controls']:
        for row in data(split):
            texts.update(row[k] for k in ['text','s0','s1','s2','s3','first','second','question'] if row.get(k))
    texts.update(x+'.' for names in VALUES.values() for x in names)
    inputs = sorted(texts)
    reader = Readings('rvss')
    print('reading',len(inputs),'uncached',len(texts-reader.known.keys()),flush=True)
    graphs = reader.read(inputs,jobs=14,chunk=80)
    records = [[t,g.replace('\n',' ') if g else ''] for t,g in zip(inputs,graphs,strict=True)]
    assert all((not g and not r[1]) or multiline(r[1])==g for g,r in zip(graphs,records))
    domain = 'toolVSS/support-syntax-v1'
    summary = dict(reader=reader.cache_key,texts=len(inputs),unread=graphs.count(None),
                   domain=domain,sha=publish(domain,['input','syntax'],records))
    (ROOT/'read.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


def readings():
    spec = json.loads((ROOT/'read.json').read_text())
    return {r['input']:multiline(r['syntax']) if r['syntax'] else None for r in published(spec['domain'],spec['sha'])}


if __name__=='__main__':
    import sys
    {'archive':archive,'read':read}[sys.argv[1]]()
