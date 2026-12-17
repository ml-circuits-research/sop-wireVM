"""Two different address offsets on the same eligible menu. Development only."""
import json,sys,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from threading import local
from evaluate import tests,DEST,HERE
from extend import save

folder=DEST/'symbols'
mode=sys.argv[1]
trial=json.loads((folder/(mode+'-choice.json')).read_text())
epoch=trial['epoch']
binary=folder/f'{mode}-pass{epoch}.zip'
trial.update(path=str(binary),arm='typed',dataset=json.loads((folder/'prepared.json').read_text())['menu'])
context=local()
nodes=[]
def connect():
    context.p=subprocess.Popen(['node',str(HERE/'positions.mjs'),str(DEST),mode,json.dumps(trial)],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    nodes.append(context.p)
def work(groups):
    p=context.p
    p.stdin.write(json.dumps(groups,ensure_ascii=False).encode()+b'\n')
    p.stdin.flush()
    return json.loads(p.stdout.readline())
n=before=after=fixed=lost=0
try:
    with ThreadPoolExecutor(int(os.environ.get('WORKERS','6')),initializer=connect) as pool:
        for i,rows in enumerate(pool.map(work,(g for panel,g in tests('typed','dev')))):
            for a,b in rows:
                for x,y in zip(a,b,strict=True):
                    n+=1
                    before+=x
                    after+=y
                    fixed+=x and not y
                    lost+=y and not x
            if not i%200:print(n,before,after,flush=True)
finally:
    for p in nodes:p.stdin.close()
    for p in nodes:p.wait()
assert n==20604 and all(p.returncode==0 for p in nodes)
report=dict(model=mode,epoch=epoch,sha256=trial['sha256'],total=n,compact=before,shifted=after,
            only_compact=fixed,only_shifted=lost)
save(folder/(mode+'-positions.json'),report)
print(report)
