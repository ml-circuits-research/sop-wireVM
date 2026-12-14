"""Recover unseen strings from genuine reader output. Hold the field address fixed."""
from pathlib import Path
import os,json,hashlib,sys
from collections import Counter
import numpy as np
from literal import ByteCode
from wirevm.fields import Fields
from wirevm.sop import parse, STR
from wirevm import reading
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))


class Experimental(Fields):
    def __init__(self,dim):
        super().__init__('wireVSS',dim,reading.declared_schema())
        self.code=ByteCode(dim)

    def value_code(self,kind,value):
        if kind==STR and len(value.encode())<=self.code.capacity:
            return self.code.encode(value)
        return super().value_code(kind,value)


def cases(vocab):
    seen=set()
    for task in ['ARC-Easy','ARC-Challenge','HellaSwag','BoolQ']:
        with (base/'e33'/(task+'.jsonl')).open() as f:
            for line in f:
                _,turns,_=json.loads(line)
                for turn in turns:
                    for sop in turn['circuits']:
                        if not sop:continue
                        for i,w in enumerate(parse(sop)):
                            for j,(key,kind,v) in enumerate(w.slots):
                                if kind!=STR or v in vocab or v in seen:continue
                                seen.add(v)
                                yield sop,i,j,w,v


def test(dim,samples,angles):
    enc=Experimental(dim)
    rng=np.random.default_rng(343)
    stats={}
    def record(k,q):
        pred=enc.code.decode(q)
        out=stats.setdefault(k,Counter())
        out['count']+=1
        out['exact']+=int(pred==v)
        out['rejected']+=int(pred is None)
        out['wrong']+=int(pred is not None and pred!=v)
    for z,(sop,i,j,w,v) in enumerate(samples):
        literal=enc.code.encode(v)
        record('literal',literal)
        record('random',rng.standard_normal(dim,dtype='f'))
        p=enc.wire_points(sop)[i]
        tag=enc.tag(w.type,j,w.slots[j][0])
        structure=enc.atom('type:'+w.type)+enc.atom('arity:'+str(len(w.slots)))
        for slot,(key,_,_) in enumerate(w.slots):
            structure+=enc.tag(w.type,slot,key)
        def residual(x):
            return tag*(x-structure*((structure@x)/(structure@structure)))
        record('wire',tag*p)
        record('subtract_shape',residual(p))
        record('arity_'+('1' if len(w.slots)==1 else '2' if len(w.slots)==2 else '3_plus'),residual(p))
        noise=rng.standard_normal(dim,dtype='f')
        noise-=p*((noise@p)/(p@p))
        noise*=np.linalg.norm(p)/np.linalg.norm(noise)
        for angle in [.95,.8,.6,.4,'empirical']:
            cos=angles[z%len(angles)] if angle=='empirical' else angle
            record(str(angle),residual(cos*p+np.sqrt(max(0,1-cos**2))*noise))
    return stats


def main():
    src=(base/'e29/blend/vocab.json').read_bytes()
    samples=[]
    lengths=Counter()
    for case in cases(json.loads(src)):
        n=len(case[-1].encode())
        lengths[n]+=1
        if n<=ByteCode.capacity:samples.append(case)
        if len(samples)==2048:break
    angles=np.load(base/'e34/angles.npy')
    out=dict(inventory_sha256=hashlib.sha256(src).hexdigest(),lengths=lengths,
             sample_sha256=hashlib.sha256(json.dumps([x[-1] for x in samples]).encode()).hexdigest())
    for dim in (2048,4096,8192):
        out[dim]=test(dim,samples,angles)
        print(dim,out[dim],flush=True)
    (root/'recovery.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
