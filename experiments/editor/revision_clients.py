"""New editor requests. Only the reader sees the text. The scenario generator never sees model predictions."""
import itertools
import random
from dataclasses import dataclass
from clients import NAMES, PEOPLE, HERE, pools
import csv
from wirevm.tools.editor_scene import BOOK
from wirevm.reading import Readings

LAYOUTS=dict(column='a column',row='a row',ring='a circle',tree='a top-down tree',
             grid='a grid',flow='a left-to-right flow',hub='a hub-and-spoke layout')
SHAPES=sorted(BOOK['primitives'])
NODES=[v for v in NAMES if v.lower() not in BOOK['shape']]+pools['extra-label']
EDGES=['label','style','reverse','redirect','reconnect','bend','tip','tail','delete']
with (HERE/'client-mix.csv').open() as stream:
    mix=list(csv.DictReader(stream))
SIZES={row['family']:int(row['draws']) for row in mix}
if len(SIZES)!=len(mix) or any(not row['coverage'] or int(row['draws'])<=0 for row in mix):
    raise ValueError('Invalid scenario mix')

@dataclass(frozen=True)
class Case:
    domain:str
    uid:str
    split:str
    scene:tuple
    turns:tuple

def pixels(n):
    return f'{n} pixel'+('s' if n!=1 else '')

def distance(d,n):
    return pixels(n)+(' to the ' if d in ('right','left') else ' ')+d

