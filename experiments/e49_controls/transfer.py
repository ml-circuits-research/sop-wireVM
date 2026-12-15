"""A separate transfer panel with new subjects, class labels and values. Keep every reading failure."""
import hashlib,json,random
from collections import Counter,defaultdict
from experiments.e43_inference.run import reference,SOURCE
from cases import article
from benchmark import msg,judged
from audit import ROOT,MODEL,open_chat,WORK
from archive import records
from wirevm.tools import conversation as c


def panel():
    from zipfile import ZipFile
    _,_,above=reference(SOURCE)
    # Include untagged monosemous nouns. Use the independent inverse WordNet links.
    labels={}
    with ZipFile(SOURCE) as z:
        for line in z.read('wordnet31/index.noun').decode().splitlines():
            if line[:1].isspace():
                continue
            word,_,count,*fields=line.split()
            if count=='1' and word.isalpha():
                labels.setdefault(fields[-1],word)
    senses=c.reasoner().nouns
    avoid={word for row in records('reason') for word in row['input'].split('"')[1::2]}
    rng=random.Random(4908)
    names=['Iris','Paul','Victor','Henry','Clara','Tessa','Elena','Anna']
    objects=['Kiki','Moby','Enzo','Dino','Felix','Oliver','Juno','Milo']
    for cls in ('rodent','arthropod','mollusk','aircraft','utensil'):
        ancestor=senses.unique(cls).split('.')[-1]
        candidates=[word for k,word in sorted(labels.items()) if word not in avoid and
                    1<=above(k).get(ancestor,0)<=7 and 3<=len(word)<=12]
        rng.shuffle(candidates)
        for sub in candidates[:20]:
            a,b=rng.sample(names,2)
            x,y=rng.sample(objects,2)
            verb=rng.choice(['owns','admires','helps'])
            other='bicycle'
            if sub==other:
                raise ValueError(other)
            order=rng.sample(range(4),4)
            for first,second,answer in [(sub,other,a),(other,sub,b)]:
                facts=[f'{a} {verb} {x}.',f'{b} {verb} {y}.',
                       f'{x} is {article(first)}.',f'{y} is {article(second)}.']
                yield dict(group=cls+'/'+sub,category=cls,context=[facts[i] for i in order],
                           question=f'Who {verb} {article(cls)}?',target=answer+'.')


def test():
    data=list(panel())
    root=WORK.parent/'e49'
    root.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(data,sort_keys=True).encode()
    (root/'transfer.json').write_bytes(raw)
    print('fixed inputs',hashlib.sha256(raw).hexdigest(),Counter(x['category'] for x in data),flush=True)
    bot=open_chat(MODEL,strategy='toolVSS')
    all_text=sorted({text for r in data for text in [*r['context'],r['question'],r['target']]})
    circuits=bot.reader.read(all_text,jobs=5,chunk=56)
    questions={t for sop in circuits if sop for w in c.parse(sop) if w.type=='syntax.nominal'
               for _,t in c.topic_variants(w)}
    bot.reader.read(sorted(questions),jobs=6,chunk=80)
    counts=defaultdict(Counter)
    paired=defaultdict(list)
    for r in data:
        ctx,q,gold=r['context'],r['question'],r['target']
        score=counts[r['category']]
        score['n']+=1
        circuits=bot.reader.read(ctx+[q])
        if not all(circuits):
            score['unread']+=1
            paired[r['group']].append((False,False))
            continue
        proof=c.reasoner().ask(circuits[:-1],circuits[-1])
        score['oracle']+=int(proof.get('bindings')==[gold[:-1]])
        bot.reset()
        one=judged(bot,msg(bot,ctx+[q]),gold)
        score['single']+=int(one)
        bot.reset()
        for fact in ctx:
            msg(bot,[fact])
        multi=judged(bot,msg(bot,[q]),gold)
        score['multiple']+=int(multi)
        paired[r['group']].append((one,multi))
    both=[sum(all(v[k] for v in pair) for pair in paired.values()) for k in range(2)]
    report=dict(panel=hashlib.sha256(raw).hexdigest(),checkpoint=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                classes=dict(counts),total=sum(counts.values(),Counter()),pairs=len(paired),
                both_single=both[0],both_multiple=both[1])
    (ROOT/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    test()
