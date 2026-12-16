"""Continue the exact optimizer on the original focused data, preserving earlier models."""
from argparse import Namespace
import json,sys
from train import run,root

if __name__=='__main__':
    name=sys.argv[1]
    args=Namespace(**json.loads((root/name/'train.json').read_text())['arguments'])
    assert name==args.name and args.loss in ('cosine','distance')
    run(args,focused_passes=int(sys.argv[2]))
