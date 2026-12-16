"""Speech-move features shared by offline examples and a live ToolChat.
Keep SOP references, owners and negation separate from the literal channel."""
from functools import lru_cache
import re
import zlib
import csv
import io
from collections import defaultdict
import numpy as np
from .. import VM, parse,serialize
from ..corpus import multiline
from .feeling import observations,aggregate
from .dialogue import turn

SIZE=65536
LIMIT=128
WORDS=re.compile(r"[a-z]+(?:'[a-z]+)?|\d+")


def load_phrases(raw,certified):
    by_family=defaultdict(list)
    for row in csv.DictReader(io.StringIO(raw.decode())):
        seq=[multiline(s) for s in row['circuits'].split(' || ')]
        joint={}
        for i,sop in enumerate(seq):
            VM(ctxt=joint,name=f's{i}').remember(sop)
        key=row['text']
        certified[key]=dict(output=key,sop=serialize(joint.values()),sentences=seq)
        by_family[row['group']].append(key)
    return dict(by_family)


@lru_cache(maxsize=160000)
def vector_atom(feature):
    z=zlib.crc32(feature.encode())
    return 1+(z%(SIZE-1))


def lexical(wires):
    return [s for w in wires for _,s in w.strings()]


def features(wires,prev='',evidence=None,catalog=False):
    atoms=[]
    def add(name,scale=1.):
        atoms.append((vector_atom(name),scale))
    values=[]
    kinds=[]
    for w in wires:
        if w.type=='syntax.clause':
            kinds.append(w.get('form',''))
        for k,v in w.strings():
            values.append((k,v.casefold()))
    words=[v for _,v in values]
    add('bias')
    add('len:'+str(min(len(words)//3,7)))
    if catalog:
        add('attached',3.)
    for kind in kinds:
        add('form:'+kind,1.5)
    if not evidence:
        evidence=observations(wires)
    if evidence:
        add('sign:'+aggregate(evidence),2.)
        for x in evidence[:3]:
            add('scope:'+x['reason'])
            add('who:'+x['owner'])
    for i,(key,word) in enumerate(values):
        add('v:'+word,1.7)
        add(key+':'+word,1.)
        if i:
            add('b:'+words[i-1]+' '+word)
        if i==0 or i==len(values)-1:
            add(('first:' if i==0 else 'last:')+word,.75)
        if len(word)>=5:
            add('end:'+word[-3:],.55)
            add('start:'+word[:4],.55)
    if prev:
        for word in WORDS.findall(prev.lower())[-15:]:
            add('past:'+word,.45)
    points=dict(atoms[:LIMIT])
    ids=np.fromiter(points,dtype=np.int64)
    weights=np.fromiter(points.values(),dtype=np.float32)
    weights/=max(float(np.linalg.norm(weights)),1.)
    return ids,weights


def context(vm,mask=False):
    current=next(w for w in vm.wmem.values() if w.type=='dialog.turn' and vm.origin[w.id]=='problem')
    wires=[vm.wmem[k] for k in current.all('member')]
    earlier=[] if mask else [w for w in vm.wmem.values() if w.type=='dialog.turn'
                              and w.get('speaker')=='assistant' and vm.origin[w.id]=='history']
    prev=' '.join(lexical([vm.wmem[k] for k in earlier[0].all('member')])) if earlier else ''
    return features(wires,prev,vm.proof.get('affect'),any(w.type=='dialog.entry' for w in vm.ctxt.values()))
