"""New phrasings with two divergent developments per topic. No labels go into the chat."""
from domain import data,root,work,base
from wirevm import reading
import sys,json,hashlib,subprocess,os,csv,re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
prompts={
'activity':('fencing ballet crochet origami kayaking rugby badminton sculpting',
    'A friend convinced me to give # a try.', 'Things are finally starting to click!', 'Nothing is going right for me so far.'),
'travel':('Perth Bristol Turin Bogotá Geneva Hamburg Shanghai Edinburgh',
    'We have decided to spend a few days in #.', 'We had a fantastic time over there!', 'Bad news, we had to scrap the whole thing.'),
'animals':('otter spaniel iguana beagle terrier husky chihuahua salamander',
    'Let me tell you about my little #.', 'After a long search we got it home safely!', 'It escaped and we still cannot find it.'),
'belongings':('sweater glove whistle folder diary sketchbook pendant flashlight',
    'I was just thinking about my favorite #.', 'I thought it was lost but here it is!', 'I cannot remember where I left it.'),
'events':('recital meetup seminar quiz showcase marathon fundraiser parade',
    'I was up late last night getting ready for a #.', 'It turned out better than I could have hoped!', 'What a disappointment that was.')}
def cases():
    import random
    for d,(unseen,opening,positive,negative) in prompts.items():
        known=data[d][0].split()
        extra=unseen.split()
        assert len(extra)==8 and not set(known)&set(extra)
        for which,topics in [('familiar',random.Random(87).sample(known,8)),('unfamiliar',extra)]:
            for val in topics:
                first=opening.replace('#',val)
                for kind,comment in [('positive',positive),('negative',negative)]:
                    yield d,which,val,kind,first,comment
def prepare():
    items=list(cases())
    texts=sorted({s for *_,q,r in items for s in [q,r]})
    from wirevm import corpus
    from domain import domains
    normalize=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
    train={normalize(t['text']) for name in domains() for _,_,ts in corpus.load(name) for t in ts[::2]}
    assert not set(map(normalize,texts)) & train
    digest=hashlib.sha256(json.dumps(items).encode()).hexdigest()
    for reader in ('rvss','spacy-direct'):
        os.environ['WIREVM_READER']=reader
        parsed=dict(zip(texts,reading.read(texts,jobs=2),strict=True))
        assert all(parsed.values()),[s for s in parsed if not parsed[s]]
        rows=[dict(input=[parsed[s]],turn=str(i+1)) for *_,q,r in items for i,s in enumerate([q,r])]
        out=work/(reader+'-inputs.json')
        out.write_text(json.dumps(rows))
        print(reader,digest,len(rows),flush=True)
def run(tag,reader,results=root):
    src=base/'models'/('e18/wave-22/brief' if tag=='brief' else 'e27/'+tag)/'browser.zip'
    out=work/(tag+'-'+reader+'.json')
    subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',src,reader,work,'greedy',out],check=True,stdout=subprocess.DEVNULL)
    outputs=json.loads(out.read_text())
    assert len(outputs)==320 and not any('error' in r for r in outputs)
    norms=lambda t:' '.join(re.findall(r'\w+',t.casefold()))
    result={}
    details={}
    for (d,which,value,kind,q,r),a,b in zip(cases(),outputs[::2],outputs[1::2],strict=True):
        x,y=norms(a['text']),norms(b['text'])
        key=which+'-'+d
        if kind=='positive':intro=x;prior=y
        else:assert x==intro
        for s in [which,key]:
            counts=details.setdefault(s,Counter())
            counts.update(pairs=int(kind=='positive'),updates=1,
                          first=int(kind=='positive' and value.casefold() in x.split()),
                          later=int(value.casefold() in y.split()),
                          insensitive=int(kind=='negative' and y==prior),repeat=int(bool(y) and x==y),
                          empty=int(not x)+int(not y))
    result.update(details)
    print(tag,reader,details['familiar'],details['unfamiliar'],flush=True)
    (results/(tag+'-'+reader+'.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:
        with ThreadPoolExecutor(5) as pool:
            tasks=[pool.submit(run,t,r) for t in sys.argv[1:] for r in ('rvss','spacy-direct')]
            for task in tasks:task.result()
