"""Stress-test one point per reply. No shape, lengths or target literals supplied to decoding."""
from collections import Counter,defaultdict
from hashlib import sha256
import json,random,sys,time
from recovery import root,base,work,write,measure,relative
import numpy as np
from wirevm import corpus,reading
from wirevm.sop import STR
from wirevm.reply import ReplyFields,ReplyDecoder
from wirevm.stream import convert

def sample():
    pool=defaultdict(list)
    seen=set()
    skip=Counter()
    for _,split,turns in corpus.load('soda-spacy-v1'):
        if split!='test':continue
        for t in convert(turns):
            if t['role']!='assistant':continue
            sops=t['circuits']
            if not sops or not all(sops):
                skip['missing']+=1
                continue
            rows=[relative(s) for s in sops]
            key=tuple(map(tuple,rows))
            if key in seen:continue
            seen.add(key)
            n=sum(map(len,rows))
            if n>128 or len(rows)>24 or any(len(r)>48 or any(len(v)>32 for _,v in r) for r in rows):
                skip['over_limit']+=1
                continue
            group=next(i for i in [7,15,24,40,128] if n<=i)
            pool[str(group)+('-single' if len(rows)==1 else '-multi')].append(sops)
    rng=random.Random(182)
    for k,vals in sorted(pool.items()):
        rng.shuffle(vals)
        print(k,len(vals),flush=True)
    print('skipped',skip,flush=True)
    work.mkdir(parents=True,exist_ok=True)
    write(work/'replies.json',pool)
    write(root/'replies.json',dict(groups={k:len(v) for k,v in pool.items()},skipped=skip))

def run(dim,split):
    start=time.monotonic()
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    enc=ReplyFields(dim,reading.declared_schema())
    dec=ReplyDecoder(enc,vocab)
    pool=json.loads((work/'replies.json').read_text())
    report=dict(dim=dim,split=split,precision="int8" if split else "fp16",literals=len(vocab),groups={},total=Counter(),multi=Counter())
    digest=sha256()
    for group,items in sorted(pool.items(),key=lambda x:int(x[0].split('-')[0])):
        c=Counter()
        n=min(48,len(items)//2)
        for sops in items[split*n:(split+1)*n]:
            digest.update(json.dumps(sops).encode()+b'\0')
            rows=[relative(s) for s in sops]
            available=all(v in vocab for row in rows for _,fields in row for k,t,v in fields if t==STR)
            x=enc.reply(sops).astype('e').astype('f')
            if split:
                from cache import quantize
                x=quantize(enc.reply(sops)).astype('f')/24
            out=dec.reply(x)
            c.update(dict(tested=1,exact=int(rows==out),available=int(available),
                          available_exact=int(available and rows==out),parts=len(rows),
                          spans_ok=int(dec.boundaries(x)==np.cumsum(list(map(len,rows))).tolist())))
            for i,row in enumerate(rows):
                stats=measure(row,out[i] if out and len(out)>i else None,available)
                for key in ['wires','available_wires','wires_ok','forward','forward_ok','back','back_ok','repeated','repeated_ok']:
                    c[key]+=stats[key]
        report['groups'][group]=c
        report['total'].update(c)
        if group.endswith('multi'):report['multi'].update(c)
        print(dim,group,c['available_exact'],c['available'],c['spans_ok'],c['tested'],round(time.monotonic()-start,2),flush=True)
    report.update(seconds=round(time.monotonic()-start,2),digest=digest.hexdigest())
    write(root/f'turns-{split}-{dim}.json',report)
if __name__=='__main__':
    if sys.argv[1]=='sample':sample()
    else:run(int(sys.argv[1]),int(sys.argv[2]))
