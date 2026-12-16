"""One deterministic renamed-value and unrelated-prefix probe per eligible conversation."""
import json,re
import numpy as np
import torch
from wirevm.reading import Readings
from wirevm.tools import dialogue_space as space
from data_coqa import rows,HERE,CACHE,digest,sentences
import memory_data as data
from evaluate_map import CONFIG,DEVICE,predict,render,restore,score
from experiments.e37_planning.export import publish


def probes():
    allrows=rows('validation')
    labels=np.load(CACHE/'tokens-validation'/'target.npy')
    vocab={t for split in ('train','validation') for r in rows(split) for s in
          [r['story'],*r['questions'],*r['answers']['input_text']] for t in space.pieces(s)}
    for i,r in enumerate(allrows):
        story=r['story']
        _,spans,_=data.inputs(story,[])
        alt='Z'+''.join(chr(97+int(c,16)) for c in digest(('probe'+str(i)).encode())[:15])
        assert alt.lower() not in vocab
        for j,(label,left,right,*_) in enumerate(labels[i]):
            if label!=0 or left!=right:
                continue
            s=space.quote(story,spans,left,right)[0]
            qs=r['questions'][:j+1]
            if not (s.isalpha() and s.istitle()) or s.casefold() in space.pieces(' '.join(qs)):
                continue
            changed=space.WORDS.sub(lambda m:alt if m.group().casefold()==s.casefold() else m.group(),story)
            prefix=next(sentences(allrows[(i+1)%len(allrows)]['story']))
            yield i,j,qs,[(story,s),(changed,alt),(prefix+' '+story,s)]
            break


def enc(story,qs):
    doc,spans,questions=data.inputs(story,qs)
    p=torch.nn.utils.rnn.pad_sequence([torch.as_tensor(q) for q in questions],batch_first=True)
    return torch.as_tensor(doc[None],device=DEVICE),p[None].to(DEVICE),spans


def main():
    tasks=list(probes())
    r=Readings('rvss')
    texts=sorted({t for i,j,qs,items in tasks for story,_ in items for t in sentences(story)}|
                 {q for _,_,qs,_ in tasks for q in qs})
    r.read(texts,jobs=6,chunk=200)
    data.READINGS={digest(t.encode()):r.known[t] for t in texts}
    branches=('current','history','structure')
    models={k:restore(k) for k in branches}
    ledger=[]
    for i,j,qs,items in tasks:
        inputs=[enc(s,qs) for s,_ in items]
        for k,net in models.items():
            values=[]
            hits=[]
            for (story,gold),(doc,q,spans) in zip(items,inputs):
                out=predict(net,doc,q,CONFIG[k])[-1]
                value=render(story,spans,out)
                values.append(space.pieces(value))
                hits.append(int(space.pieces(value)==space.pieces(gold)))
            ledger.append((i,j,k,*hits,int(bool(values[0]) and values[0]==values[2]),int(all(hits))))
    result=dict(eligible=len(tasks),reader=r.cache_key,counts={})
    cols=['original','renamed','insert','same_nonempty','all_three_exact']
    for branch in branches:
        result['counts'][branch]=dict(zip(cols,[sum(r[j] for r in ledger if r[2]==branch) for j in range(3,8)]))
    result['manifest']=publish('toolVSS/evidence-change-v1',['doc','turn','arm',*cols],ledger)
    print(result)
    (HERE/'transfer.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
