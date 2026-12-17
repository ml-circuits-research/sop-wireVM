"""Split a published autonomous effect score by reference task without re-labelling it."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json, os, re, subprocess, sys
from threading import local
from evaluate import tests, HERE, DEST

def category(r):
    ops=re.findall(r'^@\S+ tool\.([^\s]+)',r['calls'],re.M)
    families={op.split('-')[0] for op in ops}
    assert len(families)==1 and families<={'draw','dialog'},ops
    return next(iter(families)),ops[0]

def run(name):
    source=HERE/'results/continued'/(name+'-test.json')
    ref=json.loads(source.read_text())
    current=json.loads((DEST/'preview/manifest.json').read_text())
    assert ref['sha256']==current['files'][name+'.zip']
    children=[]
    context=local()
    def init():
        context.node=subprocess.Popen(['node',str(HERE/'test-runner.mjs'),str(DEST),name,'null'],
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        children.append(context.node)
    def batch(groups):
        p=context.node
        p.stdin.write(json.dumps(dict(panel=False,groups=groups),ensure_ascii=False).encode()+b'\n')
        p.stdin.flush()
        line=p.stdout.readline()
        if not line:raise RuntimeError('Worker exited')
        return groups,json.loads(line)
    total=Counter()
    success=Counter()
    content=Counter()
    try:
        with ThreadPoolExecutor(int(os.getenv('WORKERS','6')),initializer=init) as pool:
            source=(gs for panel,gs in tests('baseline') if not panel)
            for groups,hits in pool.map(batch,source):
                for g,h in zip(groups,hits,strict=True):
                    target=[r for r in g if r.get('example')!='context']
                    for row,(ok,social,equivalent) in zip(target,h,strict=True):
                        family,first=category(row)
                        keys=[family,first]
                        if family=='dialog':
                            keys.append('social' if social else 'outside_catalog')
                        for k in keys:
                            total[k]+=1
                            success[k]+=int(ok)
                            content[k]+=int(equivalent)
    finally:
        for p in children:p.stdin.close()
        for p in children:p.wait()
    assert all(p.returncode==0 for p in children)
    assert total['draw']==14959 and total['dialog']==14013 and total['social']==2030
    for counts,key in [(success,'scores'),(content,'content')]:
        assert counts['draw']+counts['dialog']==ref[key]['ordinary']['success']
        assert counts['social']==ref[key]['catalog']['success']
    scores={k:dict(total=total[k],success=success[k],content=content[k]) for k in sorted(total)}
    report=dict(model=name,sha256=ref['sha256'],by_reference=scores)
    print(name,{k:scores[k] for k in ('draw','dialog','outside_catalog')},flush=True)
    (DEST/(name+'-domains.json')).write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
