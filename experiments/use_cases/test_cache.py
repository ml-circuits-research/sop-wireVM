"""The separate fixed test split uses its own JS replay, with no model predictions."""
import json, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import local
from itertools import chain
from recipes import episodes, supplements, batches_of_sessions, DEST
from train import source

BASE=Path(__file__).parent
def groups(menu):
    yield from batches_of_sessions(episodes(("test",)),128)
    for group in supplements(menu["stamps"],("test",)):
        yield [group]

def main(target):
    manifest,_=source('typed')
    menu=json.loads((DEST/'typed/menu.json').read_bytes())
    pool=[]
    local_state=local()
    def attach():
        p=subprocess.Popen(['node',str(BASE/'replay.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        pool.append(p)
        local_state.p=p
    def work(batch):
        p=local_state.p
        p.stdin.write(json.dumps(batch).encode()+b'\n')
        p.stdin.flush()
        raw=p.stdout.readline()
        if not raw:raise RuntimeError('Incomplete test replay')
        return raw
    n=0
    tmp=target.with_suffix('.partial')
    try:
        with ThreadPoolExecutor(int(os.getenv('PROCS','6')),initializer=attach) as ex,tmp.open('wb') as f:
            f.write(json.dumps([manifest['menu'],manifest['dataset']]).encode()+b'\n')
            for i,data in enumerate(ex.map(work,groups(menu))):
                n+=len(json.loads(data))
                f.write(data)
                if i%25==0:print(n,flush=True)
    finally:
        for p in pool:p.stdin.close()
        for p in pool:p.wait()
    if any(p.returncode for p in pool):raise RuntimeError('Replay failed')
    print(n,'verified requests')
    tmp.replace(target)
if __name__=='__main__':main(Path(sys.argv[1]))
