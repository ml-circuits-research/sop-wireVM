"""Answer coverage diagnostics by length and evidence position. No grades used in prediction."""
import os,json,sys,hashlib
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from articles import base,root,work
from prepare import match,norm
sys.path.insert(0,str(root.parent/'e28_scale'))
from assess import artifact,predict,torch

def evaluate(tag):
    # Keep completed prompts from the same immutable model on a resumed run.
    receipt=work/(tag+'-scores.json')
    answers=work/(tag+'-answers.json')
    if receipt.exists() and answers.exists():
        saved=json.loads(receipt.read_text())
        assert saved['digest']==hashlib.sha256(artifact(tag).read_bytes()).hexdigest()
        held=json.loads(answers.read_text())
        assert [r['case'] for r in held]==json.loads((work/'cases.json').read_text())
        assert len(held)==192
        print(tag,'verified cached responses',flush=True)
        return
    cases=json.loads((work/'cases.json').read_text())
    assert len(cases)==192 and all(all(x['circuits']) for x in cases)
    tasks=[]
    for i,r in enumerate(cases):
        texts=r['parts']+r['questions']
        tasks.append((r['kind'],str(i),[dict(texts=texts,text=' '.join(texts),role='user',circuits=r['circuits'])]))
    jobs=int(os.getenv('EVAL_JOBS',4))
    rows=[None]*len(tasks)
    with ProcessPoolExecutor(jobs) as pool:
        for j,group in enumerate(pool.map(predict,[(tag,k,tasks[k::jobs]) for k in range(jobs)])):rows[j::jobs]=group
    counts=defaultdict(list)
    answers=[]
    for i,((kind,key,outs),case) in enumerate(zip(rows,cases,strict=True)):
        assert str(i)==key and len(outs)==1 and kind==case['kind']
        out=outs[0]
        hits=[match(out['text'],v) for v in case['answers']]
        answer=dict(case=case,output=out,hits=hits)
        counts[kind].append(answer)
        answers.append(answer)
    result={}
    for kind,group in counts.items():
        pairs=[(v,h) for row in group for v,h in zip(row['case']['retained'],row['hits'])]
        result[kind]=dict(requests=len(group),questions=len(pairs),hits=sum(h for _,h in pairs),
                          full=sum(all(row['hits']) for row in group),empty=sum(not norm(row['output']['text']) for row in group),
                          avg_positions=round(sum(row['case']['positions'] for row in group)/len(group),1))
        if kind!='closed' and not tag.startswith('circuit'):
            result[kind].update(visible=sum(v for v,_ in pairs),visible_hits=sum(h and v for v,h in pairs))
    stable=sum(a['hits'][0] and b['hits'][0] for a,b in zip(counts['one'],counts['paraphrase'],strict=True))
    record=dict(digest=hashlib.sha256(artifact(tag).read_bytes()).hexdigest(),conditions=result,
                both_phrasings=stable,paired_questions=len(counts['one']))
    (work/(tag+'-answers.json')).write_text(json.dumps(answers))
    (work/(tag+'-scores.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(tag,stable,'both formulations',sum(x['hits'] for x in result.values()),'hits',flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    for name in sys.argv[1:]:evaluate(name)
