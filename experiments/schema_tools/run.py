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

def start(measure):
    global child
    child=subprocess.Popen(['node',str(HERE/'replay.mjs'),*([measure] if measure else [])],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                           text=True,env={**os.environ,'PYTHONPATH':str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH','')})

def work(batch):
    child.stdin.write(json.dumps(batch,ensure_ascii=False,separators=(',',':'))+'\n')
    child.stdin.flush()
    msg=child.stdout.readline()
    if not msg:raise RuntimeError('Replay worker terminated')
    report=json.loads(msg)
    if 'audit' in report:
        from gemma_data import worker_codec,LIMITS
        codec=worker_codec()
        audit=report['audit']
        for split,board,program in audit.pop('language'):
            prefix=len(codec.encode(board))+1
            encoded=codec.encode(program)
            if codec.decode(encoded)!=program:raise ValueError('Lossy target')
            for key,n in [('text_input',prefix),('text_target',len(encoded)+1)]:
                k=split+'|'+key
                audit['peaks'][k]=max(audit['peaks'].get(k,0),n)
            if prefix+LIMITS['programTokens']>LIMITS['languageTokens'] or len(encoded)+1>LIMITS['programTokens']:
                k=split+'|text_overflow'
                audit['counters'][k]=audit['counters'].get(k,0)+1
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=12)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--measure',action='store_true')
    parser.add_argument('--targets',action='store_true')
    parser.add_argument('--types',action='store_true')
    parser.add_argument('--expanded',action='store_true')
    args=parser.parse_args()
    args.measure='--expanded' if args.expanded else '--types' if args.types else '--targets' if args.targets else '--measure' if args.measure else None
    totals,peaks,samples=Counter(),Counter(),{}
    spec=metadata()
    counts=Counter()
    examples=[]
    digest=sha256()
    batches=batches_of_sessions(episodes(('train','dev','test')))
    with Pool(args.workers,initializer=start,initargs=(args.measure,)) as pool:
        for idx,report in enumerate(pool.imap(work,batches),1):
            counts.update(report['counts'])
            if args.measure:
                m=report['audit']
                totals.update(m['counters'])
                for key,n in m['peaks'].items():peaks[key]=max(peaks[key],n)
                for key,v in m['examples'].items():samples.setdefault(key,v)
            digest.update(bytes.fromhex(report['digest']))
            examples.extend(report['examples'][:max(0,20-len(examples))])
            if idx%250==0:print(idx,'batches',len(examples),'failure examples',flush=True)
    for part in spec['rows']:
        total=sum(n for k,n in counts.items() if k.startswith(part+'|supplied|'))
        if total!=spec['rows'][part]-{'train':0,'dev':140,'test':125}[part]:
            raise ValueError('Incomplete partition '+part)
    result=dict(source=spec,counts=counts,failures=examples,translation=digest.hexdigest())
    if args.measure:
        assert result==json.loads((HERE/'pairs.json').read_text()),'Translation stream changed'
        result=dict(translation=result['translation'],menu=m['sizes'],counters=totals,maxima=peaks,misses=samples)
    args.out.write_text(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
    print('translation',digest.hexdigest(),flush=True)
    if examples:raise SystemExit('Review untranslated sessions')
    if any(k.endswith('overflow') and v for k,v in totals.items()):
        raise SystemExit('Review input capacity before using this stream')
if __name__=='__main__':main()
