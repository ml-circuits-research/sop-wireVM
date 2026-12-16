"""Ask independent Pworker writers to vary the framing, vocabulary and syntax of real requests."""
import sys
from writers import *
from diversity import core
from collections import defaultdict

ANGLES="""Each input is [the actual request, operations for disambiguation only, examples to AVOID repeating]. Create radically different but realistic ways people would ask for the SAME outcome in a live diagram editor or conversation. Imagine independent English speakers. Surprise us with unusual but clear wording, including colloquial spoken English, terse keyboard or voice instructions, a request phrased as a problem, a desired visual result, another participant's point of view, a verb instead of a noun, or a different grammatical subject. Include the normal synonyms people actually use as well. Where an expression would be unnatural, skip it.
Most alternatives should NOT keep the sentence frame or share the main verb with the original. Rotate which element is mentioned first. Think of the action in terms of its effects. If there is a direction, try expressing the identical direction from the receiver's perspective, including explicitly naming what arrives from where. In this editor connecting one node to another creates a directed arrow, so don't limit yourself to the verb connect. Never flip source and destination. Preserve the requested operation, order, quantities, scope, attachment, roles, prior references and every variable. Do not invent diagram content, speech, user preferences, other actions or a backstory. Preserve a question as a question in social conversation. Do not say the operation code or use programming notation. No metacommentary or contrived metaphors. No repeated sentence with one cosmetic change.
"""

def frames(engine,rows,count):
    text=RULES+ANGLES+f'Give up to {count} creative expressions per input, one line of alternatives for each ID.\n'
    text+='\n'.join(str(i)+' '+json.dumps([r['text'],[t.split('.',1)[1] for t in r['tools']],r['avoid']],ensure_ascii=False)
                     for i,r in enumerate(rows,1))
    resp=call(engine,text,min(7900,1800+sum(count*(11+len(r['text'])//3) for r in rows)),temperature=.91)
    if not resp.get('response',{}).get('choices'):
        print(engine,'failed',resp.get('status'),flush=True)
        return False
    answers=parse_lines(content(resp),len(rows))
    if resp['response']['choices'][0].get('finish_reason')=='length':
        for r in reversed(answers):
            if r:r.pop();break
    clean=[]
    for r,variants in zip(rows,answers,strict=True):
        seen={core(x) for x in [r['text'],*r['avoid']]}
        selected=[]
        for t in valid({'text':r['text']},variants):
            v=core(t)
            if not v or v in seen or re.search(r'\b(?:draw-|dialog-|tool\.)',t):continue
            selected.append(t)
            seen.add(v)
        clean.append(dict(id=r['id'],original=r['text'],text=selected,n=r['n'],kind=r['kind']))
    batch=dict(engine=engine,raw=resp['id'],job=resp['job'],rows=clean,framing=True)
    # Separate inbox until a judge can inspect the control tests and the alternatives.
    save(HOME/('framing-next' if '--fresh' in sys.argv else 'framing')/(resp['id']+'.json.gz'),batch)
    print(engine,resp['id'][:10],len(rows),'groups',sum(len(r['text']) for r in clean),'new wordings',flush=True)
    return any(answers)

def tasks():
    old=defaultdict(set)
    for p in (HOME/'checked').glob('*.gz'):
        v=read(p)
        for r in read(HOME/'candidates'/p.name)['rows']:
            old[r['id']].update(t for j,t in enumerate(r['text'],1) if j not in v['verdicts'][r['id']])
    encountered=set()
    for r in groups():
        k=(tuple(r['tools']),core(r['text']))
        if k in encountered:continue
        encountered.add(k)
        avoid=sorted(old[r['id']],key=lambda t:(len(t),t))[:5]
        yield dict(r,avoid=avoid)

if __name__=='__main__':
    engines=sys.argv[1].split(',')
    a,b,size,n=map(int,sys.argv[2:6])
    if '--fresh' in sys.argv:
        pending=[r for r in tasks() if r['kind']=='editor' and not r['avoid']]
        # Stratify by operation set rather than sampling thousands of one kind first.
        families=defaultdict(deque)
        for row in pending:families[tuple(row['tools'])].append(row)
        ranked=[]
        while len(ranked)<b and families:
            for family in sorted(families):
                ranked.append(families[family].popleft())
                if not families[family]:del families[family]
        data=ranked[a:b]
    else:data=list(tasks())[a:b]
    if '--pilot' in sys.argv:
        data=data*len(engines)
    todo=deque(data)
    print(len(todo),'sources',flush=True)
    lock=threading.Lock()
    def consume(engine):
        errors=0
        while errors<2:
            with lock:
                if not todo:return
                batch=[todo.popleft() for _ in range(min(size,len(todo)))]
            errors=0 if frames(engine,batch,n) else errors+1
            if '--pilot' in sys.argv:return
    with ThreadPoolExecutor(len(engines)) as pool:list(pool.map(consume,engines))
    if todo:raise RuntimeError('unfinished '+str(len(todo)))
