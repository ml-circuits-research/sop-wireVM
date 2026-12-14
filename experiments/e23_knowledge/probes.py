"""A fixed development panel. The generator receives only reader output and its own prior turns."""
import json,os,sys,subprocess
from study import topics,sources,examples,base,work,root
from wirevm import reading
def panel():
    training={t['text'] for d,k,uid,ts in examples() for t in ts[::2]}
    for j,k in enumerate(topics()):
        a=('an ' if k[0] in 'aeiou' else 'a ')+k
        for kind,q in [('fact',f'Can you tell me something about {a}?'),('next','Any other facts?'),
                       ('define',f'What exactly is {a}?'),('social',f'We talked about {a} today.'),
                       ('pair',f'Tell me two things about {a}.')]+([('joke',f'Got a funny joke about {a}?')] if k in sources('humor') else []):
            assert q not in training
            yield dict(subject=k,rank=j+1,kind=kind,turn='2' if kind=='next' else '1',user=q)
def create():
    items=list(panel())
    texts=[r['user'] for r in items]
    for strategy,tag in [('spacy-direct','spacy'),('rvss','rvss')]:
        os.environ['WIREVM_READER']=strategy
        circuits=reading.read(texts,jobs=2)
        assert all(circuits),[s for s,c in zip(texts,circuits) if not c]
        (work/(tag+'-inputs.json')).write_text(json.dumps([dict(r,input=[c]) for r,c in zip(items,circuits,strict=True)]))
    (root/'panel.json').write_text(json.dumps(items,indent=1)+'\n')
def run(tag,reader):
    model=base/'models/e23'/tag/'browser.zip'
    subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',model,reader,work,'greedy',work/(tag+'-'+reader+'.json')],check=True)
if __name__=='__main__':
    if sys.argv[1]=='create':create()
    else:run(*sys.argv[1:])
