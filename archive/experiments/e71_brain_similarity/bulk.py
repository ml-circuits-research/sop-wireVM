"""Resume partial reader caches after interruption. Balance small batches across CPU cores."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
import threading
from inputs import WORK, ROOT, sources, traps

lock = threading.Lock()


def worker(_):
    with subprocess.Popen(['node',ROOT/'read.mjs','stream'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as node:
        while True:
            with lock:
                job = next(queue,None)
            if not job:
                break
            name, texts = job
            node.stdin.write(json.dumps(texts).encode()+b'\n')
            node.stdin.flush()
            lines = [node.stdout.readline() for t in texts]
            assert all(lines) and [json.loads(s)['text'] for s in lines]==texts
            with lock:
                with paths[name].open('ab') as f:
                    f.writelines(lines)
                left[name] -= len(lines)
                if left[name]%5000 < len(lines):
                    print(name,left[name],'remaining',flush=True)
                if left[name]==0:
                    paths[name].replace(paths[name].with_suffix('.jsonl'))
        node.stdin.close()
        assert node.wait()==0


if __name__=='__main__':
    left, paths, jobs = {},{},[]
    for name in sys.argv[1:]:
        texts = sorted({s for _,_,p in traps() for k,s in p.items() if k!='short'}) if name=='trap' else sources(name)
        paths[name] = WORK/(name+'-bulk.tmp')
        existing = set()
        for part in sorted(WORK.glob(name+'*')):
            if part.suffix not in ('.tmp','.jsonl'):
                continue
            with part.open('rb') as src:
                for line in src:
                    if not line.endswith(b'\n'):
                        break
                    s = json.loads(line)['text']
                    assert s not in existing
                    existing.add(s)
                else:
                    line = b''
            if part.suffix=='.tmp':
                if line:
                    os.truncate(part,part.stat().st_size-len(line))
                if part!=paths[name]:
                    part.replace(part.with_suffix('.jsonl'))
        assert existing.issubset(texts)
        todo = [t for t in texts if t not in existing]
        left[name] = len(todo)
        print(name,len(existing),len(todo),flush=True)
        if not todo and paths[name].exists():
            paths[name].replace(paths[name].with_suffix('.jsonl'))
        jobs.extend((name,todo[i:i+32]) for i in range(0,len(todo),32))
    queue = iter(jobs)
    workers = int(os.environ.get('E71_JOBS','18'))
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(worker,range(workers)))
    assert not any(left.values())
