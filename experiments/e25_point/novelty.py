"""Novel compositions relative to every input AND target of the matched predictor run."""
from panel import work,root,base,sessions,norm
from wirevm.sop import parse,REF,STR
from collections import Counter
from functools import lru_cache
import json,pickle,sys,hashlib
sys.path.insert(0,str(root.parent/'e18_topics'))
from questions import social,practice
from brief import shorten

def inputs():
    path=base/'e16/selected.jsonl'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads((root.parent/'e16_transfer/selection.json').read_text())['sha256']
    with path.open() as f:
        for line in f:yield json.loads(line)[-2:]
    for domain in social:
        for _,_,ts in shorten([(uid,'train',ts) for uid,ts in practice(domain)]):yield ts

@lru_cache(60000)
def features(c):
    wires=parse(c)
    idx={w.id:i for i,w in enumerate(wires)}
    flat=[];ordered=[];edges=[];shapes=[];combinations=[]
    for i,w in enumerate(wires):
        # Preserve repeated keys. Ignore all IDs, even relative offsets, for local novelty.
        flat.append((w.type,tuple((k,t,'' if t==REF else v.casefold()) for k,t,v in w.slots)))
        shapes.append((w.type,tuple((k,t,'' if t in (STR,REF) else v) for k,t,v in w.slots)))
        ordered.append((w.type,tuple((k,t,idx[v]-i if t==REF else v.casefold()) for k,t,v in w.slots)))
        terms=[(k,v.casefold()) for k,v in w.strings()]
        for j,t in enumerate(terms):
            for other in terms[j+1:]:combinations.append((w.type,t,other))
        for key,dest in w.refs():
            other=wires[idx[dest]]
            for k,v in terms:
                for l,r in other.strings():
                    edges.append((w.type,k,v,key,other.type,l,r.casefold()))
    return dict(wire=flat,shape=shapes,circuit=[tuple(ordered)],literal_pair=combinations,edge=edges)

def build():
    counts=Counter()
    known={k:set() for k in ('wire','shape','circuit','literal_pair','edge','sentence','reply')}
    for turns in inputs():
        counts['items']+=1
        for t in turns:
            known['reply'].add(norm(t['text']))
            for s,c in zip(t['texts'],t['circuits'],strict=True):
                known['sentence'].add(norm(s))
                data=features(c)
                for k,values in data.items():known[k].update(values)
                counts['wires']+=len(data['wire'])
                if t['role']=='assistant':counts['targets']+=len(data['wire'])
    print(counts,{k:len(v) for k,v in known.items()},flush=True)
    assert counts==dict(items=189513,wires=3533385,targets=1594773)
    with (work/'seen.pkl').open('wb') as f:pickle.dump(known,f)

def grade(tag,known):
    assert '-mix-' in tag and ('9492' in tag or '2000' in tag)
    outputs=json.loads((work/(tag+'-free.json')).read_text())
    examples=[]
    result={}
    unique={}
    for (domain,uid,users),(label,key,answers) in zip(sessions(),outputs,strict=True):
        assert (domain,uid)==(label,key)
        by=result.setdefault(domain,Counter())
        for j,(u,r) in enumerate(zip(users,answers,strict=True)):
            if r['status']!='complete' or not norm(r['text']):continue
            parts={'reply':[norm(r['text'])],'sentence':[norm(s) for s in r['sentences']]}
            for c in r['circuits']:
                for k,v in features(c).items():parts.setdefault(k,[]).extend(v)
            new={k:[x for x in vs if x not in known[k]] for k,vs in parts.items()}
            for k,vs in parts.items():
                unique.setdefault((domain,k),set()).update(new[k])
                by[k]+=len(vs)
                by['new_'+k]+=len(new[k])
                by['with_new_'+k]+=bool(new[k])
            if any(new.values()):
                examples.append([domain,uid,j,u['text'],r['text'],{k:v for k,v in new.items() if v and k!='circuit'}])
    for (d,k),v in unique.items():result[d]['distinct_new_'+k]=len(v)
    (work/(tag+'-examples.json')).write_text(json.dumps(examples))
    (root/(tag+'-novelty.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(tag,result['soda'],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:
        with (work/'seen.pkl').open('rb') as f:known=pickle.load(f)
        for tag in sys.argv[1:]:grade(tag,known)
