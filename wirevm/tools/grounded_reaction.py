"""Evidence for binding a chosen reaction to the user's own proposition."""
import re,zlib
from collections import Counter
import numpy as np
from .. import parse,serialize
from ..sop import STR,REF
from . import context_tone,conversation,focus,session
from .followup import ROLES

SPACE = 65536
TOKEN = re.compile(r"[a-zA-Z]+|'[a-zA-Z]+")
SPEAKER = ROLES['subject'].intersection(focus.PERSON)


def anchor(segment):
    """Conservative reflection of a single unqualified assertion."""
    if not segment or any(w.type not in ('syntax.clause','syntax.nominal','syntax.relation') for w in segment):
        return
    index = {w.id:w for w in segment}
    roots = [c for c in segment if c.type=='syntax.clause' and c.get('form')!='nonfinite']
    if len(roots)!=1:
        return
    root = roots[0]
    subject = index.get(root.get('subject'))
    if (root.get('form')!='declarative' or not root.get('verb') or not subject or subject.all('dependent')
            or subject.get('head','').lower() not in SPEAKER):
        return
    if (not context_tone.allowed(segment) or context_tone.contrast(segment)
            or focus.tokens(segment)&focus.WORDS['listener']):
        return
    terms = [s for w in segment for _,s in w.strings()]
    if not 3<=len(terms)<=16 or any(not TOKEN.fullmatch(t) for t in terms):
        return
    if any(w.all('discourse') or (w!=root and w.get('subject')) for w in segment):
        return
    return root


def features(segment,k,n):
    terms = ['bias','position:'+str(min(k,3)),'remaining:'+str(min(n-k-1,3))]
    prev = ''
    for w in segment:
        tag = w.get('form',w.type)
        terms.append('node:'+tag)
        for role,s in w.strings():
            token = s.casefold()
            terms.extend(['term:'+token,role+'='+token,tag+'/'+role+'='+token])
            if prev:
                terms.append('pair:'+prev+'/'+token)
            prev = token
        if w.type=='syntax.clause':
            terms.append('refs:'+tag+','.join(key for key,ref in w.refs()))
    return sorted({zlib.crc32(term.encode())%SPACE for term in terms})


def probabilities(table,segment,k,n):
    ids = features(segment,k,n)
    logits = table[ids].sum(axis=0,dtype=np.float64)
    weights = np.exp(logits-logits.max())
    return weights/weights.sum()
