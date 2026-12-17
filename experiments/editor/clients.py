"""Synthetic client requests, drawn independently of the editor. No private state in the text."""
from pathlib import Path
import random, re, csv
from collections import defaultdict
from wirevm.tools.editor_scene import CATALOG,INK

HERE=Path(__file__).resolve().parent

# Retain the original order of the random draws. Blank entries have explicit
# weights. A name may occupy two different places in the frozen source order.
pools=defaultdict(list)
with (HERE/'client-pools.csv').open() as stream:
    for row in csv.DictReader(stream):
        weight=int(row['weight'])
        if weight<1:raise ValueError(row)
        pools[row['pool']].extend([row['value']]*weight)

def shapes(pool):
    labels={w.id:w.get('name') for w in CATALOG if w.get('category')=='shape'}
    return [labels[key] for key in pools[pool]]

NAMES,PEOPLE=pools['label'],pools['name']
RELATIONS=pools['animal']+pools['relation']
SHAPES,SERIES=shapes('shape-ref'),shapes('series-ref')
# Sample strokes in palette order and equivalent spellings alphabetically.
COLOURS=[name for stroke in dict.fromkeys(INK.values())
         for name in sorted(k for k,v in INK.items() if v==stroke)]
PREFIX,SUFFIX=pools['prefix'],pools['suffix']
QUESTIONS,ENDINGS=pools['question-prefix'],pools['question-suffix']


def noise(text,values,r):
    if r.random()<.27:
        parts=text.split()
        ids=[i for i,w in enumerate(parts) if len(w)>=4 and w not in values and w.isalpha()]
        if ids:
            i=r.choice(ids)
            x=parts[i]
            k=r.randrange(1,len(x)-1)
            parts[i]=x[:k]+r.choice(['',x[k]*2,x[k+1]+x[k]])+x[k+1:]
            text=' '.join(parts)
    return text

def prompts():
    r=random.Random(731)
    subjects=['drawing','diagram','board','drawing commands','tools','connections','nodes','colours','charts',
              'labels','groups','moving nodes','shapes','names','memory','changing the layout','arrows','chat']
    examples=['examples','examples please','show examples','examples of commands','give me examples','some examples',
              'show me a few examples','can you give me a more complex example','give me a demo','example','show me something harder']
    help_requests=['help','help me','help please','commands','menu','what do you support','what can you do',
                   'show me the commands','how do I use this','what are the options','can I have some help']
    for topic in subjects:
        for lead in ['show','give me','can I see','how about','can you offer','I need','let me see','do you have']:
            for kind in ['an example of','some complex examples of','examples of','a sample command for',
                         'a worked example for','a few examples about','a tutorial for','another example of','some ideas for']:
                examples.append(f'{lead} {kind} {topic}')
            for kind in ['help with','the commands for','available options for','the list of tools for','instructions for']:
                help_requests.append(f'{lead} {kind} {topic}')
        for kind in ['help with','what can I do with','tell me how to use','list all the commands for','how do I use','show help on']:
            help_requests.append(f'{kind} {topic}')
    for op,texts in [('help',help_requests),('examples',examples)]:
        for i,t in enumerate(texts):
            yield 'guide',op+str(i),'',t,op,''
            yield 'guide',op+'p'+str(i),'',r.choice(['please','hey','ok','hi','now'])+' '+t+'?',op,''

def samples():
    r=random.Random(731)
    with (HERE/'requests.csv').open() as f:
        for k,row in enumerate(csv.DictReader(f)):
            kind=row['goal']
            voice=int(row['conversational'])
            for i in range(int(row['number'])):
                a,b,c=r.sample(PEOPLE if voice and kind!='inspect' else NAMES,3)
                slots=dict(X=a,Y=b,Z=c,S=r.choice(SHAPES),C=r.choice(COLOURS),P=r.choice(RELATIONS))
                form=r.choice(row['form'].split('|'))
                intro=r.choice(QUESTIONS if voice else PREFIX)
                end=r.choice(ENDINGS if voice else SUFFIX)
                if kind=='reply':
                    intro=''
                phrase=' '.join((intro+' '+form+end).split())
                if r.random()<.34:
                    phrase=phrase[0].upper()+phrase[1:]
                text=noise(re.sub(r'\b[XYZSCP]\b',lambda m:slots[m[0]],phrase),set(slots.values()),r)
                if kind=='reply':
                    r.choice(['to','from','which'])
                yield f'{k}-{i}',kind,text,form,slots
    for i in range(1400):
        pairs=[(name,str(r.randint(1,300))) for name in r.sample(NAMES,3)]
        phrase=', '.join(name+' '+n for name,n in pairs)
        prefix=r.choice(['Bar chart: ','plot these values: ','create a bar graph for ','show a bar chart of ','draw a chart with '])
        yield 'bars-'+str(i),'bars',prefix+phrase,'',dict(pairs=pairs)
        yield 'points-'+str(i),'points',phrase,'',dict(pairs=pairs)
    for _,uid,_,text,kind,_ in prompts():
        yield uid,kind,text,'',{}
    for i in range(2100):
        a,b,c=r.sample(NAMES,3)
        shape=r.choice(SERIES)
        x,y=map(str,[r.randint(100,850),r.randint(240,800)])
        w,h=map(str,[r.randint(160,360),r.randint(70,180)])
        for kind,text in [
            ('at',f'Move {a} to x {x} and y {y}.'),
            ('dimensions',f'Set {a} to {w} wide and {h} high.'),
            ('series',f'Add a {shape} called {a}, place it below {b} and connect {b} to {a}.'),
            ('layout',f'Arrange {a}, {b} and {c} in a column.'),
            ('select',f'Select {a}.'),
            ('reverse',f'Reverse the arrow from {a} to {b}.'),
            ('reconnect',f'Change the start of the last arrow to {a}.'),
            ('export','Export this diagram as SVG.'),
            ('clear-chart','Remove the bar chart.')]:
            if i>=1 and kind in ('export','clear-chart'):
                continue
            yield f'{kind}-{i}',kind,text,'',dict(X=a,Y=b,Z=c,S=shape,x=x,y=y,w=w,h=h)


def supporting():
    yield from ('Show me a bar chart.','Undo.','My name is Lucy.','Your name is Leo.',
                'Bar chart: March 12, April 23.','What is on the board?','Hello!','Show me the commands.')
    for name in NAMES+PEOPLE:
        yield f'My name is {name}.'
        yield f'Your name is {name}.'
        yield f'Select {name}.'
        yield f'Draw an arrow from {name}.'
        yield f'Draw an arrow to {name}.'
        yield f'Draw a node called {name}.'
        yield f'To {name}.'
        yield f'From {name}.'
    for pet in RELATIONS:
        for name in ('Leo','Judy','Lynx','Neo'):
            yield f'My {pet} is named {name}.'


def prepare():
    from wirevm.reading import Readings
    reader=Readings('rvss')
    texts=list(dict.fromkeys([*supporting(),*(t for _,_,t,_,_ in samples())]))
    random.Random(71).shuffle(texts)
    print(reader.cache_key,len(texts),len(set(texts)-reader.known.keys()),flush=True)
    print('missing',sum(not s for s in reader.read(texts,jobs=16,chunk=400)))


if __name__=='__main__':
    prepare()