def examples(*, familiar_test=False):
    for domain,count in SIZES.items():
        for i in range(count):
            uid=f'{domain}-{i}'
            r=random.Random('edit.243.'+uid)
            fold=r.randrange(100)
            split='train' if fold<90 else 'dev' if fold<95 else 'test'
            # A diagnostic rendering of the same held-out scenes in training-style language.
            # Use a separate generator for wording so the arguments stay unchanged.
            paired=familiar_test and split=='test'
            alt=random.Random('style.731.'+uid) if paired else None
            a,b,c,d,e,f=r.sample(NODES,6)
            x,y=r.randint(1,60),r.randint(1,34)
            h,v=r.choice(['left','right']),r.choice(['up','down'])
            scene=[a,b,c,d,e]
            r.shuffle(scene)
            def item(turns,key=''):
                return Case(domain,uid+key,split,tuple(scene),tuple(turns))
            def wording(*choices):
                # The last phrasing is withheld for the test partition.
                if paired:return alt.choice(choices[:-1])
                return choices[-1] if split=='test' else r.choice(choices[:-1])
            if domain=='layouts':
                style=list(LAYOUTS)[i%len(LAYOUTS)]
                kind=LAYOUTS[style]
                if i%9==0:
                    text=wording(f'Arrange all nodes in {kind}.',f'Put all nodes in {kind}.',
                                 f'Organize all the nodes into {kind}.')
                    yield item([(text,'all',style)])
                    continue
                labels=[a,b,c]+([d] if i%4==0 else [])
                if i%5==0:labels=labels[:2]
                phrasing=wording('Arrange {} in ','Put {} in ','Organize {} in ','Line up {} in ','Lay out {} as ')
                # Same board, same names, different order. Keep the whole group together.
                for j,order in enumerate((labels,labels[::-1],labels[1:]+labels[:1])[:min(3,len(labels))]):
                    names=', '.join(order[:-1])+' and '+order[-1]
                    yield item([(phrasing.format(names)+kind+'.','layout',style,*order)],'-'+str(j))
            elif domain=='movement':
                moves=[(h,x),(v,y)]
                r.shuffle(moves)
                if i%3==0:moves=moves[:1]
                delta=' and '.join(distance(*q) for q in moves)
                text=wording(f'Move {a} {delta}.',f'Shift {a} {delta}.',f'Slide {a} {delta}.',
                             f'Please move {a} {delta}.',f'Could you nudge {a} {delta}?')
                yield item([(text,'shift',a,*moves)])
            elif domain=='coordinates':
                x,y=r.randint(-840,840),r.randint(-890,-260)
                if i%3==0:y=-y
                text=wording(f'Move {a} to x {x} and y {y}.',f'Put {a} at x {x}, y {y}.',
                             f'Set the position of {a} to x {x} and y {y}.')
                yield item([(text,'at',a,x,y)])
            elif domain=='resizing':
                if i%5==0:
                    w,h2=r.randint(100,280),r.randint(55,145)
                    text=wording(f'Move {a} to x {-x} and y {-y}. Set the width of {a} to {w} and height to {h2}.',
                                 f'Put {a} at x {-x} and y {-y} and make it {w} wide and {h2} high.',
                                 f'Position {a} at x {-x}, y {-y}, with width {w} and height {h2}.')
                    yield item([(text,'box',a,-x,-y,w,h2)])
                    continue
                fixed_x=r.choice(['left','right'])
                fixed_y=r.choice(['top','bottom'])
                changes=[(r.choice(['wider','narrower']),fixed_x,x),(r.choice(['taller','shorter']),fixed_y,y)]
                if i%3 in (1,2):changes=[changes[i%3-1]]
                centre=i%4==0
                if centre:changes=[(k,'centre',z) for k,_,z in changes]
                anchor=fixed_y+' '+fixed_x+' corner' if len(changes)==2 else changes[0][1]+' edge'
                delta=' and '.join(pixels(n)+' '+k for k,_,n in changes)
                hold='' if centre else ', keeping the '+anchor+' in place'
                text=wording(f'Make {a} {delta}{hold}.',f'Please make {a} {delta}{hold}.',
                             f'Can you make {a} {delta}{hold}?',f'I need {a} {delta}{hold}.')
                yield item([(text,'stretch',a,*changes)])
            elif domain=='shapes':
                shape=SHAPES[i%len(SHAPES)]
                name='rounded box' if shape=='rounded' else shape
                art=('an ' if name[0] in 'aeiou' else 'a ')+name
                if i%2:
                    text=wording(f'Add {art} named {f}.',f'Draw {art} called {f}.',f'Create {art} named {f}.',
                                 f'Please insert {art} with the label {f}.')
                    yield item([(text,'new',f,shape)])
                else:
                    text=wording(f'Turn {a} into {art}.',f'Change {a} to {art}.',f'Make {a} {art}.',
                                 f'Use {art} for {a}.')
                    yield item([(text,'shape',a,shape)])
            elif domain=='connections':
                # Randomize edge insertion order separately from node order.
                other=[b,c,d]
                r.shuffle(other)
                scene+=other
                op=EDGES[i%len(EDGES)]
                for j,to in enumerate(other[:2]):
                    name=wording(f'the arrow from {a} to {to}',f'the link from {a} to {to}',
                                 f'the connection from {a} to {to}')
                    attr=r.choice(['dashed','dotted','solid'])
                    if attr=='solid':attr='dashed'
                    side=r.choice(['left','right','top','bottom'])
                    line,extra={
                        'label':(f'Label {name} as {f}.',(f,)),
                        'style':(f'Make {name} {attr}.',(attr,)),
                        'reverse':(f'Reverse {name}.',()),
                        'delete':(f'Delete {name}.',()),
                        'redirect':(f'Redirect {name} to {e}.',(e,)),
                        'reconnect':(f'Start {name} at {e} instead.',(e,)),
                        'tip':(f'Move the arrowhead from {a} to the {side} of {to}.',(side,)),
                        'tail':(f'Move the start of the arrow pointing to {to} to the {side} of {a}.',(side,)),
                        'bend':(f'Bend {name} by pulling the line {distance(v,100+y)}.',(v,100+y))
                    }[op]
                    if split=='test' and not paired:line='Please '+line[0].lower()+line[1:]
                    yield item([(line,op,a,to,*extra)],'-'+str(j))
            elif domain=='typography':
                n=r.randint(9,43)
                text=wording(f'Set the text in {a} to {pixels(n)}.',f'Make the font in {a} {pixels(n)}.',
                             f'Use a font size of {n} pixels for {a}.')
                yield item([(text,'font',a,n)])
            elif domain=='sessions':
                # Assign fresh names, perform unrelated edits and ask again. Vary the speaker queried.
                person,bot=r.sample(sorted(set(PEOPLE)),2)
                role='user' if i%2 else 'assistant'
                if split=='train' or paired:
                    intro=f'My name is {person} and your name is {bot}.'
                    question=(alt if paired else r).choice(['Who am I?','What was my name?','Tell me my name.'] if role=='user'
                        else ['Who are you called?','What name did I give you?','Tell me your name.'])
                elif split=='dev':
                    intro=f'I am called {person}. You are called {bot}.'
                    question='Can you recall my name?' if role=='user' else 'Can you recall your name?'
                else:
                    intro=f'Call me {person}. I will call you {bot}.'
                    question='What did I say my name was?' if role=='user' else 'Who did I say you were?'
                shift=wording('Move','Shift','Slide','Nudge')
                yield item([(intro,'names',person,bot),
                            (f'{shift} {a} {distance(h,x)}.','shift',a,(h,x)),
                            (f'Connect {a} to {b}.','connect',a,b),
                            (f'Connect {a} to {c}.','connect',a,c),
                            (f'Label the arrow from {a} to {c} as {f}.','label',a,c,f),
                            (question,'recall',role)])
            elif domain=='history':
                u=wording('Undo that edit.','Undo the last edit.','Please undo that edit.')
                again=wording('Redo that edit.','Redo the last edit.','Restore the edit you just undid.')
                yield item([(f'Move {a} {distance(v,y)}.','shift',a,(v,y)),(u,'undo'),(again,'redo')])
            elif domain=='publication':
                initial=f'Bar chart: {a} {x}, {b} {y}.'
                clear=wording('Clear the bar chart.','Remove the chart.','Please erase the bar chart.')
                export=wording('Export the board to SVG.','Give me an SVG of this diagram.','Save this drawing in SVG format.')
                yield item([(initial,'chart',a,x,b,y),(clear,'clear-chart'),(export,'export')])

if __name__=='__main__':
    from collections import Counter
    texts={}
    stats=Counter()
    for case in examples():
        for text,*_ in case.turns:
            texts[text]=None
            stats[case.domain]+=1
    reader=Readings('rvss')
    items=list(texts)
    random.Random(73).shuffle(items)
    print(reader.cache_key,stats,len(items),flush=True)
    result=reader.read(items,jobs=14,chunk=1200)
    print('failed readings',sum(not x for x in result),flush=True)
