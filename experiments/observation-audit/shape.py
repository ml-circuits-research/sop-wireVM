"""Use each packed sequence only up to its first choose for shape overlap."""
from audit import load,classify,save,ROOT,OUT,digest,prefixes,check_prefix_history,conflicts
import numpy as np
import subprocess,json
from pathlib import Path

def main():
    _,cfg,d=load()
    starts,first,_,groups=classify(cfg,d)
    bank=ROOT/'bank'
    meta=json.loads((bank/'verified.json').read_text())
    assert digest(ROOT.parent/'compare/typed/wire.npz')==meta['input']
    for name,h in meta['arrays'].items():assert digest(bank/name)==h
    assert np.array_equal(np.fromfile(bank/'sizes','<u4'),d['sizes'])
    assert np.array_equal(np.fromfile(bank/'triples','<u4').reshape(-1,3),d['features'])
    # Check that adding the incoming position to a dictionary symbol in
    # linked mode never separates two prefixes at the same physical position.
    p=np.fromfile(bank/'positions','<i4')
    for i in range(0,len(starts),32768):
        lengths=d['lens'][i:i+32768]
        at=starts[i]
        ids=d['wire'][at:at+lengths.sum()]
        expected=np.arange(len(ids))+len(cfg['catalog']['public'])-np.repeat(lengths.cumsum()-lengths,lengths)
        assert ((p[ids]==expected)|(p[ids]==-1)).all()
    # Two classes with the same masks count as one in the projection checks.
    masks=np.asarray(cfg['catalog']['domain'],bool).reshape(-1,len(cfg['catalog']['classes'])).T
    _,classes=np.unique(masks,axis=0,return_inverse=True)
    for name,values in [('wire',d['wire']),('class',classes[d['types']]),('begin',starts),('length',d['gold'][first,1]+1),('dev',d['dev'])]:
        values.astype('<u4').tofile(OUT/(name+'.u32'))
    report=json.loads(subprocess.check_output(['node',str(Path(__file__).with_suffix('.mjs')),str(OUT)]))
    seen=np.fromfile(OUT/'overlap.u32','<u4')
    assert len(seen)==len(starts)
    report['development']={}
    for key,m in groups.items():
        flags=seen[m&d['dev']]
        report['development'][key]={'rows':len(flags),'topology':int((flags>0).sum()),'same_literal_pattern':int((flags==2).sum())}
    # Check equivalence of the three recodings rather than presuming it.
    mapping=np.fromfile(OUT/'control.u32','<u4')
    assert len(mapping)==len(d['sizes'])
    for variant in ['separate','linked']:
        assert np.array_equal(mapping,np.fromfile(OUT/(variant+'.u32'),'<u4'))
    d['wire']=mapping[d['wire']]
    obs,n=prefixes(d,starts)
    depth,rep=check_prefix_history(d['gold'],obs,first)
    dev=d['dev'][d['gold'][:,0]]
    samples,report['effective_conflicts']=conflicts(d['gold'],obs,dev,rep,depth)
    seen=np.bincount(obs[~dev],minlength=n)[obs]>0
    report['development_decisions_seen']=int((dev&seen).sum())
    report['development_initial_seen']=int((d['dev']&seen[first]).sum())
    original=json.loads((OUT/'clashes.json').read_text())
    assert [r['indices'] for r in original]==[r['indices'] for r in samples]
    report['same_conflicting_rows_as_wire_ids']=True
    save(OUT/'shape.json',report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
