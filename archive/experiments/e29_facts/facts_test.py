"""Independent knowledge probe, held apart by article and phrasing. No free-text semantic scoring."""
from pathlib import Path
import sys,os,json,hashlib,torch
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e28_scale'))
from assess import predict,base,artifact
from panel import norm
work=base/'e29'
def inputs():
    for name in json.loads((root/'counts.json').read_text()):
        groups={'dev':[],'test':[]}
        for uid,split,ts in corpus.load(name):
            if split in groups:groups[split].append((uid,ts))
        for split,items in groups.items():
            selected=sorted(items,key=lambda x:hashlib.sha256(('knowledge29/'+x[0]).encode()).digest())[:20]
            for uid,ts in selected:
                assert len(ts)==2
                yield (split,name+'/'+uid,ts[:1]),ts[-1]['text']
def run(tags):
    tasks,expected=map(list,zip(*inputs()))
    assert len(tasks)==360
    jobs=int(os.getenv('EVAL_JOBS',6))
    for tag in tags:
        rows=[None]*len(tasks)
        with ProcessPoolExecutor(jobs) as pool:
            for i,part in enumerate(pool.map(predict,[(tag,j,tasks[j::jobs]) for j in range(jobs)])):
                rows[i::jobs]=part
        counts={'dev':Counter(),'test':Counter()}
        results=[]
        for (s,key,ts),(split,uid,answers),target in zip(tasks,rows,expected,strict=True):
            assert (split,uid)==(s,key) and len(answers)==1
            r=answers[0]
            y=norm(r['text'])
            counts[s].update(total=1,empty=int(not y),strict_match=int(y==norm(target) and r['status']=='complete'))
            results.append([split,uid,ts[0]['text'],target,r])
        (work/(tag+'-facts.json')).write_text(json.dumps(results))
        report=dict(counts=counts,digest=hashlib.sha256(artifact(tag).read_bytes()).hexdigest())
        (work/(tag+'-recall.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(tag,counts,flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    run(sys.argv[1:])
