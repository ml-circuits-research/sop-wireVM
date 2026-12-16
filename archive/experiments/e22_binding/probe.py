"""Check literal transfer on independent test conversations with a shared-value answer."""
from collections import Counter
import json,sys,random,subprocess,time
from hashlib import sha256
from encode_pairs import data,root,candidates,valid,literals,names
from harvest import norm,base
def create():
    train=json.loads((data/'ids.json').read_text())
    previous={tuple([uid,i]) for uid,i,*_ in train}
    prompts=set()
    with (data/'chosen.jsonl').open() as f:
        for line in f:
            uid,i,key,words,ts=json.loads(line)
            if (uid,i) in previous:prompts.add(norm(ts[-2]['text']))
    seen=set()
    pool=[]
    answers={r[-1] for r in train}
    for name in names:
        for uid,i,key,words,ts in candidates(name,'test'):
            # No other speaker history or ground truth goes to the generator.
            if i!=1 or norm(ts[-2]['text']) in prompts or uid in seen or norm(ts[-1]['text']) in answers:continue
            values=valid(ts,words)
            if not values:continue
            seen.add(uid)
            pool.append(dict(turn='1',uid=uid,input=ts[-2]['circuits'],user=ts[-2]['text'],values=sorted(values)))
        if len(pool)>=1024:break
    selected=random.Random(519).sample(pool,256)
    (data/'probe.json').write_text(json.dumps(selected))
    (data/'spacy-inputs.json').write_text(json.dumps([dict(turn='1',input=r['input']) for r in selected]))
    print('probe',len(pool),len(selected),flush=True)
def run(tags,*,cached=False):
    f=data/'probe.json'
    selected=json.loads(f.read_text())
    result=dict(digest=sha256(f.read_bytes()).hexdigest(),models={})
    for name in tags:
        path=base.parent/'models'/('e18/wave-22/brief' if name=='brief' else 'e22/'+name)
        for _ in range(180):
            if (path/'browser.zip').is_file() and (name=='brief' or (root/name/'train.json').is_file()):break
            time.sleep(2)
        else:raise TimeoutError(path)
        target=data/(name+'.json')
        if not cached:subprocess.run(['node',root.parent/'e16_transfer/panel.mjs',path/'browser.zip','spacy',data,'greedy',target],check=True)
        counts=Counter()
        for row,answer in zip(selected,json.loads(target.read_text()),strict=True):
            pred=literals(dict(circuits=answer.get('output',[])))
            hits=set(row['values'])&pred
            counts.update(probes=1,valid=int(bool(answer.get('valid'))),shared=int(bool(hits)),multiword_shared=int(bool(hits) and len(pred)>1),
                          repeats_input=int(norm(answer['text'])==norm(row['user'])),errors=int('error' in answer))
        result['models'][name]=counts
        print(name,counts,flush=True)
    (root/'transfer.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='create':create()
    elif sys.argv[1]=='cached':run(sys.argv[2:],cached=True)
    else:run(sys.argv[1:])
