"""Measure exact extra positions for the original signed training and dev programs."""
from collections import Counter
import hashlib,json,os,subprocess,sys
from pathlib import Path
import numpy as np
from recipes import DEST,MODULES,batches

HERE=Path(__file__).resolve().parent
BUILD=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ['R'])/'role-observations'
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def measure():
    arm=DEST/'typed'
    prepared=json.loads((arm/'prepared.json').read_text())
    assert digest(arm/'wire.npz')==prepared['arrays']['wire.npz']
    assert digest(arm/'menu.json')==prepared['menu']
    cfg=json.loads((arm/'menu.json').read_text())
    menu=cfg['catalog']
    with np.load(arm/'wire.npz',allow_pickle=False) as f:
        lens=f['lens'];dev=f['dev'];module=f['module']
        widths=f['sizes'];features=f['features'];wire=f['wire']
        g=f['gold']
    first=g[np.r_[True,g[:-1,0]!=g[1:,0]]]
    assert np.array_equal(first[:,0],np.arange(len(lens)))
    del g
    starts=np.cumsum(widths)-widths
    child=subprocess.Popen(['node','--v8-pool-size=1',str(HERE/'observe.mjs'),str(BUILD)],
        text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    meta=json.loads(child.stdout.readline())
    literal=features[starts,1]==meta['type']
    occurrence=np.flatnonzero(literal[wire])
    positions=np.cumsum(lens)-lens
    left=np.searchsorted(occurrence,positions)
    right=np.searchsorted(occurrence,positions+first[:,1])
    ids=wire[occurrence]
    pairs=features[starts[ids]+3,1:3].reshape(-1)
    del features,wire
    counts=np.empty(len(lens),dtype=np.int32)
    cache={}
    offset=0
    for batch in batches('typed',cfg['stamps'],Counter()):
        rows=[r for group in batch for r in group if r.get('example')!='context']
        group=list(dict.fromkeys(r['syntax'] for r in rows if r['syntax'] not in cache))
        if group:
            child.stdin.write(json.dumps(group)+'\n')
            child.stdin.flush()
            measured=json.loads(child.stdout.readline())
            for source,(n,*seq) in zip(group,measured,strict=True):
                cache[source]=(n,np.array(seq,dtype=np.uint32).tobytes())
        for row in rows:
            assert dev[offset]==(row['split']=='dev')
            assert module[offset]==MODULES.index(row.get('module','common'))
            n,key=cache[row['syntax']]
            # All current vm.value literals must agree with the packed release,
            # seed, learned-table bucket and order. No state or target is used
            # to choose, generate, or skip any of the additional observations.
            assert pairs[2*left[offset]:2*right[offset]].tobytes()==key,offset
            counts[offset]=n
            offset+=1
        if offset//100000!=(offset-len(rows))//100000:print('rows',offset,flush=True)
    child.stdin.close()
    assert child.wait()==0 and offset==len(lens)
    def summary(mask):
        old=lens[mask];hits=counts[mask];new=old+2*hits
        return dict(requests=len(old),marked=int((hits>0).sum()),pairs=int(hits.sum()),
                    old_max=int(old.max()),max=int(new.max()),p95=int(np.quantile(new,.95,method='higher')),
                    overflow=int((new>menu['positions']).sum()),max_added=int(2*hits.max()))
    op=lambda name:menu['ops'].index('tool.'+name)
    draw=np.isin(first[:,2],[i for i,t in enumerate(menu['ops']) if t and t.startswith('tool.draw-')])
    role=first[:,2]==op('frame-link')
    report=dict(wire=prepared['arrays']['wire.npz'],digest=meta['digest'],positions=menu['positions'],
                unique=len(cache),mode='two_public_wires_per_candidate')
    reference=json.loads((HERE/'results.json').read_text())
    for side,mask in [('training',~dev),('development',dev)]:
        report[side]=dict(all=summary(mask),drawing=summary(mask&draw),other=summary(mask&~draw),
                          frame_link=summary(mask&role))
        assert report[side]['frame_link']['pairs']==reference['groups'][side]['shippedExact']['all_pairs']
    print('attach ms',meta['loadMs'])
    print(json.dumps(report,indent=2))
    (BUILD/'positions.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':measure()
