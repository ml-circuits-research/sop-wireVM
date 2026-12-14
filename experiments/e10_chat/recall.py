"""Compare free generation on seen and held-out assistant turns. Reference wording is a diagnostic."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
from wirevm import corpus
from wirevm.converse import Chat


def normalize(text):
    return re.findall(r"[^\W_]+",text.casefold())


def panel(name,n,full=False):
    pool = {'train':[], 'test':[]}
    seen = set()
    train_prompts = set()
    train_answers = set()
    for _,s,ts in corpus.load(name):
        if any(not all(t['circuits']) for t in ts):
            continue
        for i,t in enumerate(ts):
            if t['role']!='assistant' or len(normalize(ts[i-1]['text']))<4:
                continue
            context=tuple(u['text'] for u in ts[:i])
            if (s,context) in seen:
                continue
            seen.add((s,context))
            pool[s].append((ts[:i],t if full else t["text"]))
            if s=='train':
                train_prompts.add(context)
                train_answers.add(t['text'])
    rng=random.Random(731)
    for split,items in pool.items():
        if split=='test':
            items = [item for item in items if tuple(u['text'] for u in item[0]) not in train_prompts]
        yield split, train_answers, rng.sample(items,min(len(items),n))


def evaluate(bot,name,n):
    result={}
    for split,answers,items in panel(name,n):
        counts=Counter()
        examples=[]
        for past,answer in items:
            bot.reset()
            for point,source,_ in bot.codec.rows(past[:-1]):
                bot.append(point,source)
            out=bot.respond(past[-1])
            a,b=normalize(answer),normalize(out['text'])
            counts['turns']+=1
            counts['unseen_reference']+=answer not in answers
            counts['same_words']+=a==b
            counts['same_multiset']+=Counter(a)==Counter(b)
            counts['finished']+=out['status']=='complete'
            counts['drift']+=out['drift']
            if len(examples)<6 or len(examples)<10 and a!=b:
                examples.append(dict(user=past[-1]['text'],expected=answer,reply=out['text']))
        result[split]=dict(counts=counts,examples=examples)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--data',required=True)
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--n',type=int,default=64)
    args=ap.parse_args()
    bot=Chat(args.models)
    report={}
    for name in args.data.split(','):
        report[name]=evaluate(bot,name,args.n)
        print(name,[r['counts'] for r in report[name].values()],file=__import__('sys').stderr,flush=True)
    print(json.dumps(dict(seed=731,epoch=bot.epoch,domains=report),indent=2))
