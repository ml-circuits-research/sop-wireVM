"""Cache signed BPE sequences. Positive targets are scored, negative context tokens are visible only."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import csv,json,random,sys,os,time
import numpy as np
from tokenizers import Tokenizer,models,pre_tokenizers,trainers,decoders
from wirevm import corpus
from wirevm.stream import convert

root=Path(__file__).resolve().parent
prev=root.parent/'e16_transfer'
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e17'
cache=base/'bpe'
length=512
size=5355
roles=['<|user|>','<|assistant|>','<|end|>']
def write(path,data):
    tmp=path.with_suffix('.partial')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)

def examples(name):
    for uid,split,turns in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in turns):continue
        ts=convert(turns)
        if any(t['role']=='assistant' for t in ts):yield uid,ts

def tokenizer(names):
    path=cache/'tokenizer.json'
    if path.exists():return Tokenizer.from_file(str(path))
    tok=Tokenizer(models.BPE())
    tok.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=True)
    tok.decoder=decoders.ByteLevel()
    config=trainers.BpeTrainer(vocab_size=size,initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
                               special_tokens=roles,show_progress=False)
    tok.train_from_iterator((t['text'] for name in names for _,ts in examples(name) for t in ts),config)
    assert tok.get_vocab_size()==size and [tok.token_to_id(x) for x in roles]==[0,1,2]
    tok.save(str(path))
    return tok

def encode(tok,ts,scored=True):
    seq=[]
    for t in ts:
        bot=t['role']=='assistant'
        sign=1 if bot and scored else -1
        seq.append(-2 if bot else -1)
        tokens=tok.encode(t['text']).ids
        assert all(i>=3 for i in tokens)
        seq.extend(sign*(i+1) for i in tokens)
        seq.append(sign*3)
    return seq

def save(name,samples,tok,extra):
    file=cache/(name+'.npz')
    digest=sha256()
    rows=[]
    sizes=[]
    for uid,ts,context in samples:
        digest.update((uid+'\n').encode())
        seq=encode(tok,context,False)+encode(tok,ts)
        assert any(i>0 for i in seq)
        sizes.append(len(seq))
        rows.extend(seq)
    values=np.asarray(rows,dtype=np.int16)
    offsets=np.cumsum([0]+sizes,dtype=np.int64)
    meta=dict(items=len(sizes),tokens=len(values),targets=int((values>0).sum()),ids=digest.hexdigest(),
              tokenizer=sha256((cache/'tokenizer.json').read_bytes()).hexdigest(),**extra)
    with file.with_suffix('.tmp').open('wb') as f:
        np.savez(f,values=values,offsets=offsets,meta=json.dumps(meta))
    file.with_suffix('.tmp').replace(file)
    return meta

def pretrain():
    plan=json.loads((prev/'train.json').read_text())['planned']
    cache.mkdir(exist_ok=True,parents=True)
    tok=tokenizer(plan[:4])
    report={}
    for name in plan:
        path=corpus.folder(name)/'manifest.csv'
        while not path.exists():time.sleep(10)
        with path.open() as f:digest=next(csv.DictReader(f))['sha256']
        file=cache/(name+'.npz')
        if file.exists():
            with np.load(file) as f:meta=json.loads(str(f['meta']))
            assert meta['source']==digest and meta['tokenizer']==sha256((cache/'tokenizer.json').read_bytes()).hexdigest()
        else:
            meta=save(name,((uid,ts,[]) for uid,ts in examples(name)),tok,dict(source=digest))
        report[name]=meta
        write(root/'bpe-data.json',report)
        print(name,meta['items'],meta['targets'],flush=True)

if __name__=='__main__':pretrain()
