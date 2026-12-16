"""Controlled session tests. Truth comes from inverse WordNet links or explicit logical contrasts."""
from collections import Counter
import json
import random
from experiments.e43_inference.run import SOURCE, reference, panel
from experiments.e45_meaning.panel import rows
from wirevm.reading import Readings
from emotions import WORK

PEOPLE=['Mia','Dan','Claire','George','Olivia','Noah','Julia','Sophie']
PETS=['Fido','Rudy','Eddie','Otis','Benny','Rosie','Simba','Mocha']
TRAIN_PETS='Pip Max Rex Toby Milo Bella Coco Luna Nala Buddy Rocky Spot'.split()
TRAIN_TYPES='porcupine bloodhound ocelot spaniel terrier walrus antelope armadillo'.split()
TEST_TYPES='poodle kitten dolphin elephant hamster rabbit donkey'.split()
TRAIN_AFFECT={'positive':'happy excited proud glad awesome wonderful great fantastic amazing'.split(),
              'negative':'sad angry annoyed scared nervous disappointed afraid terrible awful'.split()}
TEST_AFFECT={'positive':'lucky cool nice good'.split(),'negative':'ashamed guilty horrible disgusted'.split()}


def article(word):
    return ('an ' if word[0] in 'aeiou' else 'a ')+word


def cases(split):
    training=split=='train'
    pets,terms=(TRAIN_PETS,TRAIN_TYPES) if training else (PETS,TEST_TYPES)
    if training:
        for r in rows():
            yield 'join', 'binding-'+r['group'], [r[k] for k in 'abcd'], r['prompt'],r['decoded']
    else:
        rng=random.Random(4552)
        seen=set()
        for i in range(120):
            a,b=rng.sample(PEOPLE,2)
            x,y=rng.sample(pets,2)
            term=rng.choice(terms)
            verb=rng.choice(['owns','helps','admires'])
            for p,q,answer in [(term,'bicycle',a),('bicycle',term,b)]:
                facts=[f'{a} {verb} {x}.',f'{b} {verb} {y}.',f'{x} is {article(p)}.',f'{y} is {article(q)}.']
                rng.shuffle(facts)
                yield 'join',f'twin-{i}',facts,f'Who {verb} a mammal?',answer+'.'
    for animal in pets:
        for term in terms:
            base=f'{animal} is {article(term)}.'
            q=f'Is {animal} a mammal?'
            group=animal+'-'+term
            # Polysemous or unsupported words are counted as failures on test.
            yield 'inherit',group,[base],q,'Yes.'
            yield 'excluded',group,[base,'No mammal is a reptile.'],f'Is {animal} a reptile?','No.'
            yield 'missing',group,[base],f'Is {animal} a reptile?',None
            yield 'conflict',group,[base,f'{animal} is not a mammal.'],q,None
            for obj in (['water','food','oxygen'] if training else ['shelter','sleep']):
                ask=f'Does {animal} need {obj}?'
                yield 'universal',group,[base,f'Every mammal needs {obj}.'],ask,'Yes.'
                yield 'missing_rule',group,[base],ask,None
    for pet in pets:
        for kind in ('reptile','mammal','vertebrate'):
            yield 'negation',pet,[f'{pet} is not a {kind}.'],f'Is {pet} a {kind}?','No.'
    if not training:
        for i,(a,b,_) in enumerate(panel(SOURCE)):
            yield 'class',str(i),[],f'Is every {a} {article(b)}?','Yes.'
            yield 'inverse',str(i),[],f'Is every {b} {article(a)}?',None
    else:
        labels,domains,above=reference(SOURCE)
        held={v for a,b,_ in panel(SOURCE) for v in (a,b)}
        done=0
        keys=list(labels)
        random.Random(411).shuffle(keys)
        for key in keys:
            a=labels[key]
            if a in held or domains[key] not in ('05','06','20'):
                continue
            for sup,depth in above(key).items():
                if sup in labels and 2<=depth<=5 and labels[sup] not in held and key not in above(sup):
                    b=labels[sup]
                    yield 'class',key,[],f'Is every {a} {article(b)}?','Yes.'
                    yield 'inverse',key,[],f'Is every {b} {article(a)}?',None
                    done+=1
                    break
            if done>=500:
                break


def moods(split):
    for group,values in (TRAIN_AFFECT if split=='train' else TEST_AFFECT).items():
        for word in values:
            for txt in ['I am {}.',"I'm {}.",'I feel {}.','I am very {}.','I feel really {}.']:
                yield 'direct',txt.format(word),group
            for txt in ['I am not {}.',"I'm not {}.",'I never feel {}.','My wife is {}.','He feels {}.','Are you {}?']:
                yield 'scope',txt.format(word),'confirm' if '?' not in txt else 'scope'


if __name__=='__main__':
    texts={'Yes.','No.',"I don't know.","I'm not sure.",'I see.','Got it.'}
    for split in ('train','test'):
        rows_=list(cases(split))
        for _,_,facts,q,gold in rows_:
            texts.update(facts+[q])
            if gold:
                texts.add(gold)
        texts.update(t for _,t,_ in moods(split))
        (WORK/(split+'.json')).write_text(json.dumps(rows_))
        print(split,Counter(r[0] for r in rows_),flush=True)
    print(len(texts),flush=True)
    reader=Readings('rvss')
    reader.read(sorted(texts),jobs=6,chunk=112)
