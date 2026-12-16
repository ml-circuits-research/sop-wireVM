"""Smooth the final user point against input-only training features."""
import argparse
from pathlib import Path
import shutil

import numpy as np

from . import assistant, corpus
from .assistant import DIM
from .sop import parse


def build(codec, data):
    questions = sorted({tuple(v for s in t['circuits'] for w in parse(s) for _,v in w.strings())
                        for name in data.split(',') for _,split,ts in corpus.load(name)
                        if split=='train' and all(all(t['circuits']) for t in ts)
                        for t in ts if t['role']=='user'})
    codec.meaning.prepare(' '.join(q) for q in questions)
    return np.stack([codec.end_user(q)[DIM:] for q in questions])


def adapt(codec, bank, blend):
    codec.blend = blend
    end_user = codec.end_user
    normalized = bank[:,300:] / np.linalg.norm(bank[:,300:],axis=1,keepdims=True)
    def summary(texts):
        v = end_user(texts)
        q = v[DIM+300:]
        weights = normalized @ (q / np.linalg.norm(q))
        top = min(4, len(weights))
        idx = np.argpartition(weights, -top)[-top:]
        p = np.exp(40*(weights[idx]-weights[idx].max()))
        center = (p/p.sum()) @ bank[idx]
        for lo,hi in [(0,300),(300,len(center))]:
            view = v[DIM+lo:DIM+hi]
            norm = np.linalg.norm(view)
            view[:] = (1-codec.blend)*view + codec.blend*center[lo:hi]
            view *= norm / max(1.e-6,np.linalg.norm(view))
        return v
    codec.end_user = summary


def save(path, bank, blend):
    if not 0 <= blend <= 1:
        raise ValueError('invalid blend')
    scales = np.maximum(np.max(abs(bank),axis=1,keepdims=True),1.e-8)/127
    values = np.rint(bank/scales).clip(-127,127).astype(np.int8)
    np.savez_compressed(path,values=values,scales=scales,blend=blend)


def load(codec, path):
    with np.load(path,allow_pickle=False) as src:
        adapt(codec,src['values'].astype('f')*src['scales'],float(src['blend']))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--models',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--data',required=True)
    parser.add_argument('--blend',type=float,default=.72)
    args=parser.parse_args()
    codec, _, _ = assistant.load(args.models)
    if not codec.meaning:
        parser.error('a semantic encoder is required')
    bank=build(codec,args.data)
    args.out.mkdir(parents=True,exist_ok=True)
    for name in ('assistant.zip','decodeNL.zip','semantics.npz','utterance.zip'):
        shutil.copyfile(args.models/name,args.out/name)
    save(args.out/'anchors.npz',bank,args.blend)
    print(len(bank),'input summaries')
