"""Independent targets. Vary the prior state while holding the final question fixed."""
from dialogue.scenarios import REL,VALUES
import random
from dataclasses import dataclass,replace

FAMILIES=('person','object','group','unknown','ambiguity','revisit','update','possessive','speaker','correction')
SIZES={'train':20000,'dev':600,'test':1200}

@dataclass(frozen=True)
class Action:
    text:str
    op:str
    key:str=''
    category:str=''
    field:str=''
    value:str=''
    word:str=''


def make(split,i):
    rng=random.Random('dialogue-references.'+split+'.'+str(i))
    choose=rng.choice
    test=split=='test'
    family=FAMILIES[i%len(FAMILIES)]
    turns=[]
    def vocabulary(kind):
        if kind=='person' and split=='train':
            return 'cousin friend neighbour coach partner colleague manager mentor teacher boss roommate classmate teammate'.split()
        return REL[kind][split].split()
    def role(kind):return choose(vocabulary(kind))
    def sample(f):return choose(VALUES[f])
    def add(text,op,key='',category='',field='',value='',word=''):
        turns.append(Action(text[0].upper()+text[1:],op,key,category,field,value,word))
    def state(k,c,f,v,via='',correct=False):
        owner,_,rel=k.partition('/')
        prefix=('my ' if owner=='user' else 'your ')+rel
        who=via or prefix
        own=who+"'s"
        if via:own={'she':'her','he':'his','it':'its','they':'their'}[via]
        template=choose({
            'name':[f'{who} is called {v}', f'{own} name is {v}', f'{who} is named {v}'],
            'city':[f'{who} lives in {v}',f'{own} home city is {v}', f'{who} is based in {v}'],
            'place':[f'{who} is in {v}',f'{own} location is {v}'],
            'colour':[f'{who} is {v}',f'{own} colour is {v}'],
            'time':[f'{who} is on {v}', f'{own} date is {v}'],
            'activity':[f'{who} is {v}',f'{who} is currently {v}']
        }[f])
        pre=choose(['Actually, ','Sorry, ','Correction, ']) if correct else ''
        add(pre+template+'.','correct' if correct else 'write',k,c,f,v,own if via and template.startswith(own+' ') else via)

    owner=choose(['user','assistant'])
    p=owner+'/'+role('person')
    obj=owner+'/'+role('object')
    city,second=rng.sample(VALUES['city'],2)
    pron,poss=choose([('he','his'),('she','her')])
    def question(key,city):
        template=choose([('Where does '+pron+' live?',pron),('What is '+poss+' home city?',poss),
                         ('Which city is '+pron+' based in?',pron)] if not test else
                        [('Could you remind me where '+pron+' lives?',pron),('And '+poss+' home city?',poss),
                         ('In which city does '+pron+' live?',pron)])
        add(template[0],'ask',key,'person','city',city,template[1])

    def interrupt():
        if rng.random()<.6:
            label=choose(['North','South','Bridge','Stream','Hub','Gate','West','Port'])
            add(choose([f'Select {label}.', f'Click {label}.', f'Select the node {label}.']),'select',value=label)
    if family=='unknown':
        state(obj,'object','colour',sample('colour'))
        question('?','')
    elif family=='ambiguity':
        other=owner+'/'+choose([v for v in vocabulary('person') if v!=p.split('/')[1]])
        state(p,'person','city',city)
        state(other,'person','city',second)
        state(obj,'object','colour',sample('colour'))
        question('*','')
        interrupt()
        k,value=choose([(p,city),(other,second)])
        role_word=k.split('/')[1]
        prefix='my' if owner=='user' else 'your'
        add(choose([f'I mean {prefix} {role_word}.',f'{prefix} {role_word}.'] if not test else
                   [f'I was referring to {prefix} {role_word}.',f'The {role_word}, please.']),
            'choose',k,'person','city',value,role_word)
    elif family=='revisit':
        a,b=rng.sample(VALUES['name'],2)
        other=('assistant' if owner=='user' else 'user')+'/'+role('person')
        for k,n in ((p,a),(other,b)):state(k,'person','name',n)
        for k,v in ((p,city),(other,second)):state(k,'person','city',v)
        k,n,v=choose([(p,a,city),(other,b,second)])
        add(f'Where does {n} live?','named',k,'person','city',v,n)
        interrupt()
        question(k,v)
    elif family=='object':
        v=sample('colour')
        state(obj,'object','colour',v)
        state(p,'person','city',city)
        interrupt()
        text,word=choose([('What color is it?','it'),('What is its colour?','its')] if not test else
                         [('And its color?','its'),('Can you tell me what colour it is?','it')])
        add(text,'ask',obj,'object','colour',v,word)
    elif family=='group':
        team=owner+'/'+role('group')
        v=sample('activity')
        state(team,'group','activity',v)
        state(obj,'object','colour',sample('colour'))
        interrupt()
        text='What are they doing?' if not test else 'Do you remember what they are doing?'
        add(text,'ask',team,'group','activity',v,'they')
    elif family=='speaker':
        # One interlocutor refers to the other. Only the current speaker and listener disambiguate.
        a,b=rng.sample(VALUES['name'],2)
        pair=[('user',a),('assistant',b)]
        rng.shuffle(pair)
        for k,v in pair:
            prefix='My' if k=='user' else 'Your'
            add(f'{prefix} name is {v}.','write',k,'person','name',v)
        state(p,'person','name',choose([x for x in VALUES['name'] if x not in (a,b)]))
        word='my' if owner=='user' else 'your'
        add((choose([f'What did I say {word} name was?',f'Do you still remember {word} name?',f'Can you tell me {word} name now?']) if not test else f'And what was {word} name again?'),
            'party',owner,'person','name',a if owner=='user' else b,word)
    elif family=='possessive':
        x=sample('name')
        state(p,'person','name',x)
        state(obj,'object','colour',sample('colour'))
        interrupt()
        add((f'What is {poss} name?' if not test else f'Do you recall {poss} name?'),
            'ask',p,'person','name',x,poss)
    elif family=='update' or family=='correction':
        x=sample('name')
        state(p,'person','name',x)
        if family=='correction':state(p,'person','city',second)
        state(obj,'object','colour',sample('colour'))
        interrupt()
        state(p,'person','city',city,pron,family=='correction')
        add(f'Where does {x} live?','named',p,'person','city',city,x)
    else:
        state(p,'person','city',city)
        event=owner+'/'+role('event')
        day=sample('time')
        state(event,'event','time',day)
        interrupt()
        question(p,city)
        text='When is it?' if not test else 'Do you recall when it is?'
        add(text,'ask',event,'event','time',day,'it')
    return 'talk-reference-'+family,'reference-'+split+'-'+str(i),turns


def board(uid):
    rng=random.Random(uid)
    return [(k,'grey') for k in rng.sample(['North','South','Bridge','Stream','Hub','Gate','West','Port'],8)]


def all_cases():
    from shared import WORK,normalized,reserved
    import gzip,csv
    with gzip.open(WORK.parent/'state/stream.csv.gz','rt') as f:
        protected={normalized(r[4]) for r in csv.reader(f) if r[0]!='train'}
    for split,n in SIZES.items():
        for i in range(n):
            family,uid,turns=make(split,i)
            for j,t in enumerate(turns):
                if normalized(t.text) in protected or reserved(t.text):
                    rng=random.Random(uid+'.'+str(j))
                    lead=['Okay, ','By the way, ','Oh, ','Well, ','So, ','One more thing. ','Just a moment. ','Also, ','Anyway, ','Just to check. ']
                    rng.shuffle(lead)
                    for pre in lead:
                        text=pre+t.text
                        if normalized(text) not in protected and not reserved(text):
                            turns[j]=replace(t,text=text)
                            break
                    else:raise ValueError(t.text)
            yield split,family,uid,turns
