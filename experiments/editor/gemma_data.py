"""Original FunctionGemma SentencePiece. Only serialized SOP calls and the turn delimiter receive loss."""
from multiprocessing import get_context
import numpy as np
import sentencepiece as sp
from shared import *


def foundation():
    folder=Path.home()/'.cache/huggingface/hub/models--unsloth--functiongemma-270m-it/snapshots/79eaaa84125b897f5a0ad6638362b864fec813ad'
    return Path(os.environ.get('FUNCTIONGEMMA_ROOT',folder))


def tokenizer():
    path=foundation()/'tokenizer.model'
    assert sha256(path.read_bytes()).hexdigest()=='aa009fcbc3589a9904d30d04834094fea4653c2ac6d2de2cd1262d4f7a50ceb3'
    codec=sp.SentencePieceProcessor(model_file=str(path))
    assert codec.piece_to_id('<end_of_turn>')==106
    return codec


def encode(codec,s,history,text):
    clean=lambda x:x.replace('<','‹').replace('>','›')
    history=[(clean(a),clean(b)) for a,b in history]
    return [codec.bos_id(),*codec.encode(prompt(scene_text(s),history,clean(text)))]


def part(i):
    records=[]
    codec=tokenizer()
    for episode in CHUNKS[i]:
        for s,history,r in prepared(episode):
            inputs=encode(codec,s,history,r['text'])
            target=codec.encode(r['calls'])
            if codec.decode(target)!=r['calls']:
                raise ValueError('lossy SOP tokenization')
            records.append((r['split']=='dev',len(inputs),inputs+target+[106]))
    return records


if __name__=='__main__':
    rows=list(episodes())
    CHUNKS=[rows[i:i+512] for i in range(0,len(rows),512)]
    offsets=[0]
    tokens=[]
    prefix=[]
    valid=[]
    with get_context('fork').Pool(12) as pool:
        for records in pool.imap(part,range(len(CHUNKS))):
            for val,n,toks in records:
                offsets.append(offsets[-1]+len(toks))
                tokens.append(np.asarray(toks,np.int32))
                prefix.append(n)
                valid.append(val)
    lens=np.diff(offsets)
    print('lengths',np.percentile(lens,[0,25,50,90,95,99,100]),'target',np.mean(lens-prefix))
    print(len(tokens),sum(valid),offsets[-1])
    if VARIED:assert len(valid)-sum(valid)==specification()['counts']['train.turns']
    np.savez(WORK/'gemma-data.npz',tokens=np.concatenate(tokens),offsets=offsets,prefix=prefix,dev=valid,digest=fingerprint())
