"""Opt-in current-turn read-only toolVSS inspection with the first directional fit."""
import argparse
import json

from linked_live import ROOT, make, attach
from streams import sha

ARCHIVE = ROOT.parents[1]/'models/toolVSS/request-direction.npz'


def session(split):
    summary = json.loads((ROOT.parent/'request_effects/direction-manifests.json').read_bytes())
    if sha(ARCHIVE.read_bytes()) != summary['archive']['sha256']:
        raise ValueError('unexpected request projection')
    return make(split,quote=True,weights=ARCHIVE,isolate=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--split',choices=('dev','test'),default='dev')
    parser.add_argument('--index',type=int,default=0)
    parser.add_argument('--ask',help='replace the recorded question on the same disclosed facts')
    args = parser.parse_args()
    bot, maps, cases = session(args.split)
    item = cases[args.index]
    original = attach(bot,maps,item)
    prompt = original if args.ask is None else args.ask
    answer = bot.ask(prompt)
    print(json.dumps(dict(question=prompt,service=item['obs']['service'],facts=bot.facts,
                          requested=bot.proposed,answer=answer.get('text'),status=answer['status'],
                          reason=answer.get('reason'),trace=[w.type for w in bot.calls]),indent=2))
