"""Build a compact posting list and choose the gate on validation data only."""
import csv,gzip,hashlib,io,json,os
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import intent
from read import ROOT,WORK
from experiments.e58_replies.assemble import assemble
from fit import save
from zipfile import ZipFile

with (ROOT/'intents.csv').open() as f:
    TARGET={r['intent']:r['action'] for r in csv.DictReader(f)}
NAMES=['other']+sorted(TARGET.values())


def rows(split):
    name=Path('dataset/toolVSS')/f'clinc-e60-{split}-v1'
    source=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/name
    raw=gzip.decompress((source/'manifest.csv.gz').read_bytes())
    assert raw==(name/'manifest.csv').read_bytes()
    expected=json.loads((ROOT/'input.json').read_text())['splits'][split]['sha256']
    assert hashlib.sha256(raw).hexdigest()==expected
    seq=0
    for part in csv.DictReader(io.StringIO(raw.decode())):
        data=gzip.decompress((source/part['part']).read_bytes())
        assert hashlib.sha256(data).hexdigest()==part['sha256_uncompressed']
        assert data.count(b'\n')==int(part['records'])+1<=1000
        for row in csv.DictReader(io.StringIO(data.decode())):
            if row['status'] in ('ok','unread'):
                circuits=[multiline(c) for c in row['circuits'].split(' || ')] if row['status']=='ok' else []
                yield seq,row,TARGET.get(row['intent'],'other'),circuits
            seq+=1


def encode(circuits):
    return intent.features([parse(c) for c in circuits])


def fit():
    labels=[]
    source=[]
    postings=defaultdict(list)
    for seq,_,label,c in rows('train'):
        if not c:
            continue
        for feat in encode(c):
            postings[feat].append(len(labels))
        labels.append(NAMES.index(label))
        source.append(seq)
    vocab=sorted(postings)
    groups=[postings[v] for v in vocab]
    freq=np.array([len(g) for g in groups])
    idf=1+np.log((len(labels)+1)/(freq+1))
    doc=np.concatenate(groups)
    scale=np.bincount(doc,weights=np.repeat(idf**2,freq),minlength=len(labels))
    return dict(intent_labels=np.array(labels,dtype=np.uint8),intent_source=np.array(source,dtype=np.uint16),
                intent_names=np.array(NAMES),intent_vocab=np.array(vocab,dtype=np.uint64),
                intent_start=np.cumsum([0,*freq],dtype=np.uint32),intent_rows=doc.astype(np.uint16),
                intent_idf=idf.astype(np.float32),intent_scale=(1/np.sqrt(np.maximum(scale,1))).astype(np.float32),
                intent_unseen=np.array([np.median(idf)],dtype=np.float32))


def select(policy):
    traces={k:[] for k in (1,3,7)}
    for _,_,act,circuits in rows('val'):
        ids,scores=intent.neighbors(encode(circuits),policy,7)
        for k,items in traces.items():
            choice,score=intent.vote(policy,ids[:k],scores[:k])
            items.append((NAMES.index(act),choice,score))
    trials=[]
    for k,items in traces.items():
        gold,guess,score=np.array(items).T
        for threshold in np.arange(1,101)/100:
            pred=np.where(score>=threshold,guess,0)
            tp=int(((gold==pred)&(gold>0)).sum())
            fp=int(((gold!=pred)&(pred>0)).sum())
            fn=int(((gold!=pred)&(gold>0)).sum())
            rate=float(((pred!=0)&(gold==0)).sum()/(gold==0).sum())
            if rate<=.01:
                trials.append(dict(k=k,threshold=float(threshold),f1=2*tp/(2*tp+fp+fn),
                                   true_pos=tp,false_pos=fp,false_neg=fn,negative_rate=rate))
    return max(trials,key=lambda r:(r['f1'],-r['negative_rate'],r['threshold']))


def bundle(supplement,out):
    with ZipFile(io.BytesIO(assemble())) as z:
        with np.load(io.BytesIO(z.read('acts.npz')),allow_pickle=False) as base:
            policy=dict(base)
    save(dict(policy,**supplement),out)
    return hashlib.sha256(out.read_bytes()).hexdigest()


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    policy=fit()
    print('features',len(policy['intent_vocab']),flush=True)
    chosen=select(policy)
    policy.update(intent_k=np.array([chosen['k']]),intent_threshold=np.array([chosen['threshold']]))
    out=WORK/'toolVSS-e60.zip'
    fingerprint=bundle(policy,out)
    np.savez_compressed(WORK/'intent.npz',**policy)
    report=dict(rows=len(policy['intent_labels']),labels=Counter(NAMES[i] for i in policy['intent_labels']),
                features=len(policy['intent_vocab']),validation=chosen,sha256=fingerprint,bytes=out.stat().st_size)
    (ROOT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)
