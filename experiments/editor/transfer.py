"""Historical diagnostic. English pattern matches supplied both inclusion and weak labels."""
from collections import Counter,defaultdict
from shared import *
from wirevm.tools.editor_scene import INK
import sys

SRC=Path('../webmeet-dataset/syntax/eval/nlu/magicbrush')
FOLDER=SPEC.parent/'transfer' if DIALOGUE else HERE/'varied'/'transfer'
FROZEN=HERE/'varied'/'transfer'/'frozen.json'
FOLDER.mkdir(parents=True,exist_ok=True)
CACHE=Path(os.environ['DR'])/'varied'/'transfer.json.gz'
NOUN=r'[a-z][a-z-]*(?: [a-z][a-z-]*){0,2}'
COLOUR='|'.join(sorted(INK))
ARTICLE=r'(?:(?:the|a|an) )?'
PREFIX=r'(?:(?:please|can you|could you|i want to|i would like to) )?'
SUFFIX=r'(?: please)?[.!?]*'
PATTERNS=[
 ('delete',rf'(?:remove|erase|delete|take away|take out|get rid of|eliminate) {ARTICLE}({NOUN})'),
 ('colour',rf'(?:make|colour|color|paint|turn|change) {ARTICLE}({NOUN}) (?:to |into |all )?({COLOUR})'),
 ('colour',rf'(?:change|set) (?:the )?colou?r of {ARTICLE}({NOUN}) (?:to |into )?({COLOUR})'),
 ('colour',rf'(?:change|set) {ARTICLE}({NOUN})(?:\'s)? colou?r to ({COLOUR})'),
]


def magic():
    for path in sorted(SRC.glob('*.csv')):
        for i,r in enumerate(csv.DictReader(path.open()),1):
            text=r['text']
            uid=f'{path.stem}.{i}'
            for op,pattern in PATTERNS:
                m=re.fullmatch(PREFIX+pattern+SUFFIX,text.strip(),re.I)
                if not m:continue
                label=m[1].lower()
                if re.search(r'\b(?:to|into|on|at|in|of|and|is|with|from|by|out|it|that|this|all|his|her|its|their|these|those|have)\b',label):continue
                colour=m[2].lower() if op=='colour' else ''
                yield uid,text,label,colour
                break



def paired(seed=735295, reserved=()):
    """Change exactly one early observation in each pair. No future reply enters the history."""
    rng=random.Random(seed)
    def label():
        return ''.join(rng.choice('bdfklmnprstv')+rng.choice('aeiou') for _ in range(3)).title()
    for axis in ['selection','user','assistant']:
        for i in range(40):
            words=[]
            while len(words)<8:
                s=label()
                if s not in words and s not in reserved:words.append(s)
            labels=words[:4]
            selected,other,a,b=rng.sample(labels,4)
            colour=rng.choice('red orange purple green blue'.split())
            phrases=[rng.choice(opts) for opts in [
                ['Select {}.', 'Select the node named {}.', 'Click on {}.'],
                ['My name is {}.', 'Call me {}.', 'I am {}.'],
                ['Your name is {}.', 'I will call you {}.', 'You are {}.'],
                ['Make it {}.', 'Change its colour to {}.', 'Paint it {}.'],
                ['Undo.', 'Undo that.'],['Redo.', 'Redo it.'],
                ['Connect {} to {}.', 'Draw an arrow from {} to {}.'],
                ['Delete {}.', 'Remove {}.'],
                ['What is my name?', 'Who am I?'],
                ['Undo.', 'Undo that.'],['Redo.', 'Redo it.'],
                ['What is your name?', 'Who are you?']]]
            for j in range(2):
                target=other if j and axis=='selection' else selected
                user=words[4+int(j and axis=='user')]
                assistant=words[6+int(j and axis=='assistant')]
                args=[(target,),(user,),(assistant,),(colour,),(),(),(a,b),(b,),(),(),(),()]
                yield dict(key=f'{axis}-{i}',side=j,axis=axis,labels=labels,target=target,user=user,
                           assistant=assistant,colour=colour,a=a,b=b,
                           texts=[p.format(*arg) for p,arg in zip(phrases,args)])


def pack(data):
    return json.dumps(data,separators=(',',':'),sort_keys=True).encode()


def start(d):
    return Session.start(Canvas.initial([(name,'grey') for name in d['labels']]))


