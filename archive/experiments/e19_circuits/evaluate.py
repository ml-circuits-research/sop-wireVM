"""Read the predicted point directly. Never retrieve a response or regenerate a missing one."""
from collections import Counter
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from wirevm import archive,corpus,reading,decode_nl
from wirevm.circuit import CircuitVSS
from wirevm.reply import ReplyFields,ReplyDecoder
from wirevm.compose import materialize
from wirevm.sop import parse
from wirevm.vss import DEVICE
from wirevm.stream import convert
from recovery import root,base,work,write
sys.path.insert(0,str(root.parent/'e17_review'))
from panels import inputs,panels

def load(path):
    cfg,state=archive.unpack(path)
    if cfg['architecture']!='circuitVSS-reply':raise ValueError('incompatible architecture')
    net=CircuitVSS(**cfg['config'])
    net.load_state_dict(state)
    return net.to(DEVICE).eval()

def predict(net,history,roles):
    x=torch.as_tensor(np.stack(history[-net.context+1:]),device=DEVICE)
    ids=torch.as_tensor(roles[-net.context+1:],device=DEVICE)
    return net(x[None],ids[None])[0]

def validate(records):
    script="""import {readFileSync} from 'node:fs'
globalThis.fetch=async u=>{if(u.protocol!=='file:')throw Error('local only');return new Response(readFileSync(u))}
const {validateSyntax}=await import('./docs/build/nlu/soplang-nlu.mjs')
const rows=JSON.parse(readFileSync(0,'utf8'))
console.log(JSON.stringify(rows.map(r=>r.output.length>0 && r.output.every((s,i)=>validateSyntax(r.sentences[i],s).valid))))"""
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',script],
        cwd=root.parents[2]/'nlu-demo',input=json.dumps(records).encode()))

def dialogue(net,enc,decoder,nl,data):
    records=[]
    for row in data:
        if row['turn']=='1':
            history,roles,words=[],[],set()
        t=time.monotonic()
        history.append(enc.reply(row['input']))
        roles.append(0)
        words.update(v for sop in row['input'] for w in parse(sop) for _,v in w.strings())
        decoder.context(words)
        point=predict(net,history,roles).cpu().numpy()
        result=decoder.reply(point)
        sops=[materialize(part) for part in result or []]
        sentences=[nl.decode(sop)[0] for sop in sops]
        # Only a decoded reply is placed in the conversation. No hidden fallback.
        similarity=None
        if sops:
            actual=enc.reply(sops)
            history.append(actual)
            roles.append(1)
            similarity=round(float(point@actual/enc.dim),5)
        records.append(dict(text=' '.join(sentences),sentences=sentences,output=sops,
                            cosine=similarity,ms=round((time.monotonic()-t)*1000,2)))
    for record,valid in zip(records,validate(records),strict=True):
        record['valid']=valid
    return records

def examples(enc,name,limit):
    rows=[]
    for _,split,ts in corpus.load(name):
        if split!='test' or not all(all(t['circuits']) for t in ts):continue
        seq=convert(ts)
        # One sample per dialogue. Compare with another real assistant reply in that dialogue.
        ix=[i for i,t in enumerate(seq) if i and t['role']=='assistant']
        if len(ix)<2:continue
        i=ix[len(ix)//2-1]
        j=ix[len(ix)//2]
        yield ([enc.reply(t['circuits']) for t in seq[:i]],
               [('user','assistant','system').index(t['role']) for t in seq[:i]],
               enc.reply(seq[i]['circuits']),enc.reply(seq[j]['circuits']))
        rows.append(i)
        if len(rows)==limit:return

def diagnostic(net,cases):
    # Correct next-turn direction, same-dialogue distractor and shuffled-history control.
    points=torch.stack([predict(net,h,r) for h,r,a,b in cases])
    a,b=[torch.as_tensor(np.stack(x),device=DEVICE) for x in zip(*[c[2:] for c in cases])]
    real=F.cosine_similarity(points,a)
    wrong=F.cosine_similarity(points,b)
    shifted=F.cosine_similarity(points.roll(1,0),a)
    return dict(count=len(real),correct=round(real.mean().item(),6),wrong=round(wrong.mean().item(),6),
                preferred=int((real>wrong).sum()),ties=int((real==wrong).sum()),
                shuffled=round(shifted.mean().item(),6),context_gain=round((real-shifted).mean().item(),6),
                self_similarity=round(F.cosine_similarity(points,points.roll(1,0)).mean().item(),6))

@torch.inference_mode()
def evaluate(name,labels):
    dest=root/name
    models=base/'models'
    report=json.loads((dest/'train.json').read_text())
    enc=ReplyFields(report['arguments']['dim'],reading.declared_schema())
    vocab=json.loads((models/'e16/current/vocab.json').read_text())
    decoder=ReplyDecoder(enc,vocab)
    nl=decode_nl.load(models/'e16/current/decodeNL.zip')
    sources={k:list(examples(enc,k,256)) for k in ('soda-spacy-v1','paired-social')}
    print('probes',[(k,len(v)) for k,v in sources.items()],flush=True)
    for label in labels:
        path=models/'e19'/name/(label+'.zip')
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        assert sha==next(x['sha256'] for x in report['stages'] if x['stage']==label)
        net=load(path)
        counts=Counter()
        summary=dict(sha256=sha,diagnostic={k:diagnostic(net,rows) for k,rows in sources.items()})
        print(label,summary['diagnostic'],flush=True)
        social=[]
        for panel in panels:
            data=inputs(panel)
            records=dialogue(net,enc,decoder,nl,data)
            write(dest/f'{panel}-{label}.json',records)
            for item,record in zip(data,records,strict=True):
                if item['group']!='social':continue
                text=record['text']
                social.append(text)
                counts.update(dict(turns=1,decoded=int(bool(text)),valid=int(record['valid']),
                                   multi=int(len(record['sentences'])>1),questions=int('?' in text)))
        summary['social']=dict(counts,distinct=len(set(social)-{''}),frequent=Counter(social).most_common(5))
        print(label,summary['social'],flush=True)
        write(dest/f'{label}.json',summary)

if __name__=='__main__':
    torch.set_num_threads(1)
    evaluate(sys.argv[1],sys.argv[2:])
