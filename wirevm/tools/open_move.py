"""E76 diagnostic only. Infer user dialogue acts from SOP readings and a prior system action."""
from functools import lru_cache
import zlib
import numpy as np
from .. import parse

BINS = 16384


def bucket(x):
    return zlib.crc32(x.encode())%BINS


@lru_cache(maxsize=50000)
def sentence(sop,lexical=False):
    wires = parse(sop)
    graph = {w.id:w for w in wires}
    values = []
    previous = ''
    for w in wires:
        tag = w.get('form',w.type)
        if not lexical:
            values.append('node/'+tag)
        for key,literal in w.strings():
            token = literal.casefold()
            values.append('w/'+token)
            if not lexical:
                values.append(tag+'/'+key+'/'+token)
            if previous:
                values.append('pair/'+previous+' '+token)
            previous = token
        if lexical:
            continue
        for role,ref in w.refs():
            target = graph.get(ref)
            if target:
                values.append(tag+'/'+role+'/'+target.type)
                if w.get('verb') and target.get('head'):
                    values.append('/'.join([w.get('verb').casefold(),role,target.get('head').casefold()]))
    return tuple(sorted({bucket(v) for v in values}))


def features(circuits,system_acts=(),lexical=False):
    if not circuits or not all(circuits):
        return []
    active = {i for sop in circuits for i in sentence(sop,lexical)}
    active.update(bucket('previous-system/'+act) for act in system_acts)
    return sorted(active)


def predict(weights,circuits,system_acts=()):
    ids = features(circuits,system_acts,lexical=bool(weights.get('lexical',False)))
    if not ids:
        return ''
    vector = weights['table'][ids].astype(np.float32).sum(axis=0)
    hidden = np.maximum(0,weights['hidden'].astype(np.float32)@vector+weights['first_bias'])
    logits = weights['output'].astype(np.float32)@hidden+weights['last_bias']
    return str(weights['names'][int(logits.argmax())])