def freeze():
    assert VARIED and not DIALOGUE and SRC.is_dir()
    train=set()
    for ep in episodes(('train',)):
        train.update(normalized(r['text']) for r in ep)
    cases=[]
    matches=list(magic())
    seen=set()
    nouns=sorted(set(q[2] for q in matches))
    skipped=Counter()
    for uid,text,label,colour in matches:
        key=normalized(text)
        if key in train or key in seen:
            skipped['training' if key in train else 'duplicate']+=1
            continue
        if colour=='grey' or re.search(r'\b(other|one|between)\b',label):
            skipped['no-op or ambiguous']+=1
            continue
        seen.add(key)
        options=[n for n in nouns if not set(label.split()).intersection(n.split())]
        y,z=random.Random(uid).sample(options,2)
        for i in range(3):
            labels=[y,z]
            labels.insert(i,label)
            cases.append(dict(key=uid,side=i,labels=labels,target=label,colour=colour,texts=[text],
                              axis='colour' if colour else 'delete'))
    cases.extend(paired())
    for c in cases:start(c)
    texts=sorted({t for c in cases for t in c['texts']})
    reader=Readings('rvss')
    syntax=dict(zip(texts,reader.read(texts,jobs=4)))
    blob=pack(dict(cases=cases,syntax=syntax))
    counts=Counter(d['axis'] for d in cases if not d['side'])
    sources={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(SRC.glob('*.csv'))}
    stats=dict(sha256=sha256(blob).hexdigest(),inputs=counts,reader=reader.cache_key,
               unreadable=sum(not v for v in syntax.values()),sources=sources,
               raw=sum(sum(1 for _ in csv.DictReader(p.open())) for p in SRC.glob('*.csv')),
               matched=len(matches),removed=skipped,
               human=[d['key'] for d in cases if len(d['texts'])==1 and not d['side']])
    FOLDER.mkdir(parents=True,exist_ok=True)
    manifest=FOLDER/'frozen.json'
    if manifest.exists() and json.loads(manifest.read_text())!=stats:
        raise RuntimeError('Frozen cases changed')
    CACHE.write_bytes(gzip.compress(blob,mtime=0))
    manifest.write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n')
    print(counts,stats['unreadable'],skipped,stats['sha256'])



def reference(d):
    board=start(d).scene
    by_name={o.label:o for o in board.nodes()}
    item=by_name[d['target']]
    if not d['colour']:
        return [board.delete(item)[0]]
    painted=board.changed(replace(item,colour=d['colour']))[0]
    if len(d['texts'])==1:return [painted]
    linked=painted.add('edge','',start=by_name[d['a']].id,end=by_name[d['b']].id)[0]
    fewer=linked.delete(by_name[d['b']])[0]
    return [board,board,board,painted,board,painted,linked,fewer,fewer,linked,fewer,fewer]


def judge(d,n,before,out,gold):
    s=out.session
    ok=bool(out.response.strip()) and not (out.error or s.pending)
    exact=ok and (s.scene.objects,s.scene.bars)==(gold.objects,gold.bars)
    if len(d['texts'])==1:return exact,exact
    if n<3:
        exact=exact and s.focus==next(o.id for o in gold.objects if o.label==d['target'])
    if n==1 or n==2:
        role='user' if n==1 else 'assistant'
        exact=exact and any(k==role and normalized(v)==normalized(d[role]) for k,v,_ in s.names)
    if n in (8,11):
        role='user' if n==8 else 'assistant'
        recalled=ok and normalized(out.response)==normalized(d[role])
        return exact and recalled,recalled
    if n==3:
        # Credit the delayed reference even if an unrelated edit failed.
        target=next((o for o in before.scene.nodes() if o.label==d['target']),None)
        local=ok and target is not None and target.colour!=d['colour'] and (
            before.scene.changed(replace(target,colour=d['colour']))[0].objects==s.scene.objects
            and before.scene.bars==s.scene.bars)
        return exact and local,local
    return exact,None


