"""Use the E25 free test path and cached panels for a different set of checkpoints."""
from concurrent.futures import ProcessPoolExecutor
import time,json,sys,os,torch
from score import root,work,wait
import generate,quality
from panel import sessions

def batch(args):
    path,rows=args
    generate.resolve=lambda tag:path
    return generate.predict(('archive',None,rows))

def run(tag):
    path=wait(tag)/'chat.zip'
    inputs=sessions()
    start=time.monotonic()
    jobs=int(os.getenv('EVAL_JOBS','10'))
    outputs=[None]*len(inputs)
    with ProcessPoolExecutor(jobs) as pool:
        for i,rows in enumerate(pool.map(batch,[(path,inputs[j::jobs]) for j in range(jobs)])):
            outputs[i::jobs]=rows
    (work/(tag+'-free.json')).write_text(json.dumps(outputs))
    quality.work=work
    _,df,n=quality.prepare()
    result=quality.grade(tag,inputs,df,n)
    (root/(tag+'-quality.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(tag,round(time.monotonic()-start),result['contrast'],flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    for t in sys.argv[1:]:run(t)
