"""Original FunctionGemma SentencePiece. Only serialized SOP calls and the turn delimiter receive loss."""
from multiprocessing import get_context
from functools import lru_cache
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


def encode(codec,s,text,syntax):
    return [codec.bos_id(),*codec.encode(s.prompt(text,syntax))]


@lru_cache(1)
def worker_codec():
    return tokenizer()


def example(s,r):
    codec=worker_codec()
    inputs=encode(codec,s,r['text'],r['syntax'])
    target=codec.encode(r['calls'])
    if len(inputs)+LIMITS['programTokens']>LIMITS['languageTokens'] or len(target)+1>LIMITS['programTokens']:
        raise ValueError(f"{r['session']} turn {r['turn']} exceeds language context ({len(inputs)} input, {len(target)+1} output)")
    if codec.decode(target)!=r['calls']:
        raise ValueError('lossy SOP tokenization')
    return r['split']=='dev',len(inputs),inputs+target+[106]


def part(sessions):
    return [example(s,r) for episode in sessions for s,r in prepared(episode)]


def prepare(source=None):
    groups=batches_of_sessions(episodes() if source is None else source)
    offsets=[0]
    tokens=[]
    prefix=[]
    valid=[]
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','8'))) as pool:
        for records in pool.imap(part,groups):
            for val,n,toks in records:
                offsets.append(offsets[-1]+len(toks))
                tokens.append(np.asarray(toks,np.int32))
                prefix.append(n)
                valid.append(val)
    lens=np.diff(offsets)
    print('lengths',np.percentile(lens,[0,25,50,90,95,99,100]),'target',np.mean(lens-prefix))
    print(len(tokens),sum(valid),offsets[-1])
    if VARIED and source is None:assert len(valid)-sum(valid)==specification()['counts']['train.turns']
    return dict(tokens=np.concatenate(tokens),offsets=np.asarray(offsets),prefix=np.asarray(prefix),dev=np.asarray(valid),digest=fingerprint(),input_contract='current-request-and-state')


if __name__=='__main__':
    prepare()
