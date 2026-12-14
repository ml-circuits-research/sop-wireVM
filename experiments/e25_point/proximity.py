"""Isolate literal decisions with oracle slot positions. Only calibration selects the two cutoffs."""
import json,sys,math,statistics,itertools
from pathlib import Path
import torch,numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e24_hundred'))
from suite import dataset,terms,work,base,sop,reading
from wirevm import assistant,archive
from wirevm.circuit import CircuitVSS
from wirevm.reply import ReplyFields
from wirevm.recent import choose,RecentReply,RecentWire
from wirevm.vss import DEVICE
from wirevm.point import PointVSA
def checkpoint(tag):
    if tag=='circuit':
        cfg,w=archive.unpack(base/'models/e19/direct/practice-12.zip')
        net=CircuitVSS(**cfg['config'])
        enc=ReplyFields(net.dim,reading.declared_schema())
        dec=RecentReply(enc,json.loads((base/'models/e16/current/vocab.json').read_text()))
        codec=None
    else:
        cfg,w=archive.unpack(base/'models/e25'/tag/'assistant.zip')
        net=PointVSA(cfg['width'],cfg['layers'])
        codec=assistant.Codec(cfg['schema'],cfg['vocab'],None,build_book=False)
        dec=RecentWire(codec.enc,net,codec.vocab,max_wires=48)
    net.load_state_dict(w)
    return net.to(DEVICE).eval(),codec,dec

def queries(tag,net,codec,enc,rows):
    for start in range(0,len(rows),48):
        part=rows[start:start+48]
        if tag=='circuit':
            x=torch.as_tensor(np.stack([enc.reply(u['circuits']) for i,s,n,(u,r) in part]),device=DEVICE)
            points=net(x[:,None],torch.zeros((len(part),1),dtype=torch.long,device=DEVICE)).cpu().numpy()
        else:
            seq=[list(codec.rows(ts)) for i,s,n,ts in part]
            x=np.zeros((len(part),max(map(len,seq)),assistant.DIM+assistant.ATOM_DIM),dtype='f')
            for j,rr in enumerate(seq):x[j,:len(rr)]=np.stack([p for p,_,_ in rr])
            points=net.project(net.encode(torch.as_tensor(x,device=DEVICE))).cpu().numpy()
        for j,(i,s,n,ts) in enumerate(part):
            u,r=ts[-2:]
            recent=list(dict.fromkeys(reversed(terms(u))))
            if tag=='circuit':
                _,ends=enc.flatten(r['circuits'])
                h=enc.header(ends)
                p=points[j]-(points[j]@h/(h@h))*h
                pos=0
            else:
                pos=len(seq[j])-len(list(codec.rows([r])))
                recent=list(dict.fromkeys(reversed([v for _,source,_ in seq[j][:pos] for v in source])))
            for c in r['circuits']:
                for w in sop.parse(c):
                    vector=p*enc.atom('pos:'+str(pos)) if tag=='circuit' else points[j,pos]
                    for k,(key,kind,v) in enumerate(w.slots):
                        if kind==sop.STR:
                            yield vector*enc.tag(w.type,k,key),v,recent,s
                    pos+=1
                if tag!='circuit':pos+=1

def evaluate(tag,net,codec,dec):
    if '-mix-' in tag:
        from panel import soda
        rows=[(j,'cal' if j<1024 else 'test',0,ts[:4]) for j,(_,_,ts) in enumerate(soda())]
    else:rows=[row for row in dataset() if row[1]!='train']
    values=[]
    it=queries(tag,net,codec,dec.enc,rows)
    while batch:=list(itertools.islice(it,256)):
        dec.context([])
        hits=dec.strings([q for q,*_ in batch],2)
        for (q,target,history,split),rank in zip(batch,hits,strict=True):
            z=float(np.linalg.norm(q))*math.sqrt(dec.enc.dim)
            recent=[(float(q@dec.enc.value_code(sop.STR,w))/z,w) for w in history]
            top=[(score/z,v) for score,_,v in rank]+[(s,v) for s,v in recent if v not in dec.known]
            top.sort(reverse=True)
            values.append((split,target,top[0],recent,top[0][0]-top[1][0]))
    cal=[row for row in values if row[0]=='cal']
    test=[row for row in values if row[0]=='test']
    def score(rows,minimum,gap,detail=False):
        out=dict(n=len(rows),present=0,base=0,selected=0,gains=0,losses=0,losses_absent=0,changed=0)
        for split,target,(best,original),recent,delta in rows:
            pred=(choose(recent,best,minimum,gap) or (best,original))[1]
            if not detail:
                out['selected']+=pred==target
                continue
            present=any(v==target for _,v in recent)
            out['present']+=present
            out['changed']+=pred!=original
            out['base']+=original==target
            out['selected']+=pred==target
            out['gains']+=pred==target and original!=target
            out['losses']+=pred!=target and original==target
            out['losses_absent']+=not present and pred!=target and original==target
        return out
    options=[(t,g) for t in (1.,.3,.2,.15,.1,.08,.06,.05,.04,.03,.02,.01,0.) for g in (0.,.002,.005,.01,.02,.05,.1,1.)]
    threshold=max(options,key=lambda p:score(cal,*p)['selected'])
    result=dict(model=tag,minimum=threshold[0],gap=threshold[1],cal=score(cal,*threshold,True),test=score(test,*threshold,True))
    for label,subset in [('correct',[v for v in test if v[1]==v[2][1]]),('wrong',[v for v in test if v[1]!=v[2][1]])]:
        result[label]=dict(n=len(subset),median_gap=statistics.median(v[-1] for v in subset) if subset else None)
    print(result,flush=True)
    (root/(tag+'-policy.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    with torch.inference_mode():
        for t in sys.argv[1:]:evaluate(t,*checkpoint(t))
