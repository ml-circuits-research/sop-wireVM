"""Make a deterministic public input inventory. Keep the earlier held-out requests out of training."""
from migrate import *
from scenarios import session

SIZES={'train':22016,'dev':640,'test':1200}


def protect():
    blocked=set()
    with gzip.open(WORK/'prior.csv.gz','rt') as f:
        for r in csv.reader(f):
            if r[0]!='train':blocked.add(normalized(r[4]))
    return blocked


def scenarios(blocked):
    from dataclasses import replace
    # All partitions get the same contextual prefixes. Factual content stays unchanged.
    for split,total in SIZES.items():
        for i in range(total):
            family,labels,steps=session(split,i)
            out=[]
            for n,step in enumerate(steps):
                text=step.text
                if normalized(text) in blocked or reserved(text):
                    options=['Okay, ','By the way, ','Oh, ','One more thing. ','Well, ','So, ']
                    random.Random(f'{i}.{n}').shuffle(options)
                    for pre in options:
                        t=pre+text
                        if normalized(t) not in blocked and not reserved(t):
                            text=t
                            break
                    else:raise ValueError(text)
                out.append(replace(step,text=text))
            yield split,family,'talk-'+split+'-'+str(i),labels,out


def prepare():
    blocked=protect()
    texts=set()
    turns=Counter()
    examples=Counter()
    for split,family,uid,labels,goals in scenarios(blocked):
        turns[split]+=len(goals)
        examples[split]+=1
        texts.update(g.text for g in goals)
    texts=sorted(texts)
    read=Readings('rvss')
    print(examples,turns,len(texts),'new readings',sum(t not in read.known for t in texts),flush=True)
    readings=read.read(texts,jobs=9,chunk=1200)
    out=WORK/'readings.csv.gz'
    with gzip.open(out,'wt') as f:
        writer=csv.writer(f)
        writer.writerows(zip(texts,readings))
    print('missing',sum(not s for s in readings),read.cache_key)


if __name__=='__main__':prepare()
