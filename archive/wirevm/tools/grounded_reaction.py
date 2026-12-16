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


def signature(segment,root,shift=False):
    """Keep edge names, repeated keys, node sharing and outgoing relation wires."""
    seen = {}
    graph = {w.id:w for w in segment}
    def walk(w):
        if w.id in seen:
            return ('back',seen[w.id])
        seen[w.id] = len(seen)
        slots = []
        for role,kind,value in w.slots:
            if kind==REF:
                value = walk(graph[value])
            elif kind==STR:
                value = value.casefold()
                if shift:
                    value = focus.PERSON.get(value,value).casefold()
            slots.append((role,kind,value))
        extra = [walk(rel) for rel in segment if rel.type=='syntax.relation' and rel.get('from')==w.id]
        return w.type,tuple(slots),tuple(extra)
    return walk(root),set(seen)


def verified(segment,root,sop):
    """The nested proposition must exactly recover the source, modulo speaker shift."""
    original,seen = signature(segment,root,True)
    if len(seen)!=len(segment):
        return False
    generated = parse(sop)
    for w in generated:
        if w.type!='syntax.clause' or w.get('form')!='declarative':
            continue
        tree,used = signature(generated,w)
        if tree==original and len(used)<len(generated) and any(
                link.get('to')==w.id and link.get('from') not in used
                for link in generated if link.type=='syntax.relation'):
            return True
    return False


def wording(segment,prefix,surfaces):
    original = surfaces.renderer().decode(serialize(segment))[0]
    parts = TOKEN.findall(original)
    if not parts or parts[0].casefold() not in SPEAKER or original.endswith('?'):
        return
    literals = Counter(x.casefold() for w in segment for _,x in w.strings())
    if Counter(x.casefold() for x in parts)!=literals:
        return
    tail = TOKEN.sub(lambda m:focus.PERSON.get(m[0].casefold(),m[0]),original.rstrip('.!'))
    return prefix+' '+tail[:1].lower()+tail[1:]+'.'


def offer(vm,policy,act,recent):
    """The parent already chose a speech act. Optionally realize it with a cited clause."""
    tone = dict(policy['tone_families']).get(act)
    if not tone and act not in ('ack','understand'):
        return
    turn = next(iter(vm.wmem.values()))
    sentences = conversation.clauses(vm.wmem,turn)
    if (not tone and len(sentences)<2) or any(context_tone.contrast(s) for s in sentences):
        return
    if any(w.get('form') in ('interrogative','imperative') for s in sentences for w in s):
        return
    cue = vm.proof.get('appraisal',{})
    if tone and cue.get('sign')!=tone:
        return
    if not tone and cue:
        return
    evidence = vm.proof['binding_check'] = dict(status='unavailable',act=act)
    candidates = []
    for k,segment in enumerate(sentences):
        root = anchor(segment)
        if root is None or (tone and k!=cue.get('sentence')):
            continue
        p = probabilities(policy['binding_weights'],segment,k,len(sentences))[1:]
        i = int(p.argmax())
        family = str(policy['binding_signs'][i])
        if family!=(tone or 'neutral'):
            evidence['status'] = 'other-family'
            continue
        if p[i]<policy['binding_limits'][i]:
            evidence['status'] = 'below-threshold'
            continue
        candidates.append((float(p[i]),k,root,family))
    if not candidates:
        return
    strength,k,root,family = max(candidates)
    evidence.update(family=family,score=strength,clause=root.id,turn=turn.id,sentence=k)
    intro = next((str(s) for name,s in policy['binding_intros']
                  if name==family and not any(t.startswith(str(s)+' ') for t in recent)),None)
    if not intro:
        evidence['status'] = 'recent'
        return
    surfaces = vm.kb['certified']
    text = wording(sentences[k],intro,surfaces)
    if not text or text in recent:
        evidence['status'] = 'render'
        return
    surface = surfaces.get(text)
    if not surface or surface.get('output')!=text or not verified(sentences[k],root,surface['sop']):
        evidence['status'] = 'uncertified'
        return
    evidence.update(status='verified',prefix=intro,text=text)
    return text


def realize(vm,src):
    """Recheck the source carried by reflect before emitting a ready wire."""
    from .. import Refused
    proof = vm.proof['binding_check']
    header = vm.wmem[src.get('turn')]
    part = conversation.clauses(vm.wmem,header)[proof['sentence']]
    root = anchor(part)
    text = proof['text']
    surfaces = vm.kb['certified']
    if (not root or header.id!=proof['turn'] or root.id!=proof['clause']
            or text!=wording(part,proof['prefix'],surfaces)
            or not verified(part,root,surfaces[text]['sop'])):
        raise Refused('unverified clause reflection')
    vm.proof['source'] = (header.id,root.id,'reflection')
    return text
