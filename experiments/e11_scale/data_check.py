"""Check each completed shard with the native validator and both independent round trips."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import time
from wirevm import corpus

root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e9_text'))
from audit import check


def verify(name):
    path=corpus.folder(name)
    until=time.monotonic()+1800
    while not (path/'manifest.csv').exists():
        if time.monotonic()>until:raise RuntimeError('missing '+name)
        time.sleep(10)
    counts=check(path)
    with subprocess.Popen(['node',root.parent/'e9_text'/'validate.mjs'],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,text=True) as proc:
        for _,_,ts in corpus.load(name):
            for t in ts:
                for text,sop in zip(t['texts'],t['circuits'],strict=True):
                    if sop:print(json.dumps([name,text,sop]),file=proc.stdin)
        proc.stdin.close()
        validated=json.load(proc.stdout)[name]
        if proc.wait() or validated['valid']!=counts['valid']:
            raise ValueError((name,validated,counts))
    with (path/'manifest.csv').open() as f:
        digest=next(csv.DictReader(f))['sha256']
    return dict(counts,sha256=digest,native=validated)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--count',type=int,default=30)
    args=ap.parse_args()
    report=root/'audit.json'
    data=json.loads(report.read_text()) if report.exists() else {}
    for i in range(args.count):
        name=f'scale-soda-{i:04d}'
        if name in data:
            with (corpus.folder(name)/'manifest.csv').open() as f:
                if data[name]['sha256']==next(csv.DictReader(f))['sha256']:
                    for _ in corpus.load(name):pass
                    continue
        data[name]=verify(name)
        tmp=report.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,indent=2)+'\n')
        tmp.replace(report)
        print(name,data[name]['valid'],flush=True)
