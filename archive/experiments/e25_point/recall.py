"""Free three-turn recall for a training subset. Compare to the full runs in quality.py."""
from generate import predict
from panel import norm,root,corpus
import json,sys

def run(tag):
    rows=[(uid,ts) for uid,s,ts in corpus.load('paired-recall') if s=='test']
    inputs=[('paired-recall',uid,ts[::2]) for uid,ts in rows]
    outputs=predict((tag,None,inputs))
    hits=[]
    for (uid,ts),(_,key,answers) in zip(rows,outputs,strict=True):
        assert uid==key
        hits.append(norm(ts[-1]['text'])==norm(answers[-1]['text']))
    result=dict(n=len(hits),exact=sum(hits),both=sum(x and y for x,y in zip(hits[::2],hits[1::2])))
    print(result)
    (root/(tag+'-recall.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run(sys.argv[1])
