"""Evaluate the pure-SODA extension against wave 9, with and without fixed instruction exposure."""
import argparse
import json
from pathlib import Path
import time
from wirevm import assistant, distribution
from curve import panel,predict,summarize
from free import replay
from opening import prompts, evaluate
from matched import train,prepare

root=Path(__file__).parent


def save(folder,name,obj):
    tmp=folder/(name+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2)+'\n')
    tmp.replace(folder/(name+'.json'))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--matched',action='store_true')
    opts=ap.parse_args()
    folder=root/'pure-10'
    models=opts.models/'control'
    deadline=time.monotonic()+1800
    while not (folder/'package.json').exists():
        if time.monotonic()>deadline: raise RuntimeError('no pure-10 export')
        time.sleep(5)
    codec,net,n=assistant.load(models/'vsa-scale-10')
    assert n==10
    items=list(prompts())
    if opts.matched:
        sources=json.loads((root/'train.json').read_text())['planned'][-8:]
        stats,groups=prepare(codec,sources)
        folder=root/'matched-10'
        folder.mkdir(exist_ok=True)
        log,bundle,out=train(10,models,codec,groups,dict(stats,sources=sources,base='pure-10'),2)
        log['distribution']=distribution.build(out,bundle)
        save(folder,'train',log)
    else:
        _,old,n=assistant.load(opts.models/'vsa-scale-9')
        assert n==9
        point=json.loads((folder/'train.json').read_text())['latest']
        for name in ['everyday-spacy-v1','soda-spacy-v1']:
            tests=panel(name,codec,192)
            point[name]=summarize(predict(net,codec,tests),predict(old,codec,tests))
        save(folder,'curve',point)
        bundle=models/'chat-vsa-10.zip'
    save(folder,'short',replay(bundle))
    save(folder,'opening',evaluate(bundle,items))
