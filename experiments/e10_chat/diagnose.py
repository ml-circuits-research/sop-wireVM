"""Compare four observable stages with aligned reference replies and correct preceding turns."""
from collections import Counter
import argparse
import json
from pathlib import Path
import random

import torch

from wirevm import corpus
from wirevm.converse import Chat
from wirevm.decode_nl import align, features
from wirevm.decode_vsa import Prefix
from wirevm.sop import REF, parse


def selected(name, n):
    rng = random.Random(17)
    dialogues = [ts for _, split, ts in corpus.load(name)
                 if split=='test' and all(all(t['circuits']) for t in ts)]
    for ts in rng.sample(dialogues, min(n,len(dialogues))):
        i = rng.choice([j for j,t in enumerate(ts) if t['role']=='assistant'])
        yield ts[:i], ts[i]


def factor_error(expected, got):
    if type(expected) != type(got) or isinstance(expected, tuple) and len(expected)!=len(got):
        return 'stop'
    if expected[0] != got[0]:
        return 'type'
    for a,b in zip(expected[1],got[1]):
        if a[:2] != b[:2]:
            return 'key'
        if a[2]!=b[2]:
            return 'address' if a[1]==REF else 'value'
    return 'arity'


@torch.inference_mode()
def first_error(bot, prior, target):
    bot.reset()
    codec = bot.codec
    for point, sources, _ in codec.rows(prior):
        bot.append(point, sources)
    bot.append(codec.control('role:assistant'))
    bot.decoder.context(v for values in bot.sources for v in values)
    complete = False
    position = 0
    for circuit in target['circuits']+[None]:
        ws = parse(circuit) if circuit else []
        index = {w.id:i for i,w in enumerate(ws)}
        state = Prefix(codec.enc, bot.decoder.limit)
        for i in range(len(ws)+1):
            expected = ('sentence',) if circuit else ('turn',)
            if i<len(ws):
                w=ws[i]
                expected=(w.type,tuple((k,t,index[v]-i if t==REF else v) for k,t,v in w.slots))
            try:
                predicted = bot.predict(state, complete)
            except ValueError:
                return 'constraint', position
            factor = predicted if len(predicted)==1 else predicted[1]
            if factor!=expected:
                return factor_error(expected,factor), position
            if len(expected)==1:
                break
            rec = bot.decoder.wire(predicted[0],state)
            if not rec or rec[0]!=factor:
                return 'unbind', position
            state.append(*factor,rec[1])
            bot.append(codec.point(rec[1][0],[v for _,v in w.strings()]))
            position+=1
        complete=True
        bot.append(codec.control('end:sentence'))
    return 'exact', position


def evaluate(bot, name, n):
    summary, errors, examples = Counter(), Counter(), []
    for past, target in selected(name,n):
        summary['turns']+=1
        rendered = []
        for sop, reference in zip(target['circuits'], target['texts'],strict=True):
            actual,tokens=bot.realize.decode(sop)
            rendered.append(actual)
            words=[w for w,_ in features(sop)]
            summary['sentences']+=1
            summary['preserved']+=Counter(tokens)==Counter(words)
            if actual==reference:
                summary['exact']+=1
            else:
                aligned=align(words,reference)
                if not aligned:
                    summary['unalignable']+=1
                elif [words[i] for i in aligned[0]] != tokens:
                    summary['order']+=1
                else:
                    summary['spacing_or_punctuation']+=1
        error,pos=first_error(bot,past,target)
        errors[error]+=1
        summary['full_turn_realized']+=rendered==target['texts']
        summary['first_wire_mismatch']+=error!='exact' and pos==0
        if len(examples)<4 or error=='exact' and rendered!=target['texts'] and len(examples)<7:
            examples.append(dict(user=past[-1]['text'], target=target['text'], from_gold=' '.join(rendered),
                                 first_difference=error, matching_wires=pos))
    return dict(on_reference_circuits=summary, first_difference=errors, examples=examples)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',required=True,type=Path)
    ap.add_argument('--data',required=True)
    ap.add_argument('--sample',type=int,default=60)
    args=ap.parse_args()
    bot=Chat(args.models)
    print(json.dumps(dict(epoch=bot.epoch, seed=17, results={n:evaluate(bot,n,args.sample)
                     for n in args.data.split(',')}),indent=2))
