"""Hold all decoders to the same unseen circuit/text pairs from newly processed conversation data."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import random
from wirevm import corpus, decode_nl


def compare(sets, models, sample, keys=None):
    seen=set()
    for name in sets:
        for _,split,ts in corpus.load(name):
            if split=='train':
                seen.update(text for t in ts for text,sop in zip(t['texts'],t['circuits']) if sop)
    extra=set()
    if keys:
        raw=keys.read_bytes()
        if len(raw)%32:
            raise ValueError("Invalid train key file")
        extra={raw[i:i+32] for i in range(0,len(raw),32)}
        del raw
    candidates={}
    for _,split,ts in corpus.load('scale-soda-0000'):
        if split=='test':
            for t in ts:
                for text,sop in zip(t['texts'],t['circuits']):
                    if sop and text not in seen and hashlib.sha256(text.encode()).digest() not in extra:
                        candidates[text]=sop
    report={name:Counter() for name in models}
    examples=[]
    for text,sop in random.Random(88).sample(sorted(candidates.items()),sample):
        words=[w for w,_ in decode_nl.features(sop)]
        aligned=decode_nl.align(words,text)
        line={'text':text,'sop':sop}
        for name,net in models.items():
            out,tokens=net.decode(sop)
            line[name]=out
            r=report[name]
            r['sentences']+=1
            r['all_literals']+=Counter(tokens)==Counter(words)
            r['exact']+=out==text
            if aligned:
                r['alignable']+=1
                same=tokens==[words[i] for i in aligned[0]]
                r['same_order']+=same
                line[name+'_order']=same
        if aligned and not all(line[k+'_order'] for k in models) and len(examples)<24:
            examples.append(line)
    return dict(seed=88,additional_train_keys=len(extra),excluded_train_sets=sets,eligible=len(candidates),results=report,examples=examples)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--sample',type=int,default=2048)
    ap.add_argument('--scaled',action='store_true')
    args=ap.parse_args()
    sets=json.loads((Path(__file__).parents[1]/'e10_chat'/'realize2.json').read_text())['data']
    models={name:decode_nl.load(args.models/name/'decodeNL.zip') for name in ['assistant','realize2']}
    keys=None
    if args.scaled:
        folder=args.models/'decoder-scale'
        keys=folder/'train-keys.bin'
        report=json.loads(Path(__file__).with_name('decoder-train.json').read_text())
        assert len(report['completed'])==len(report['sources'])*report['epochs']
        assert keys.stat().st_size==32*report['sentences']
        models['scaled']=decode_nl.load(folder/'decodeNL.zip')
    print(json.dumps(compare(sets,models,args.sample,keys),indent=2))
