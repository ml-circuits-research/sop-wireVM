"""Build the client side only. Validation expressions are private to the generator.
Neither templates, goal categories nor validator outputs are inference features.
"""
from collections import Counter,defaultdict
from copy import deepcopy
from pathlib import Path
import csv,json,random,re,hashlib

from client_variation import TARGETS,PROPOSALS
from scenarios import Readings,Task,TRAIN_NAMES,frozen,WORK,TRAIN_FORMS
from wording_test import test,DEST,RESERVED
from course import expected,InvalidGoal

PLACE=re.compile(r'\b(?:[A-Z]+NAME|COLOUR)\b')
# Conservative positive evidence for the intended effect. When a directional argument
# can be reversed, require a clear relation. Only the synthetic customer's text is inspected.
INTENT={
 'group':r'(?=.*\b(?:group|cluster|bundle|combine|organize|collection|container)\b)(?:.*(?:named|called|as|labelled|labeled|under|group|into)\W+(?:the )?(?:new )?(?:group )?zname\b)',
 'add':r'\b(?:add|create|include|place|put|insert|generate|drop|need|want|draw|introduce|build)\b.*\bnode\b.*xname',
 'rename':r'\b(?:rename|change|replace|switch|call|name|update|swap|set|revise)\b.*xname\b.*\b(?:to|as|for|with|into|read)\W+yname\b',
 'colour':r'\b(?:make|paint|color|colour|change|switch|turn|use|set|apply|give|shade|fill|want|need|put|in)\b',
 'large':r'\b(?:larger|bigger|grow|increase|enlarge|expand|upscale|enlarged|scale up|size up)\b',
 'from':r'(?=.*\b(?:arrow|link|connection)\b).*\b(?:from|out of|starting at|beginning at|originating at)\s+(?:the )?colour\b',
 'to':r'(?=.*\b(?:arrow|link|connection)\b).*\b(?:to|toward|towards|into|at)\s+(?:the )?colour\b',
 'forward':r'\b(?:from|connect|link)\s+(?:the )?colour\b.*\b(?:to|towards?|into|at)\s+(?:the )?xname\b',
 'back':r'\b(?:from|connect|link)\s+(?:the )?xname\b.*\b(?:to|towards?|into|at)\s+(?:the )?colour\b',
 'correct':r'\b(?:redirect|reroute|switch|change|update|adjust|point|move|rewire|shift|direct|pointing|aim)\b.*\b(?:to|at|towards?|into)\s+xname\b',
 'label':r'(?=.*\b(?:arrow|link|connection)\b).*\b(?:label|name|tag|title|text|call|mark|write|read|labeled|labelled)\b',
 'answer_from':r'\b(?:source|origin|from|starts at)\b',
 'answer_to':r'\b(?:destination|target|end point|endpoint|ends at)\b',
 'which':r'\b(?:mean|meant|choose|pick|select|referring to|talking about)\s+(?:the )?(?:one )?(?:named )?xname\b',
 'direct':r'\b(?:from|connect|link)\s+(?:the )?xname\b.*\b(?:to|towards?|into|at)\s+(?:the )?yname\b',
 'social':r'\b(?:beautiful|nice|perfect|lovely|love|great|amazing|fantastic|awesome|excellent|good|wonderful|brilliant|impressive|happy|pleased)\b',
 'outside':r'\bpdf\b'}


def message_set(tasks):
    return {s[k] for t in tasks for s in t.turns for k in ('text','reply') if k in s}


def canonical(text):
    return ' '.join(re.findall(r'\w+',text.casefold()))


def reserved(text):
    return any(re.search(r'\b'+v+r'\w*',text,re.I) for v in RESERVED)


def pattern(text,task):
    slots={name for name,_ in task.nodes}
    for s in task.turns:
        slots.update(s['change'][1:])
    return canonical(re.sub(r'\b(?:'+'|'.join(re.escape(s) for s in sorted(slots) if s!='large')+r')\b','VALUE',text))


def families(text):
    return canonical(PLACE.sub('VALUE',text))


