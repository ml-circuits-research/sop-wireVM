"""Evaluate a smoothed semantic feature using only user-side summaries, no answer index."""
import argparse
import csv
import json
import time
from collections import Counter
from pathlib import Path
from wirevm.anchors import build, adapt
from wirevm.converse import Chat,read_turns


def run(bot,suite):
    with suite.open() as src:
        tests = list(csv.DictReader(src))
    turns = read_turns([r['user'] for r in tests])
    results = []
    elapsed = time.monotonic()
    for case,turn in zip(tests,turns,strict=True):
        if case['turn']=='1':
            bot.reset()
        result=bot.respond(turn)
        results.append(dict(**case,reply=result['text'],status=result['status'],
                            input=turn['circuits'],output=result['circuits'],realized=result['sentences'],
                            wires=result['wires'],drift=result['drift']))
    return dict(epoch=bot.epoch,turns=len(results),statuses=Counter(r['status'] for r in results),
                seconds=round(time.monotonic()-elapsed,3),replies=results)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--data',required=True)
    ap.add_argument('--blend',type=float,default=.72)
    args=ap.parse_args()
    bot=Chat(args.models)
    bank=build(bot.codec,args.data)
    adapt(bot.codec,bank,args.blend)
    args.out.mkdir(exist_ok=True)
    for name in ('site','sessions','transfer'):
        result=run(bot,Path(__file__).with_name(name+'.csv'))
        result.update(rows=len(bank),blend=args.blend,data=args.data)
        out='dialogue' if name=='sessions' else name
        (args.out/(out+'.json')).write_text(json.dumps(result,indent=2)+'\n')
