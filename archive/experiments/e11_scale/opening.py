"""Free continuation on held-out first substantive requests, with no access to the next speaker's text or wires."""
import argparse
import json
from pathlib import Path
import random
import time
from wirevm import corpus
from wirevm.converse import Chat
from wirevm.stream import convert

root = Path(__file__).parent


def prompts():
    for name in ('everyday-spacy-v1', 'soda-spacy-v1'):
        pool = []
        for uid, split, turns in corpus.load(name):
            if split != 'test':
                continue
            first = next((t for t in convert(turns) if t['role']=='user' and len(t['text'].split()) >= 4), None)
            if first and all(first['circuits']):
                pool.append((name, uid, first))
        yield from random.Random(37).sample(pool, 8)


def evaluate(path, items):
    bot = Chat(path)
    replies = []
    for name, uid, first in items:
        bot.reset()
        out = bot.respond(dict(role='user', circuits=first['circuits']))
        replies.append(dict(suite=name,session=str(uid),turn='1',user=first['text'],
                            criterion='A plausible, relevant and coherent next turn.',
                            reply=out['text'],input=first['circuits'],output=out['circuits'],
                            realized=out['sentences'],status=out['status'],wires=out['wires'],drift=out['drift']))
    return dict(wave=bot.epoch,replies=replies)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--waves',type=int,default=12)
    args=ap.parse_args()
    items=list(prompts())
    for i in range(1,args.waves+1):
        path=args.models/f'chat-vsa-{i}.zip'
        report=root/f'wave-{i}'/'opening.json'
        if report.exists(): continue
        deadline=time.monotonic()+1800
        while not (report.parent/'package.json').exists() or not (report.parent/'package.json').stat().st_size:
            if time.monotonic()>deadline: raise RuntimeError('missing distribution '+str(i))
            time.sleep(5)
        start=time.monotonic()
        summary=evaluate(path,items)
        assert summary['wave']==i
        report.write_text(json.dumps(summary,indent=2)+'\n')
        print(i,round(time.monotonic()-start,2),flush=True)
