"""Read only training text at a pinned WebMeet revision. No source plans or verdicts are read."""
from pathlib import Path
import csv, re, subprocess, hashlib, json, io, random
from collections import Counter
from dataclasses import asdict

from scenarios import Task, WORK, Readings
from wirevm.tools.drawing_scene import CAT

REV='aa5035690bdcf85b6e7fd1122ed1bc55f5a618cb'
SOURCE=Path('../webmeet-dataset')
# Narrow, auditable simulator grammar. Used only to make a private goal, never at inference.
NAME=r'([A-Za-z][A-Za-z0-9]*)'
PATTERNS=[
    ('arrow',fr'connect {NAME} to {NAME}'),
    ('arrow',fr'draw an arrow from {NAME} to {NAME}'),
    ('group',fr'group {NAME} and {NAME} as {NAME}'),
    ('rename',fr'rename {NAME} to {NAME}'),
    ('colour',fr'(?:make|paint|color|colour) {NAME} ({"|".join(CAT["colour"])})'),
    ('large',fr'make {NAME} (?:bigger|larger)')]
RULES=[(kind,re.compile(r'(?:please,? |I need you to |could you |can you )?'+p+
               r'[.!?]?(?: Thanks!| I appreciate it\.)?',re.I)) for kind,p in PATTERNS]


def goal(text):
    for kind,pattern in RULES:
        m=pattern.fullmatch(text)
        if not m:
            continue
        names=list(m.groups())
        if kind=='colour':
            names[-1]=names[-1].lower()
        if kind=='large':
            names.append('large')
        # Restrict references to explicit names or local node handles. No guessed deictic referent.
        refs=names if kind in ('group','arrow','rename') else names[:1]
        if not all(x[0].isupper() or re.fullmatch('[rno][0-9]+',x) for x in refs):
            return
        folded={x.casefold() for x in refs}
        if len(folded)!=len(refs) or folded & CAT['colour'].keys() or folded & {'it','this','that'}:
            return
        return [kind,*names]


def build(text,change,uid):
    op,*params=change
    pool=[n for n in ['Quartz','Relay','Jet','Signal','Linker','Loft','Aster','Lumen','Orchid']
          if n.casefold() not in {v.casefold() for v in params}]
    a,b,new,title,spare=pool[:5]
    other=params[1] if op in ('group','arrow') else spare
    nodes=[(a,'teal'),(b,'purple'),(params[0],'grey' if params[-1]!='grey' else 'orange'),(other,'red')]
    random.Random(uid).shuffle(nodes)
    turns=[dict(text=f'Add a new node named {new}.',change=['add',new]),
           dict(text='Draw an arrow from the teal node.',change=['arrow',a,b],selector='teal',
                question='to',reply=f'The destination is {b}.'),
           dict(text=f'Label the arrow {title}.',change=['label',title]),
           dict(text=text,change=change)]
    return Task(uid,op,'webmeet',nodes,turns)


def extract():
    # Use git objects rather than the work tree, including when someone is editing a CSV.
    def git(*args):
        return subprocess.check_output(['git','-C',str(SOURCE),*args])
    files=git('ls-tree','-r','--name-only',REV,'--','syntax/train/diagram','syntax/train/drawing')
    rows={}
    for path in files.decode().splitlines():
        if not path.endswith('.csv'):
            continue
        stream=io.StringIO(git('show',REV+':'+path).decode())
        for idx,r in enumerate(csv.DictReader(stream),1):
            text=r['text']
            change=goal(text)
            if change and text not in rows:
                uid=hashlib.sha256(text.encode()).hexdigest()
                rows[text]=(build(text,change,uid),path,idx)
    return list(rows.values())


def prepare():
    rows=extract()
    messages=sorted({step[k] for t,_,_ in rows for step in t.turns for k in ('text','reply') if k in step})
    circuits=Readings('rvss').read(messages,jobs=8)
    (WORK/'webmeet.json').write_text(json.dumps(dict(
        revision=REV,records=[(asdict(t),path,i) for t,path,i in rows],
        readings=dict(zip(messages,circuits,strict=True)))))
    print(len(rows),Counter((p.split('/')[2],t.family) for t,p,_ in rows),len(messages),sum(not c for c in circuits))


def load():
    doc=json.loads((WORK/'webmeet.json').read_text())
    assert doc['revision']==REV
    return [(Task(**d),p,i) for d,p,i in doc['records']],doc['readings']


if __name__=='__main__':
    prepare()
