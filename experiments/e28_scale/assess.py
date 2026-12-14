"""Run all final artifacts through the same E25 dialogue panels without training on labels."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json,sys,os,hashlib,torch
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root.parent/'e19_circuits'),str(root.parent/'e25_point')]
import generate,quality
from panel import sessions,base
work=base/'e28'
models=base/'models'
def artifact(tag):
    if tag=='circuit1':return models/'e19/direct/focused.zip'
    if tag=='circuit2':return models/'e19/e28-double/focused.zip'
    if tag.split('-')[0] in {k+str(n) for k in ('wire','point','circuit') for n in (6,12)}:
        key,epoch=tag.split('-')
        return models/'e29'/key/epoch/('circuit.zip' if tag.startswith('circuit') else 'chat.zip')
    if tag not in ('wire','point'):raise ValueError(tag)
    return work/'paired'/(tag+'-focused')/'chat.zip'

@torch.inference_mode()
def predict(arg):
    tag,part,chunk=arg
    path=artifact(tag)
    torch.set_num_threads(1)
    if tag.startswith('circuit'):
        import evaluate as e
        net=e.load(path)
        enc=e.ReplyFields(8192,e.reading.declared_schema())
        vocabulary=base/'e29/blend/vocab.json' if '-' in tag else models/'e16/current/vocab.json'
        decoder=e.ReplyDecoder(enc,json.loads(vocabulary.read_text()))
        nl=e.decode_nl.load(models/'e16/current/decodeNL.zip')
        data=[dict(turn=str(i+1),input=t['circuits']) for _,_,ts in chunk for i,t in enumerate(ts)]
        answers=e.dialogue(net,enc,decoder,nl,data)
        for r in answers:
            r.update(circuits=r.pop('output'),status='complete' if r['text'] else 'empty',trimmed=0,drift=0)
    else:
        generate.resolve=lambda _:path
        return generate.predict(('archive',None,chunk))
    results=[]
    assert len(answers)==len(data)
    i=0
    for d,uid,ts in chunk:
        results.append([d,uid,answers[i:i+len(ts)]])
        i+=len(ts)
    return results

def run(tag):
    path=artifact(tag)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    inputs=sessions()
    jobs=int(os.environ.get('EVAL_JOBS',6))
    answers=[None]*len(inputs)
    with ProcessPoolExecutor(jobs) as pool:
        for i,batch in enumerate(pool.map(predict,[(tag,k,inputs[k::jobs]) for k in range(jobs)])):
            answers[i::jobs]=batch
    assert sum(len(items) for _,_,items in answers)==2148
    (work/(tag+'-free.json')).write_text(json.dumps(answers))
    quality.work=work
    _,df,n=quality.prepare()
    result=quality.grade(tag,inputs,df,n)
    result['sha256']=digest
    for d in ['soda','social']:
        metrics=result[d]['metrics']
        assert len(metrics)==24
        if tag.startswith(('point','circuit')):metrics['drift']=None
        if tag.startswith('circuit'):metrics['trimmed']=None
    (work/(tag+'-quality.json')).write_text(json.dumps(result,indent=2)+'\n')
    print('graded',tag,digest,result['contrast'],flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    for tag in sys.argv[1:]:run(tag)
