"""Post-score diagnostics. Keep a separate cohort for deciding future changes."""
from collections import Counter
from itertools import zip_longest
from pathlib import Path
import argparse
import json
from .evaluate import paired, norm
from wirevm.tools.labyrinth import dialogs
from wirevm.tools.labyrinth.state import NUM,WORD
from wirevm.tools.labyrinth.mining import prefixes


def load(path):
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def number(s):
    return any(w in NUM or any(c.isdigit() for c in w) for w in WORD.findall(norm(s)))


def compare(path,other):
    groups = {}
    records = Counter()
    for full, ablated in zip_longest(load(path), load(other)):
        if not full or not ablated or any(full[k]!=ablated[k] for k in ('uid','turn','observed','outcome','reference_group')):
            raise ValueError('arms differ in data or order')
        win = int(full['exact'])-int(ablated['exact'])
        records.update(changed=int(full['text']!=ablated['text']),full_wins=int(win==1),
                       full_losses=int(win==-1),episodes=1)
        row=groups.setdefault(full['uid'],[0,0])
        row[0]+=win
        row[1]+=1
    return dict(counts=dict(records),exact_delta=paired(list(groups.values())))


def inspect(path,modules):
    stream=load(path)
    tops=Counter()
    panels={k:Counter() for k in ('how long','how much')}
    examples=[]
    for uid,turns in dialogs(modules):
        for i in range(1,len(turns)):
            a,b=turns[i-1:i+1]
            if a.role==b.role or not a.readable or not b.readable:
                continue
            row=next(stream)
            if uid!=row['uid'] or i!=row['turn']:
                raise ValueError('events must be full, ordered and match --modules')
            out=row['text']
            tops[out]+=1
            if row['reference_group']=='unseen' and row['exact_reachable'] and len(examples)<100:
                examples.append(dict(uid=uid,turn=i,prompt=a.text,recorded=b.text,proposed=out,
                                     exact=row['exact'],evidence=row['evidence']))
            for family in set(prefixes(a.sentences[-1])) & panels.keys():
                panels[family].update(total=1,reference_number=int(number(b.text)),
                                      proposed_number=int(number(out)),
                                      repeated_question_mark=int('?' in out))
    if next(stream,None) is not None:
        raise ValueError('trailing events')
    return dict(most_frequent=tops.most_common(10),prefix_checks=panels,unseen_reachable=examples)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--modules',type=int,nargs='+',required=True)
    for name in ('full','no-effects','no-vsa','out'):
        ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args()
    result=inspect(args.full,args.modules)
    result.update(no_effects=compare(args.full,args.no_effects),no_vsa=compare(args.full,args.no_vsa))
    with args.out.open('x') as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
        f.write('\n')


if __name__=='__main__':
    main()
