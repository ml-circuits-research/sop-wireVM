"""Matched projections, unseen subjects and counterfactual removals. Labels stay offline."""
from pathlib import Path
import itertools,os,json,hashlib
from scenarios import roles,VALUES,OWNERS,form,FACTS,readings,published,publish,multiline,Readings

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('E73','../external-data/wirevm/e73'))
PEOPLE = [('colleague','coworker'), ('uncle','uncle'), ('partner','partner'), ('manager','manager'),
          ('mother','mom'), ('father','dad'), ('lawyer','attorney'), ('teacher','instructor'),
          ('neighbor','neighbour'), ('grandmother','grandma'), ('brother','brother'), ('cousin','cousin'),
          ('secretary','secretary'), ('dentist','dentist'), ('landlord','landlord'), ('aunt','aunt')]
PETS = 'parrot rabbit turtle lizard horse hamster goldfish pony'.split()
NAMES = 'Oliver Jonah Rosalie Stella Leah Evan Jacob Claire Roseanne Nolan Hanna Dana Axel Cora Frank Gwen Ericson Helen Derek Peter Alex Fiona Paul Vincent'.split()
FILL = ['I need to leave soon.', 'I had a busy afternoon.', 'Thanks for listening.']
REQUESTS = ['What is the {key} of {p} {f}?', 'Do you know the {key} of {p} {f}?',
            'Can you remind me of {p} {f}\'s {key}?','Could you tell me the {key} of {p} {f}?']
PROPS = dict(train='address height birthday occupation surname phone'.split(),
             calibration='income nationality weight'.split())
TEST = ['What was the {key} of {p} {f}?','Can you tell me {p} {f}\'s {key}?',
        'Do you remember the {key} of {p} {f}?','Could you remind me of the {key} of {p} {f}?']


def phrase(template,key,who,field):
    return form(template.replace('{key}',key),who,field)


def project(split):
    for i,(role,alias) in enumerate(roles(split)):
        for who,j in itertools.product(range(2),range(len(REQUESTS))):
            field = (role,alias)[(i+who+j)%2]
            for key in ['name',*PROPS[split]]:
                yield [who,role,field,key,int(key=='name'),phrase(REQUESTS[j],key,who,field)]


def trials():
    topics = PEOPLE+[(x,x) for x in PETS]
    assert len(set(t[0] for t in topics))==len(topics)==len(NAMES)
    seen = {w for s in VALUES for pair in roles(s) for w in pair}
    assert not seen & {w for t in topics for w in t}
    assert not set(NAMES)&{n for names in VALUES.values() for n in names}
    for i,who,reverse,j,swap in itertools.product(range(len(topics)),range(2),range(2),range(len(TEST)),range(2)):
        field,alias = topics[i]
        pet = i>=len(PEOPLE)
        term = (field,alias)[(j+swap)%2]
        key = (['breed','species','color','size'] if pet else
               ['birthplace','profession','salary','hometown'])[j]
        other = topics[(i//8)*8+(i+3)%8][0]
        values = [NAMES[(i+(k^swap))%len(NAMES)] for k in range(4)]
        facts = [form(FACTS[reverse][1],k%2,field if k<2 else other,values[k]) for k in range(4)]
        order = (2,1,0,3) if (i+swap)%2 else (0,3,2,1)
        uid = '-'.join(map(str,[i,who,reverse,j,swap]))
        yield [uid,field,'pet' if pet else 'person',who,reverse,j,swap,term,int(term!=field),key,
               order.index(who),values[who],*[facts[k] for k in order],phrase(TEST[j],'name',who,term),phrase(TEST[j],key,who,term)]


def save(key,header,rows):
    domain = 'toolVSS/grounding-'+key+'-v1'
    return dict(domain=domain,n=len(rows),sha=publish(domain,header,rows))


def read_data(key):
    s = json.loads((HERE/'inputs.json').read_text())[key]
    yield from published(s['domain'],s['sha'])


def freeze():
    result = dict(protocol=hashlib.sha256((HERE/'protocol.md').read_bytes()).hexdigest(),
                  generator=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    for s in PROPS:
        result[s] = save(s,'owner field term key identity text'.split(),list(project(s)))
    result['test'] = save('test','id field group owner reverse form swap term alias key target value s0 s1 s2 s3 question different'.split(),list(trials()))
    dest = HERE/'inputs.json'
    if dest.exists():
        assert json.loads(dest.read_text())==result
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(result)


def read_all():
    txt = set(FILL+[n+'.' for n in NAMES])
    for s in [*PROPS,'test']:
        for r in read_data(s):
            txt.update(v for k,v in r.items() if k in ['s0','s1','s2','s3','question','different','text'])
    reader = Readings('rvss')
    texts = sorted(txt)
    g = reader.read(texts,jobs=14,chunk=80)
    rows = [[t,(v or '').replace('\n',' ')] for t,v in zip(texts,g,strict=True)]
    assert all(not v or multiline(r[1])==v for r,v in zip(rows,g))
    result = dict(save('syntax',['text','syntax'],rows),reader=reader.cache_key,unread=g.count(None))
    (HERE/'graphs.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


def graphs():
    spec = json.loads((HERE/'graphs.json').read_text())
    return {r['text']:multiline(r['syntax']) if r['syntax'] else None for r in published(spec['domain'],spec['sha'])}


if __name__=='__main__':
    import sys
    for op in sys.argv[1:]:
        {'freeze':freeze,'read':read_all}[op]()
