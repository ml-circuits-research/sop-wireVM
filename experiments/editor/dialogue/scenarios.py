"""A simulator specifies desired facts and edits. Only the policy sees the resulting public input."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import csv,random

HERE=Path(__file__).parent
REL={r['category']:r for r in csv.DictReader((HERE/'relations.csv').open())}
KINDS={role:k for k,r in REL.items() for split in ('train','dev','test') for role in r[split].split()}
VALUES={r['field']:list(dict.fromkeys(r['values'].split())) for r in csv.DictReader((HERE/'values.csv').open())}
FAMILIES=('profile','roles','events','revision','questions','lookup','mixed','confusion')
PREDICATES={
    'person':'city work hobby likes feeling goal activity age',
    'animal':'colour age likes',
    'object':'colour name place',
    'event':'time place companion cause',
    'group':'name city activity',
    'activity':'time place companion',
    'place':'name colour',
    'concept':'type name'}


@dataclass(frozen=True)
class Goal:
    text: str
    action: str
    subject: str=''
    field: str=''
    value: str=''
    via: str=''


def subject(key):
    root,*rel=key.split('/')
    if not rel:return 'I' if key=='user' else 'you'
    return ('my ' if root=='user' else 'your ')+rel[0]


def sentence(rng,who,field,value,question,unseen):
    own={'I':'my','you':'your','she':'her','he':'his','it':'its'}.get(who,who+"'s")
    be={'I':'am','you':'are'}.get(who,'is')
    s='' if who in ('I','you') else 's'
    do='do' if not s else 'does'
    variants={
    'name':([f'{own} name is {value}',f'{who} {be} called {value}',f'{who} {be} named {value}',f'{own} name happens to be {value}'],
            [f'what is {own} name',f'what {be} {who} called',f'do you remember {own} name',f'can you recall {own} name']),
    'city':([f'{who} live{s} in {value}',f'{own} home is in {value}',f'{who} {be} based in {value}',f'{value} is {own} home city'],
            [f'where {do} {who} live',f'what is {own} home city',f'where {be} {who} based',f'which city {do} {who} live in']),
    'work':([f'{who} work{s} as an {value}' if value[:1].lower() in 'aeiou' else f'{who} work{s} as a {value}',
             f'{own} job is {value}',f"{who} {be} {'an' if value[:1].lower() in 'aeiou' else 'a'} {value}"],
            [f'what is {own} job',f'what {do} {who} do for work',f'what {do} {who} do for a living']),
    'hobby':([f'{own} hobby is {value}',f'{value} is {own} hobby',f'{who} enjoy{s} {value} as a hobby'],
             [f'what is {own} hobby',f'what {do} {who} do for fun',f'can you tell me {own} hobby']),
    'likes':([f'{who} like{s} {value}',f'{who} love{s} {value}',f'{who} {be} fond of {value}'],
             [f'what {do} {who} like',f'what {do} {who} love',f'what {be} {who} fond of']),
    'feeling':([f'{who} feel{s} {value}',f'{who} {be} feeling {value}',f'right now {who} {be} {value}'],
               [f'how {do} {who} feel',f'how {be} {who} feeling',f'what is {own} mood']),
    'colour':([f'{who} {be} {value}',f'{own} colour is {value}',f'{own} color is {value}'],
              [f'what colour {be} {who}',f'what is {own} color',f'can you recall {own} colour']),
    'age':([f'{who} {be} {value} years old',f'{own} age is {value}',f'{who} just turned {value}'],
           [f'how old {be} {who}',f'what is {own} age',f'do you remember {own} age']),
    'goal':([f'{who} want{s} to {value}',f'{who} hope{s} to {value}',f'{own} goal is to {value}'],
            [f'what {do} {who} want to do',f'what is {own} goal',f'what {be} {who} hoping to do']),
    'place':([f'{who} {be} in {value}',f'{own} location is {value}',f'{who} {be} over in {value}'],
             [f'where {be} {who}',f'what is {own} location',f'in which city {be} {who}']),
    'time':([f'{who} is on {value}',f'{who} is scheduled for {value}',f'{value} is the day of {who}'],
            [f'when is {who}',f'what day is {who}',f'which day is {who} scheduled for']),
    'companion':([f'{who} is with {value}',f'{value} is joining me for {who}',f'{value} will be at {who} with me'],
                 [f'who is {who} with',f'who is joining me for {who}',f'who will be with me at {who}']),
    'cause':([f'{who} was delayed by {value}',f'{value} delayed {who}',f'{who} was late because of {value}'],
             [f'what delayed {who}',f'why was {who} delayed',f'what made {who} run late']),
    'activity':([f'{who} {be} {value} now',f'{who} {be} currently {value}',f'at this moment {who} {be} {value}'],
                [f'what {be} {who} doing',f'what {be} {who} doing now',f'what {be} {who} up to']),
    'type':([f"{who} is {'an' if value[:1].lower() in 'aeiou' else 'a'} {value}",f'{who} is a kind of {value}',f'{who} is a type of {value}'],
            [f'what type of thing is {who}',f'what kind of thing is {who}',f'how did I classify {who}'])}
    forms=variants[field][int(question)]
    if field=='name' and not question and who in ('I','you'):forms=forms[:3]
    return forms[-1] if unseen else rng.choice(forms[:-1])


def session(split,i):
    family=FAMILIES[i%len(FAMILIES)]
    rng=random.Random(f'talk.20261216.{split}.{i}')
    choose=rng.choice
    unseen=split=='test' and i//len(FAMILIES)%3==1
    domains=split if split!='train' and i//len(FAMILIES)%3==0 else 'train'
    def role(kind):
        return choose(REL[kind][domains].split())
    def values(k,n=1):
        return rng.sample(VALUES[k],n)
    def name():
        return ''.join(choose('bdfklmnprstv')+choose('aeiou') for _ in range(3)).title()
    nodes=rng.sample(list(dict.fromkeys(name() for _ in range(7))),4)
    a,b,c,d=nodes
    x,y,z=values('name',3)
    if split=='test' and i//len(FAMILIES)%3==2:x,y,z=[name() for _ in range(3)]
    elif rng.random()<0.2:x=name()
    if len({x,y,z})<3:raise ValueError('name collision')
    goals=[]
    def add(text,action,key='',field='',v='',via=''):
        text=text[:1].upper()+text[1:]
        if text[-1] not in '.?!':text+='?' if action in ('test','read','owner') else '.'
        goals.append(Goal(text,action,key,field,v,via))
    def fact(key,field,v='',action='write',via=''):
        who=subject(key) if not via else ('it' if via=='resume' else via)
        body=sentence(rng,who,field,v,action=='read',unseen)
        if action=='correct':
            body=choose(['actually, ','correction, ','sorry, I meant that '])+body
        add(body,action,key,field,v,via)
    def ask(key,field,via=''):
        fact(key,field,action='read',via=via)
    def person():
        return 'user/'+role('person')
    key=person()
    if family=='profile':
        f=choose(PREDICATES['person'].split())
        v,w=values(f,2)
        first=choose(['user','assistant'])
        second='user' if first=='assistant' else 'assistant'
        fact(first,f,v)
        fact(second,f,w)
        fact(key,'name',x)
        ask(first,f)
        ask(second,f)
        ask(key,'name')
    elif family=='roles':
        typ=choose(list(PREDICATES))
        role_name=role(typ)
        f=choose(PREDICATES[typ].split())
        v,w=values(f,2)
        first=choose(['user','assistant'])
        second='user' if first=='assistant' else 'assistant'
        k1,k2=first+'/'+role_name,second+'/'+role_name
        fact(k1,f,v)
        fact(k2,f,w)
        ask(k1,f)
        ask(k2,f)
    elif family=='events':
        e='user/'+role('event')
        attrs=rng.sample(PREDICATES['event'].split(),3)
        for f in attrs:fact(e,f,choose(VALUES[f]))
        rng.shuffle(attrs)
        for f in attrs:ask(e,f)
    elif family=='revision':
        key=choose(['user',key])
        f=choose(['name','city','work','hobby','likes'])
        v,w=values(f,2)
        fact(key,f,v)
        fact(key,f,w,'correct')
        for value in rng.sample([v,w],2):
            if f=='likes':q=f"do I like {value}" if key=='user' else f'does {subject(key)} like {value}'
            elif f=='city':q=f"do I live in {value}" if key=='user' else f'does {subject(key)} live in {value}'
            else:q=f"is {'my' if key=='user' else subject(key)+chr(39)+'s'} {f if f!='work' else 'job'} {value}"
            add(q,'test',key,f,value)
        ask(key,f)
        if rng.random()<0.5:
            owner='my' if key=='user' else subject(key)+"'s"
            term={'work':'job','likes':'preference'}.get(f,f)
            add(f'{owner} {term} is not {w}','deny',key,f,w)
            ask(key,f)
    elif family=='questions':
        cat=choose(['object','animal','person','event'])
        rel=role(cat)
        key='user/'+rel
        f=choose({'object':['name','colour'],'animal':['name','age'],'person':['name','city','age'],'event':['time','place']}[cat])
        title={'city':'home city','place':'location','time':'date'}.get(f,f)
        ask(key,f)
        add(choose([f"ask me about my {rel}'s {title}",f"ask me for the {title} of my {rel}"]),'ask',key,f)
        v=choose(VALUES[f])
        add(choose([v,f'It is {v}',f'That would be {v}']),'fill',key,f,v)
        ask(key,f)
    elif family=='lookup':
        own=choose(['user','assistant'])
        k1,k2=own+'/'+role('person'),('assistant' if own=='user' else 'user')+'/'+role('person')
        fact(k1,'name',x)
        fact(k2,'name',y)
        f=choose(['city','hobby','work','feeling'])
        v,w=values(f,2)
        fact(k1,f,v,via=x)
        fact(k2,f,w,via=y)
        ask(k1,f,x)
        ask(k2,f,y)
    elif family=='confusion':
        animal=role('animal')
        one,two='user/'+animal,'assistant/'+animal
        same=rng.random()<.4
        fact(one,'name',x)
        fact(two,'name',x if same else y)
        for v,owner in [(x,one),(x if same else y,two)][:1 if same else 2]:
            add(f'whose {animal} is {v}','owner',owner,'',v,v)
        v=choose(VALUES['colour'])
        fact(two,'colour',v)
        ask(two,'colour','resume')
        ask(one,'colour',x)
    else:
        fact('user','name',x)
        fact('assistant','name',y)
        fact(key,'name',z)
        ask('assistant','name')
        ask(key,'name')
        ask('user','name')
    if family=='mixed' or rng.random()<.68:
        target=choose(nodes)
        colour=choose(['red','orange','green','blue','purple'])
        edits=[
            Goal(choose([f'Select {target}.', f'Click on {target}.', f'Select the node named {target}.']),'select',target),
            Goal(choose([f'Paint it {colour}.',f'Make it {colour}.',f'Change its colour to {colour}.']),'paint',target,'',colour),
            Goal(choose(['Undo.','Undo that.','Undo the last change.']),'undo'),
            Goal(choose(['Redo.','Redo that.','Redo it.']),'redo'),
            Goal(choose([f'Connect {a} to {b}.',f'Draw an arrow from {a} to {b}.']),'arrow',a,'',b),
            Goal(choose([f'Delete {d}.',f'Remove {d}.']),'delete',d)]
        # Sample merges that preserve order within each stream. Avoid an ambiguous "it" after a fact about a coloured entity.
        if family in ('confusion','roles','questions'):edits=edits[4:]
        if family=='mixed':
            edits=edits[:4] if i%7==0 else edits
        shuffled=[]
        while goals or edits:
            seq=goals if rng.random()*(len(goals)+len(edits))<len(goals) else edits
            shuffled.append(seq.pop(0))
        goals=shuffled
    return family,nodes,goals
