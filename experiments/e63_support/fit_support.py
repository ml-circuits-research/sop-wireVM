"""Estimate feature specificity against a broader background. Use only CLINC validation for selection."""
from collections import Counter,defaultdict
from pathlib import Path
from zipfile import ZipFile
import csv,gzip,hashlib,io,json,os,sys
import numpy as np
from emotions import DATA
from wirevm import parse
from wirevm.tools import intent,utterance
from wirevm.corpus import multiline
from wirevm.converse import open_chat
from train import rows,NAMES
from read_comments import WORK as COMMENTS
from assemble_context import build
from fit import save

WORK=Path(os.getenv('E63_WORK','../external-data/wirevm/e63'))
MODE=2 if '--separate' in sys.argv else 1 if '--scoped' in sys.argv else 0
TAG=['toolVSS-e63','toolVSS-e63b','toolVSS-e63c'][MODE]
ROOT=Path(__file__).parent
if MODE:
    ROOT=ROOT/('main_clause' if MODE==1 else 'nonfinite')


def thanks_ids(split):
    label=str((DATA/'emotions.txt').read_text().splitlines().index('gratitude'))
    with (DATA/(split+'.tsv')).open() as f:
        return {uid for text,labels,uid in csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
                if label in labels.split(',')}


def encode(circuits):
    if not circuits:
        return []
    wires=parse(circuits[-1])
    return intent.features([intent.foreground(wires) if MODE==1 else wires],separate=MODE==2)


def tables():
    classes=Counter()
    positives=defaultdict(Counter)
    total=Counter()
    for _,_,label,circuits in rows('train'):
        if not circuits:
            continue
        xs=encode(circuits)
        total.update(xs)
        if label!='other':
            classes[label]+=1
            positives[label].update(xs)
    print('classes',classes,flush=True)
    omitted=thanks_ids('train')
    docs=0
    universe=set().union(*positives.values())
    with gzip.open(COMMENTS/'train.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if not r['circuits'] or r['source'] in omitted:
                continue
            current=multiline(r['circuits'].split(' || ')[-1])
            total.update(x for x in encode([current]) if x in universe)
            docs+=1
    vocab=np.array(sorted(universe),np.uint64)
    inside=np.array([[positives[k][x] for k in NAMES] for x in vocab],np.int32)
    freq=np.array([total[x] for x in vocab],np.int32)
    sizes=np.array([classes[k] for k in NAMES])
    print('background',docs,'features',len(vocab),flush=True)
    return vocab,inside,freq,sizes,docs


def run():
    ROOT.mkdir(parents=True,exist_ok=True)
    WORK.mkdir(parents=True,exist_ok=True)
    vocab,inside,freq,sizes,docs=tables()
    base=build()
    bot=open_chat(io.BytesIO(base),strategy='toolVSS')
    samples=[]
    for _,_,label,circuits in rows('val'):
        bot.reset()
        bot.respond(dict(circuits=circuits))
        pred=bot.explanation.get('act','other')
        if pred not in NAMES:
            pred='other'
        direct=pred in ('bye','greet') and circuits and utterance.eligible(parse(circuits[-1]),pred)
        xs=encode(circuits)
        loc=vocab.searchsorted(xs).clip(max=len(vocab)-1)
        samples.append((NAMES.index(label),NAMES.index(pred),bool(direct),loc[vocab[loc]==xs]))
    best=None
    traces=[]
    gold,pred,direct=map(np.array,zip(*(r[:3] for r in samples)))
    for beta in (.25,.5,1.,2.,4.):
        weights=((1+beta**2)*inside/(beta**2*sizes[None,:]+freq[:,None])).astype(np.float32)
        scores=np.array([1. if ok else weights[idx,k].max(initial=0) for _,k,ok,idx in samples])
        for threshold in np.arange(1,51)/100:
            chosen=np.where(scores>=threshold,pred,0)
            hit=int(((chosen==gold)&(gold>0)).sum())
            errors=int(((chosen!=gold)&(chosen>0)).sum())
            missed=int(((chosen!=gold)&(gold>0)).sum())
            false=int(((gold==0)&(chosen!=0)).sum())
            quality=2*hit/(2*hit+errors+missed)
            traces.append([beta,threshold,hit,errors,missed,false,quality])
            if best is None or (quality,-false,threshold)>best:
                best=(quality,-false,threshold)
                config=dict(beta=beta,minimum=threshold,correct=hit,errors=errors,missed=missed,unrelated=false,f1=quality)
                keep=(weights>=threshold).any(axis=1)
                extra=dict(support_vocab=vocab[keep],support_matrix=weights[keep],
                           support_min=np.array([threshold],np.float32),support_doc=freq[keep],
                           support_inside=inside[keep].astype(np.uint16))
    with (ROOT/'validation.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['beta','min','correct','errors','missed','unrelated','f1'])
        w.writerows(traces)
    if MODE:
        extra['support_scope']=np.array([MODE],np.int8)
    np.savez_compressed(ROOT/'support.npz',**extra)
    path=WORK/(TAG+'.zip')
    with ZipFile(io.BytesIO(base)) as z:
        with np.load(io.BytesIO(z.read('acts.npz')),allow_pickle=False) as old:
            save(dict(old,**extra),path)
    res=dict(background=docs,features=len(vocab),retained=len(extra['support_vocab']),configurations=len(traces),
             validation_estimate=config,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(res,flush=True)
    (ROOT/'fit.json').write_text(json.dumps(res,indent=2)+'\n')


if __name__=='__main__':
    run()
