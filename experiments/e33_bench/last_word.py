"""Prompted LAMBADA. Only the visible prefix and a fixed instruction enter generation."""
import sys,os,re,json,hashlib
from concurrent.futures import ProcessPoolExecutor
from fetch import root,work
sys.path.insert(0,str(root.parent/'e28_scale'))
from assess import artifact,predict,torch

def first(text):
    words=re.findall(r"\w+(?:['’-]\w+)*",text.lower())
    return words[0] if words else ''

def run(tags):
    jobs=int(os.environ.get('EVAL_JOBS',5))
    records=[json.loads(x) for x in (work/'LAMBADA.jsonl').read_text().splitlines()]
    assert len(records)==5153
    tasks=[('LAMBADA',str(i),ts) for i,ts,_ in records if all(ts[0]['circuits'])]
    for tag in tags:
        destination=work/(tag+'-last-word.json')
        if destination.exists():continue
        infer=[None]*len(tasks)
        with ProcessPoolExecutor(jobs) as pool:
            for j,batch in enumerate(pool.map(predict,[(tag,k,tasks[k::jobs]) for k in range(jobs)])):infer[j::jobs]=batch
        scores=[]
        for (name,key,answers),(d,uid,_) in zip(infer,tasks,strict=True):
            assert name==d and key==uid and len(answers)==1
            i=int(key)
            expected=first(records[i][2])
            y=first(answers[0]['text'])
            scores.append([i,bool(expected and y==expected),answers[0]['text']])
        (work/(tag+'-last-detail.json')).write_text(json.dumps(scores))
        result=dict(total=len(records),read=len(tasks),correct=sum(r[1] for r in scores),
                    empty=sum(not r[2] for r in scores),digest=hashlib.sha256(artifact(tag).read_bytes()).hexdigest())
        destination.write_text(json.dumps(result,indent=2)+'\n')
        print(tag,result,flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    run(sys.argv[1:])