def collect():
    families_test={pattern(step[k],t) for t in test() for step in t.turns for k in ('text','reply') if k in step}
    old={canonical(form) for options in TRAIN_FORMS.values() for form in options}
    bins=defaultdict(list)
    audit=[]
    seen=set()
    for path in sorted(PROPOSALS.glob('*.json')):
        key=path.stem.split('-')[0]
        required=Counter(PLACE.findall(TARGETS[key]))
        for i,raw in enumerate(json.loads(path.read_text())):
            text=' '.join(raw.split())
            value=canonical(text)
            if not text or Counter(PLACE.findall(text))!=required or re.search(r'\d|\||\b(?:not|never|without|instead of)\b',text,re.I):
                why='parameters'
            elif reserved(text) or families(text) in families_test:
                why='reserved'
            elif value in old or value in seen:
                why='duplicate'
            elif not re.search(INTENT[key],text,re.I):
                why='uncertain meaning'
            elif key=='to' and re.search(r'\bfrom\b',text,re.I):
                why='direction'
            elif key in ('answer_from','answer_to','which') and re.search(r'\b(?:label|rename|write|read|text|spelling|name to|check)\b',text,re.I):
                why='reply'
            elif key=='social' and '?' in text:
                why='question'
            else:
                why='accepted'
                seen.add(value)
                bins[key].append(text)
            audit.append([path.stem,i,text,why])
    with (DEST/'client.csv').open('w') as h:
        csv.writer(h,lineterminator='\n').writerows([['batch','index','text','decision'],*audit])
    print(Counter(r[-1] for r in audit),{k:len(v) for k,v in bins.items()})
    return bins


def assemble():
    pool=collect()
    counts=Counter()
    used=Counter()
    r=random.Random(731)
    def phr(k,default,x='',y='',z='',shade=''):
        if not pool[k]:
            counts['backup']+=1
            return default
        if counts[k]%len(pool[k])==0:
            r.shuffle(pool[k])
        msg=pool[k][counts[k]%len(pool[k])]
        counts[k]+=1
        used[msg]+=1
        return msg.replace('XNAME',x).replace('YNAME',y).replace('ZNAME',z).replace('COLOUR',shade)
    tasks=[]
    original,_=frozen('train')
    for t in original:
        try:
            expected(t)
        except InvalidGoal:
            continue
        t=deepcopy(t)
        t.uid='varied-'+t.uid
        for s in t.turns:
            op,*a=s['change']
            if op=='arrow':
                by=[n for n,c in t.nodes if c==s['selector']]
                incoming=a[1] in by
                named=a[0] if incoming else a[1]
                matched=a[1] if incoming else a[0]
                q=s.get('question')
                key={'to':'from','from':'to'}.get(q,'back' if incoming else 'forward')
                s['text']=phr(key,s['text'],named,shade=s['selector'])
                if q:
                    s['reply']=phr('which' if q=='which' else 'answer_'+q,s['reply'],matched if q=='which' else named)
            elif op=='colour':
                s['text']=phr(op,s['text'],a[0],shade=a[1])
            else:
                s['text']=phr('correct' if op=='redirect' else op,s['text'],*a)
        tasks.append(t)
    for i in range(1792):
        a,b,d,z,title=r.sample(TRAIN_NAMES,5)
        nodes=[(a,'blue'),(b,'grey'),(d,'red')]
        r.shuffle(nodes)
        start=dict(text=phr('add',f'Add {z}.',z),change=['add',z])
        arrow=dict(text=phr('direct',f'Connect {a} to {b}.',a,b),change=['arrow',a,b])
        final=['social','outside','correct','large','rename','label','colour','group'][i%8]
        if final in ('social','outside'):
            step=dict(text=phr(final,'Export to PDF.' if final=='outside' else 'It looks good.'),change=['stop'])
        else:
            target={'correct':['redirect',d],'large':['large',d,'large'],'rename':['rename',d,title],
                    'label':['label',title],'colour':['colour',d,'green'],'group':['group',d,z,title]}[final]
            step=dict(text=phr(final,'',*target[1:],shade='green'),change=target)
        tasks.append(Task('contrast-'+str(i),'contrast-'+str(i//8),'contrast',nodes,[start,arrow,step]))
    assert not (message_set(tasks+original)&message_set(test()))
    assert not [x for x in message_set(tasks+original) if reserved(x)]
    data=dict(uses=dict(counts),distinct_forms=len(used),total=len(tasks),messages=len(message_set(tasks)))
    print(data,flush=True)
    (DEST/'generation.json').write_text(json.dumps(data))
    (DEST/'variations.json').write_text(json.dumps([vars(t) for t in tasks]))
    texts=sorted(message_set(tasks))
    inputs=dict(zip(texts,Readings('rvss').read(texts,jobs=8),strict=True))
    print('reader failures',sum(not v for v in inputs.values()),flush=True)
    (DEST/'training-inputs.json').write_text(json.dumps(inputs))


def additional():
    return [Task(**row) for row in json.loads((DEST/'variations.json').read_text())],json.loads(
            (DEST/'training-inputs.json').read_text())


if __name__=='__main__':
    assemble()
