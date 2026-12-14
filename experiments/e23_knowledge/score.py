"""Structural novelty and conservative evidence of topic binding, never a fluency score."""
import json,re,sys,hashlib
from collections import Counter,defaultdict
from functools import lru_cache
from study import examples,root,work,sources
from wirevm import sop

@lru_cache(maxsize=60000)
def key(circuit,shape=False):
    wires=sop.parse(circuit)
    order={w.id:i for i,w in enumerate(wires)}
    return tuple((w.type,tuple((k,t,order[v]-i if t==sop.REF else '*' if shape and t==sop.STR else v)
                               for k,t,v in w.slots)) for i,w in enumerate(wires))
def words(s):
    return tuple(re.findall("[a-z]+",s.lower()))
def signature(cs,shape=False):
    return tuple(key(c,shape) for c in cs)
def digest(sig):
    return hashlib.sha256(repr(sig).encode()).hexdigest()
def practice():
    sys.path.insert(0,str(root.parent/'e20_generalize'))
    from audit import social,practice as rows,shorten
    known=set()
    shapes=set()
    sentences=set()
    for d in social:
        for uid,ts in rows(d):
            for t in shorten([(uid,'train',ts)])[0][2]:
                if t['role']!='assistant':continue
                cs=t['circuits']
                sig=signature(cs)
                known.add(digest(sig))
                sentences.update(map(digest,sig))
                shapes.add(digest(signature(cs,True)))
    return [sorted(xs) for xs in (known,shapes,sentences)]
def reference():
    cache=work/'practice.json'
    if not cache.exists():cache.write_text(json.dumps(practice()))
    return list(map(set,json.loads(cache.read_text())))
def measure(path,items,index):
    known,shapes,sentences=[x.copy() for x in index]
    answers=defaultdict(set)
    cues=defaultdict(set)
    attrs=sources('objects')
    for d,k,uid,ts in examples():
        cs=ts[-1]['circuits']
        sig=signature(cs)
        known.add(digest(sig))
        sentences.update(map(digest,sig))
        shapes.add(digest(signature(cs,True)))
        answers[k,d].add(words(ts[-1]['text']))
        if d=='objects':cues[k].add(tuple(attrs[uid.split('-')[0]]['cue'].split()))
    if path.name.startswith(('pairs','switch','continue')):
        for d,k,uid,ts in examples(('dialog',)):
            cs=ts[-1]['circuits']
            known.add(digest(signature(cs)))
            shapes.add(digest(signature(cs,True)))
    rows=json.loads(path.read_text())
    results=defaultdict(Counter)
    full=set()
    novel=set()
    forms=set()
    newforms=set()
    for t,r in zip(items,rows,strict=True):
        k=t['subject']
        kind=t['kind']
        valid=bool(r.get('valid') and r['text'] and r.get('output'))
        if not valid:
            before=previous=set()
            for group in (kind,'all',kind+('_A' if t['rank']<=32 else '_B'),'first16' if t['rank']<=16 else 'rest'):
                results[group].update(n=1)
            continue
        cs=r['output']
        sig=signature(cs)
        ds=digest(sig)
        form=digest(signature(cs,True))
        full.add(ds)
        forms.add(form)
        if ds not in known:novel.add(ds)
        if form not in shapes:newforms.add(form)
        literals=[v.lower() for c in cs for w in sop.parse(c) for _,v in w.strings()]
        out=words(r['text'])
        hit={cue for cue in cues[k] if any(tuple(literals[i:i+len(cue)])==cue for i in range(len(literals)))}
        if t['turn']=='1':before=set()
        exact={d:int(out in answers[k,d]) for d in ('objects','wiki','humor')}
        trained=set(words(s) for s in r['sentences']) & (answers[k,'objects']|answers[k,'wiki'])
        if t['turn']=='1':previous=set()
        counts=dict(n=1,additional=int(bool(trained-previous)),both_objects=int(answers[k,'objects']<=trained),
                    successful_followup=int(bool(previous) and bool(trained-previous) and not (previous&trained)),
                    valid=1,subject=int(k in literals),text_subject=int(k in out),
                    cue=int(k in literals and bool(hit)),fresh_cue=int(k in literals and bool(hit-before)),
                    two_cues=int(k in literals and len(hit)>=2),two_facts=int(len(trained)>=2),
                    exact=int(any(exact.values())),**exact,novel=int(ds not in known),novel_structure=int(form not in shapes),
                    joined=int(ds not in known and len(sig)>1 and all(digest(c) in sentences for c in sig)))
        for group in (kind,'all','first16' if t['rank']<=16 else 'rest'):results[group].update(counts)
        results[kind+('_A' if t['rank']<=32 else '_B')].update(counts)
        before=hit
        previous=trained
    return dict(unique=len(full),novel=len(novel),shapes=len(forms),novel_shapes=len(newforms),groups=results)
if __name__=='__main__':
    idx=reference()
    panel=json.loads((root/'panel.json').read_text())
    allrows={}
    for path in sorted(work.glob('*-*.json')):
        if path.stem.rsplit('-',1)[-1] not in ('spacy','rvss'):continue
        result=measure(path,panel,idx)
        allrows[path.stem]=result
        if path.stem.endswith('rvss'):
            g=result['groups']
            print(path.stem,result['unique'],result['novel'],result['shapes'],result['novel_shapes'],*[g['all'][k] for k in ('subject','cue','two_cues','two_facts','exact','humor')],flush=True)
    (root/'results.json').write_text(json.dumps(allrows,indent=1)+'\n')
