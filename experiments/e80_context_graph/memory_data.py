"""Target and feature channels are built separately. No reference text in a model input."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import os,sys,json,hashlib,time,io,csv,gzip
import numpy as np
from data_coqa import HERE,CACHE,digest,rows,sentences
from wirevm.corpus import multiline
from wirevm.tools import dialogue_space as space

ACTIONS=['quote','yes','no','unknown','other']
READINGS={}


def graph_cache(split):
    folder=CACHE/('rvss-'+split)
    record=json.loads((HERE/(folder.name+'.json')).read_text())
    found={}
    h=hashlib.sha256()
    for p in sorted(folder.glob('*.csv.gz')):
        raw=gzip.decompress(p.read_bytes())
        h.update(raw)
        for row in csv.DictReader(io.StringIO(raw.decode())):
            found[row['text_sha']]=multiline(row['syntax']) if row['syntax'] else None
    assert h.hexdigest()==record['syntax']
    return found


def story_parts(text):
    offset=0
    for part in sentences(text):
        offset=text.index(part,offset)
        yield offset,part,READINGS.get(digest(part.encode()))
        offset+=len(part)


def inputs(story,questions):
    vocab={}
    words,spans=space.encode(story_parts(story),vocab)
    prompts=[]
    for q in questions:
        encoded,_=space.encode([(0,q,READINGS.get(digest(q.encode())))],vocab)
        prompts.append(encoded)
    return words,spans,prompts


def targets(story,spans,answers):
    # Quoted spans must come from the highlighted rationale. Gold positions
    # supervise training only. Free-form targets remain in the denominator.
    words=[story[i:j].casefold() for i,j in spans]
    out=[]
    lefts=np.asarray([i for i,j in spans])
    rights=np.asarray([j for i,j in spans])
    for text,start,end in zip(*(answers[k] for k in ('input_text','answer_start','answer_end')),strict=True):
        lo=int(np.searchsorted(rights,start,side='right'))
        hi=int(np.searchsorted(lefts,end,side='left'))-1
        if not (0<=start<end<=len(story) and lo<=hi):
            lo=hi=-1
        literal=space.pieces(text)
        label='other'
        a=b=-1
        if len(literal)==1 and literal[0] in ACTIONS[1:4]:
            label=literal[0]
        elif literal and lo>=0:
            for i in range(lo,hi-len(literal)+2):
                if words[i:i+len(literal)]==literal:
                    a,b=i,i+len(literal)-1
                    label='quote'
                    break
        out.append([ACTIONS.index(label),a,b,lo,hi])
    return out


def process(row):
    story=row['story']
    doc,spans,qs=inputs(story,row['questions'])
    return doc,qs,np.array(targets(story,spans,row['answers']),np.int32)


def prepare(split,syntax):
    global READINGS
    data=rows(split)
    READINGS=graph_cache(split) if syntax else {}
    name=('graph' if syntax else 'tokens')+'-'+split
    t=time.time()
    with ProcessPoolExecutor(int(os.getenv('COQA_WORKERS',6))) as pool:
        samples=list(pool.map(process,data,chunksize=10))
    lengths=np.asarray([[len(d),len(q),max(map(len,q))] for d,q,_ in samples],np.int32)
    n=len(samples)
    m,k,w=lengths.max(axis=0)
    docs=np.zeros((n,m,space.WIDTH),np.int32)
    questions=np.zeros((n,k,w,space.WIDTH),np.int32)
    y=np.full((n,k,5),-1,np.int32)
    folder=CACHE/name
    folder.mkdir(exist_ok=True)
    for i,(d,q,gold) in enumerate(samples):
        docs[i,:len(d)]=d
        for j,p in enumerate(q):
            questions[i,j,:len(p)]=p
        y[i,:len(gold)]=gold
    hashes={}
    for key,a in dict(doc=docs,q=questions,target=y,length=lengths).items():
        hashes[key]=hashlib.sha256(a.data).hexdigest()
        np.save(folder/(key+'.npy'),a,allow_pickle=False)
    if syntax:
        alternative=CACHE/('tokens-'+split)
        for key,a in dict(doc=docs,q=questions,target=y,length=lengths).items():
            shared=np.load(alternative/(key+'.npy'),mmap_mode='r')
            if a.ndim>=3 and a.shape[-1]==space.WIDTH:
                assert np.array_equal(shared[...,:3],a[...,:3])
            else:
                assert np.array_equal(shared,a)
    record=dict(hashes=hashes,shape=lengths.max(axis=0).tolist(),n=n,
                targets={t:int(np.sum(y[...,0]==i)) for i,t in enumerate(ACTIONS)},
                empty=int(sum(not len(q) for _,qs,_ in samples for q in qs)),
                edges=int(np.count_nonzero(docs[:,:,5::2])+np.count_nonzero(questions[:,:,:,5::2])),
                with_support=int((y[...,3]>=0).sum()))
    (HERE/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(name,record['targets'],record['shape'],record['edges'],time.time()-t,flush=True)


if __name__=='__main__':
    for s in sys.argv[2:]:
        prepare(s,sys.argv[1]=='graph')