def test(mode):
    from play import Gemma,Wires,Request,Outcome
    stamp=json.loads(FROZEN.read_text())['sha256']
    blob=gzip.decompress(CACHE.read_bytes())
    assert sha256(blob).hexdigest()==stamp
    data=json.loads(blob)
    cases=data['cases']
    gold=[reference(d) for d in cases]
    m=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    states=list(map(start,cases))
    logs=[[] for _ in cases]
    for n in range(max(map(len,gold))):
        active=[i for i,d in enumerate(cases) if n<len(d['texts'])]
        for pos in range(0,len(active),48):
            chunk=active[pos:pos+48]
            req=[]
            for i in chunk:
                text=cases[i]['texts'][n]
                req.append(Request(states[i],text,data['syntax'][text]))
            valid=[q for q in req if q.syntax]
            got=iter(m.run(valid) if valid else [])
            for i,q in zip(chunk,req):
                y=next(got) if q.syntax else Outcome(q.session,[],error='reader')
                hit,local=judge(cases[i],n,q.session,y,gold[i][n])
                states[i]=y.session
                logs[i].append(dict(hit=hit,local=local,reply=y.response,problem=y.error,
                                    calls=[str(w) for w in y.calls]))
        print('turn',n+1,'complete',flush=True)
    (WORK/(mode+'-transfer.json.gz')).write_bytes(gzip.compress(pack(logs),mtime=0))
    keyed=defaultdict(lambda:defaultdict(list))
    result={}
    for d,run in zip(cases,logs):
        axis=d['axis']
        step={'selection':3,'user':8,'assistant':11}.get(axis,0)
        keyed[axis][d['key']].append((all(t['hit'] for t in run),run[step]['local'],run))
    for axis,groups in keyed.items():
        col=list(groups.values())
        runs=[z for group in col for z in group]
        result[axis]=dict(groups=len(col),runs=len(runs),
                          each_turn=[sum(r[i]['hit'] for _,_,r in runs) for i in range(len(runs[0][2]))],
                          complete=sum(h for h,_,_ in runs),
                          complete_groups=sum(all(h for h,_,_ in g) for g in col),
                          paired_probe=sum(all(l for _,l,_ in g) for g in col),
                          probe_by_side=[sum(g[j][1] for g in col) for j in range(len(col[0]))])
    stats=dict(data=stamp,model=mode,training=fingerprint(),results=result)
    version='dialogue' if DIALOGUE else ('varied' if VARIED else 'base')
    (FOLDER/(version+'-'+mode+'.json')).write_text(json.dumps(stats,indent=2)+'\n')
    print(version,mode,result)



def scripted():
    # Positive control. Force legal calls using the task annotations, never as policy input.
    from types import SimpleNamespace
    data=json.loads(gzip.decompress(CACHE.read_bytes()))
    counts=Counter()
    for d in data['cases']:
        session=start(d)
        for n,(text,gold) in enumerate(zip(d['texts'],reference(d),strict=True)):
            vm=session.begin(data['syntax'][text])
            try:
                if len(d['texts'])==1:
                    if d['colour']:paint(vm,obj(vm,d['target']),'colour',d['colour'])
                    else:do(vm,'delete',target=obj(vm,d['target']))
                elif n==0:do(vm,'select',target=obj(vm,d['target']))
                elif n in (1,2):
                    role='user' if n==1 else 'assistant'
                    if DIALOGUE:
                        key,=do(vm,'dialog-field',subject='party.'+role,field='field.name')
                        do(vm,'dialog-write',address=key,value=literal(vm,d[role]))
                    else:do(vm,'dialog-name',owner='p.'+role,name=literal(vm,d[role]))
                elif n==3:paint(vm,vm.focus,'colour',d['colour'])
                elif n in (4,5,9,10):do(vm,'undo' if n in (4,9) else 'redo',revision=vm.revision)
                elif n==6:link(vm,obj(vm,d['a']),obj(vm,d['b']))
                elif n==7:do(vm,'delete',target=obj(vm,d['b']))
                elif DIALOGUE:
                    key,=do(vm,'dialog-field',subject='party.'+('user' if n==8 else 'assistant'),field='field.name')
                    result,=do(vm,'dialog-read',address=key)
                    do(vm,'dialog-report',finding=result)
                else:do(vm,'dialog-recall',owner='p.'+('user' if n==8 else 'assistant'))
                result=close(vm)
                out=SimpleNamespace(response=vm.response,error='',session=result)
                ok,_=judge(d,n,session,out,gold)
                assert ok,(d,n,session,vm.response,result,gold)
                session=result
            except Refused as e:
                counts[f'{d["axis"]} first failure {n+1}: {e}']+=1
                break
        else:
            counts[d['axis']+' complete']+=1
    (FOLDER/('scripted-'+('dialogue' if DIALOGUE else ('varied' if VARIED else 'base'))+'.json')).write_text(json.dumps(counts,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    if CIRCUITS:
        raise SystemExit('Grammar-labelled cases are ineligible for the circuits evaluation')
    if sys.argv[1]=='inventory':
        for entry in magic():print(*entry,sep=' | ')
    elif sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='scripted':scripted()
    else:test(sys.argv[1])
