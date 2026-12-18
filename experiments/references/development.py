"""Published models only. Count exact raw text matches, with multiplicity in dev."""
from concurrent.futures import ThreadPoolExecutor
from threading import local
from collections import Counter
import json,os,subprocess
from pathlib import Path
from evaluate import DEST,HERE,tests
from recipes import batches
from extend import save

OUT=Path(__file__).parent/'results'
base=DEST/'continued/verification/compare'
manifest=json.loads((base/'preview/manifest.json').read_text())

def run(arm,names):
    stamps=json.loads((DEST/arm/'menu.json').read_text())['stamps']
    seen=set()
    for batch in batches(arm,stamps,Counter()):
        for g in batch:
            for r in g:
                if r['split']=='train' and r.get('example')!='context':seen.add(r['text'])
    groups=list(tests('typed','dev'))
    print(arm,len(seen),flush=True)
    results={}
    for name in names:
        entry=next(m for m in manifest['items'] if m['name']==name)
        ref=json.loads((HERE/'results/continued'/name/'selection.json').read_text())
        assert ref['epoch']==entry['epoch'] and ref['archive']==manifest['files'][name+'.zip']
        workers=[]
        channel=local()
        def init():
            channel.p=subprocess.Popen(['node',str(HERE/'test-runner.mjs'),str(base),name,'null'],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            workers.append(channel.p)
        def process(item):
            panel,gs=item
            assert not panel
            if arm=='baseline' and gs[0][0].get('module'):
                return gs,[[[False] for r in g] for g in gs]
            node=channel.p
            node.stdin.write(json.dumps(dict(panel=panel,groups=gs),ensure_ascii=False).encode()+b'\n')
            node.stdin.flush()
            return gs,json.loads(node.stdout.readline())
        n=Counter()
        hits=Counter()
        try:
            with ThreadPoolExecutor(int(os.environ.get('WORKERS','8')),initializer=init) as pool:
                for gs,pred in pool.map(process,groups):
                    for g,outcomes in zip(gs,pred,strict=True):
                        for r,(ok,*_) in zip(g,outcomes,strict=True):
                            if r.get('example')=='context':continue
                            part='supplement' if 'module' in r else 'common'
                            match='seen' if r['text'] in seen else 'unseen'
                            for key in ('all',part,match,part+'_'+match):
                                n[key]+=1
                                hits[key]+=int(ok)
        finally:
            for p in workers:p.stdin.close()
            for p in workers:assert p.wait()==0
        assert n['all']==20604 and n['common']==19703 and hits['common']==ref['common']['success']
        assert hits['all']==max(ref['counts'])
        results[name]=dict(weights=ref['archive'],unique_train=len(seen),scores={
            k:dict(total=n[k],success=hits[k]) for k in n})
        save(OUT/(name+'-development.json'),results[name])
        print(name,dict(n),dict(hits),flush=True)
    return results

if __name__=='__main__':
    for arm in ('typed','baseline','plain'):
        run(arm,[arm+'-'+mode for mode in ('toolVSS','wireVSS')])
