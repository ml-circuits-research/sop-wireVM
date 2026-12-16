"""Publish a new crossed memory panel before any reading, vectorization or execution."""
import csv
import hashlib
import itertools
import json
from pathlib import Path
from experiments.e37_planning.export import publish
from wirevm.tools import session

ROOT = Path(__file__).resolve().parent
DOMAIN = 'toolVSS/semantic-memory-v1'
FIELDS = [
    ('doctor','physician'), ('lawyer','attorney'), ('teacher','instructor'), ('manager','boss'),
    ('barber','hairdresser'), ('pilot','aviator'), ('chef','cook'), ('singer','vocalist'),
    ('father','dad'), ('mother','mom'), ('grandfather','grandpa'), ('grandmother','grandma'),
    ('brother','sibling'), ('daughter','child'), ('spouse','partner'), ('friend','pal'),
    ('colleague','coworker'), ('landlord','lessor'), ('renter','tenant'), ('chauffeur','driver'),
    ('attendant','aide'), ('therapist','counselor'), ('guard','watchman'), ('minister','pastor')]
VALUES = 'Clara David Olivia Peter Thomas Sofia James Rose Daniel Julia Paul Eva Ryan Anna Mark Helen'.split()
PATTERNS = ['What is the name of {p} {f}?', 'Do you recall {p} {f}?',
            'Can you tell me who {p} {f} is?', 'Which person is {p} {f}?']
HEADER = ['id','field','alias','swap','inverted','pattern','synonym','s0','s1','s2','s3',
          'user_turn','user_value','user_question','assistant_turn','assistant_value','assistant_question']


def records():
    assert not {s for pair in FIELDS for s in pair} & set.union(*session.FORMS.values())
    with (ROOT.parent/'e55_session/unlisted.csv').open() as f:
        old = {v for r in csv.DictReader(f) for v in (r['statement'],r['question'])}
    for i, flip, inverted, q, synonym in itertools.product(range(len(FIELDS)),range(2),range(2),range(4),range(2)):
        field, alias = FIELDS[i]
        order = [0,3,1,2] if (i+flip)%2 else [2,1,3,0]
        statements = []
        answers = []
        for k in order:
            noun = FIELDS[(i+7*(k//2))%len(FIELDS)][0]
            poss = ('my','your')[k%2]
            value = VALUES[(4*i+(k^flip))%len(VALUES)]
            text = f'{value} is {poss} {noun}.' if inverted else f'{poss.title()} {noun} is {value}.'
            assert text not in old
            statements.append(text)
        for k in range(2):
            question = PATTERNS[q].format(p=('my','your')[k],f=alias if synonym else field)
            assert question not in old
            answers.extend([order.index(k), VALUES[(4*i+(k^flip))%len(VALUES)], question])
        yield [f'{i}-{flip}-{inverted}-{q}-{synonym}',field,alias,flip,inverted,q,synonym,*statements,*answers]


if __name__=='__main__':
    rows = list(records())
    digest = publish(DOMAIN,HEADER,rows)
    frozen = dict(domain=DOMAIN, sessions=len(rows), questions=2*len(rows), manifest_sha256=digest,
                  protocol_sha256=hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest())
    print(frozen)
    with (ROOT/'frozen.json').open('x') as f:
        f.write(json.dumps(frozen,indent=2)+'\n')
