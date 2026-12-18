"""Fit a fresh checkpoint; never overwrite an accepted distribution."""
import argparse
import csv
import json
from pathlib import Path
import sys
from wirevm import corpus
from wirevm.tools.labyrinth.state import dialogs
from wirevm.tools.labyrinth.mining import TransitionMiner
from wirevm.tools.labyrinth.bundle import save


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modules', nargs='+', type=int, required=True)
    ap.add_argument('--max-dialogs',type=int)
    ap.add_argument('--split',choices=['train','all'],default='train')
    ap.add_argument('--min-support',type=int,default=3)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    if args.out.exists():
        ap.error('choose a fresh --out file')
    if len(set(args.modules)) != len(args.modules) or min(args.modules)<0:
        ap.error('use distinct nonnegative modules')
    if args.max_dialogs is not None and args.max_dialogs < 1:
        ap.error('invalid --max-dialogs')
    sources = {}
    for n in args.modules:
        with (corpus.folder(f'scale-soda-{n:04d}')/'manifest.csv').open() as stream:
            sources[n] = next(csv.DictReader(stream))
    miner = TransitionMiner()
    for i,(uid,turns) in enumerate(dialogs(args.modules,args.max_dialogs,split=args.split),1):
        miner.add(uid,turns)
        if i%2000==0:
            print('training dialogues',i,file=sys.stderr,flush=True)
    obj = miner.finish(args.min_support)
    obj['training'] = dict(modules=args.modules,split=args.split,max_dialogs=args.max_dialogs,
                           min_support=args.min_support,manifests=sources)
    print(json.dumps(save(obj,args.out),indent=2))


if __name__=='__main__':
    main()
