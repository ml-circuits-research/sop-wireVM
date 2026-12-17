"""Stream public recipes. No mutable session crosses a worker boundary."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/editor'))
sys.path.insert(0,str(ROOT))
from shared import episodes,batches_of_sessions
from circuits.edition import metadata

def start():
    global child
    child=subprocess.Popen(['node',str(HERE/'replay.mjs')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                           text=True,env={**os.environ,'PYTHONPATH':str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH','')})

def work(batch):
    child.stdin.write(json.dumps(batch,ensure_ascii=False,separators=(',',':'))+'\n')
    child.stdin.flush()
    return json.loads(child.stdout.readline())

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=12)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    spec=metadata()
    counts=Counter()
    examples=[]
    digest=sha256()
    batches=batches_of_sessions(episodes(('train','dev','test')))
    with Pool(args.workers,initializer=start) as pool:
        for idx,report in enumerate(pool.imap(work,batches),1):
            counts.update(report['counts'])
            digest.update(bytes.fromhex(report['digest']))
            examples.extend(report['examples'][:max(0,20-len(examples))])
            if idx%250==0:print(idx,'batches',len(examples),'failure examples',flush=True)
    for part in spec['rows']:
        total=sum(n for k,n in counts.items() if k.startswith(part+'|supplied|'))
        if total!=spec['rows'][part]-{'train':0,'dev':140,'test':125}[part]:
            raise ValueError('Incomplete partition '+part)
    result=dict(source=spec,counts=counts,failures=examples,translation=digest.hexdigest())
    args.out.write_text(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
    print('translation',digest.hexdigest(),flush=True)
    if examples:raise SystemExit('Review untranslated sessions')
if __name__=='__main__':main()
