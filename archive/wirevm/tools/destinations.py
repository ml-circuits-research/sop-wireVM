"""Generic field-set projection and read-only evaluation over an observed relation."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import numpy as np
from ..sop import parse,REF,STR
from .dialogue_space import pieces

WIDTH=1024


def terms(sop):
    wires=parse(sop) if sop else []
    types={w.id:w.type for w in wires}
    literals=[]
    roles=[]
    for w in wires:
        roles.append(('type',w.type))
        for key,kind,x in w.slots:
            role='/'.join((w.type,key,kind))
            if kind==REF:
                roles.append((role,types[x]))
            elif kind==STR:
                for v in pieces(x):
                    literals.append(v)
                    roles.append((role,v))
            else:
                roles.append((role,x))
    return literals,roles


@lru_cache(maxsize=65536)
def code(kind,value):
    raw=hashlib.shake_256(repr((kind,value)).encode()).digest(WIDTH//8)
    bits=np.unpackbits(np.frombuffer(raw,dtype=np.uint8))
    return 2*bits.astype(np.float32)-1


def unit(xs):
    if not xs:
        return np.zeros(WIDTH,np.float32)
    total=np.sum(xs,axis=0)
    return total/max(np.linalg.norm(total),1.)


def sketch(literals,roles,bound):
    a=unit([code('literal',v) for v in literals])
    if bound:
        b=unit([code('role',k)*code('literal',v) for k,v in roles])
    else:
        b=unit([code('pair',(k,v)) for k,v in roles])
    return np.concatenate((a,b))


def descriptor(field,reading,bound):
    literals,roles=terms(reading)
    return sketch(field.casefold().split('_')+literals,roles,bound)


def query(reading,fields,visible,bound):
    literals,roles=terms(reading)
    shown={k for k,_ in visible if k in fields}
    markers=[('visible',v) for k in sorted(shown) for v in k.casefold().split('_')]
    x=sketch(literals,roles+markers,bound)
    aux=[]
    for field in fields:
        name=set(field.casefold().split('_'))
        aux.append([float(field in shown),len(name.intersection(literals))/len(name)])
    return x,np.array(aux,dtype=np.float32)


def compatible(rows,visible,schema):
    """Conjoin known field constraints. No preference based on order or missing data."""
    constraints=defaultdict(set)
    for field,values in visible:
        if field in schema and values:
            constraints[field].update(values)
    return [r for r in rows if all(k in r and r[k] in vs for k,vs in constraints.items())]


def resolve(matches,goals):
    """A field can be shared by several remaining candidates. Its proof needs all of them."""
    result={}
    for k in goals:
        values={r.get(k) for r in matches}
        if len(values)==1 and None not in values and '' not in values:
            result[k]=next(iter(values))
    return result
