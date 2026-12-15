"""Immutable locations for neural memory. Only the reader supplies structural edges.

Each address in a document is a (source, start, end) triple. Lexical identity
features are shared by the controls. Link labels are generic across all schemas.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import re,zlib
import numpy as np
from .. import parse

WORDS=re.compile(r'\w+',re.UNICODE)
BINS=32768
ROLES=1024
LINKS=4
WIDTH=4+2*LINKS


@lru_cache(maxsize=100000)
def symbol(text,n=BINS):
    return zlib.crc32(text.encode('utf-8'))%(n-1)+1


def pieces(text):
    return [m.group().casefold() for m in WORDS.finditer(text)]


def aligned(tokens,graphs):
    """Link a literal only when its offset is unambiguous inside this sentence.

    Repeated or unmatched literals keep their observed identity and position.
    Never guess their ownership from projection order in a wire.
    """
    index=defaultdict(list)
    for j,t in enumerate(tokens):
        index[t.casefold()].append(j)
    lexical=[]
    for g in graphs:
        for key,v in g.strings():
            lexical.extend((g.id,key,t) for t in pieces(v))
    counts=Counter(t for _,_,t in lexical)
    found=defaultdict(list)
    for wid,key,t in lexical:
        if len(index[t])==counts[t]==1:
            found[wid].append((index[t][0],key))
    return found


def edges(tokens,sop):
    if not sop:
        return {}
    wires=parse(sop)
    found=aligned(tokens,wires)
    roles={w.id:w.type+'/'+str(w.get('form','')) for w in wires}
    adjacency=defaultdict(list)
    for w in wires:
        for key,v in w.refs():
            if v in roles:
                adjacency[w.id].append((v,'>'+key))
                adjacency[v].append((w.id,'<'+key))
    result={}
    for src,values in found.items():
        for i,key in values:
            relation=roles[src]+'/'+key
            # Keep cross-wire references in both directions. Build links to
            # literal peers of the same wire from the remaining capacity.
            choices=[]
            for node,edge in [*adjacency[src],(src,'=')]:
                for target,slot in found.get(node,()):
                    if i!=target:
                        tag=relation+edge+'/'+roles[node]+'/'+slot
                        choices.append((target,symbol(tag,ROLES)))
            result[i]=(symbol(relation,ROLES),choices[:LINKS])
    return result


def encode(parts,vocab):
    """Pack literal addresses and type-labeled neighbors. Empty locations are masked."""
    rows=[]
    spans=[]
    for offset,text,sop in parts:
        matches=list(WORDS.finditer(text))
        literals=[m.group() for m in matches]
        links=edges(literals,sop)
        base=len(rows)
        for i,(t,m) in enumerate(zip(literals,matches)):
            k=t.casefold()
            uid=vocab.setdefault(k,len(vocab)+1)
            shape=1+int(t.isdigit())+2*int(t.istitle())+4*int(t.isupper())+8*int(not i)+16*int(i==len(matches)-1)
            role,neighbors=links.get(i,(0,[]))
            row=[symbol(k),uid,shape,role]
            for j,tag in neighbors:
                row.extend((base+j,tag))
            rows.append(row+[0]*(WIDTH-len(row)))
            spans.append((offset+m.start(),offset+m.end()))
    return np.asarray(rows,dtype=np.int32).reshape(-1,WIDTH),spans


def quote(source,offsets,start,end):
    if not 0<=start<=end<len(offsets):
        raise ValueError('span outside the current source')
    i,j=offsets[start][0],offsets[end][1]
    if not 0<=i<j<=len(source):
        raise ValueError('missing source for candidate')
    return source[i:j],(i,j)


def sentences(story):
    # Keep offsets into the original text. Bound a reader input even in unpunctuated passages.
    from .. import textdata
    for segment in textdata.sentences(story):
        words=list(re.finditer(r'\S+',segment))
        for i in range(0,len(words),55):
            chunk=segment[words[i].start():words[min(i+54,len(words)-1)].end()]
            yield chunk
