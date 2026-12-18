"""Validate the existing current-literal contract on the complete signed 66-tool population."""
import json,subprocess
from pathlib import Path
import numpy as np
from train import arrays,sha,DEST
from report import OUT,save

def run():
    cfg,d=arrays('typed','wire')
    g=d['gold']
    proof=Path('worlds/frames/arguments.json')
    declared=json.loads(proof.read_text())['currentLiteral']
    # Read the actual JS hash triple, including its binding. The prepared stream
    # stores source as the second triple of every non-marker wire.
    script="""import {hasher} from './browser/editor-encoder.mjs'
    console.log(JSON.stringify(hasher(Number(process.argv[1]))('source','input')))"""
    from wirevm.tools.editor_policy import BINS
    code=json.loads(subprocess.check_output(['node','--input-type=module','-e',script,str(BINS)]))
    starts=d['lens'].cumsum()-d['lens']
    offsets=d['sizes'].cumsum()-d['sizes']
    literal=cfg['classes'].index('vm.value')
    atoms=np.flatnonzero(d['types']==literal)
    assert (d['sizes'][atoms]>=3).all()
    current=np.zeros(len(d['types']),bool)
    current[atoms]=(d['features'][offsets[atoms]+1]==code).all(1)
    public=len(cfg['public'])
    assert not current[:public+1].any()
    total_public=sum(d['types'][1:public+1]==literal)
    symbols=d['wire']
    def counts(flags):
        prefix=np.r_[0,np.cumsum(flags[symbols])]
        return prefix[starts[g[:,0]]+g[:,1]]-prefix[starts[g[:,0]]]
    typed=counts(d['types']==literal)+total_public
    eligible=counts(current)
    parts={}
    for op,slot in declared.items():
        if op not in cfg['ops']:continue
        oid=cfg['ops'].index(op)
        arg=cfg['slots'][oid].index(slot)
        assert np.flatnonzero(cfg['domain'][oid][arg]).tolist()==[literal]
        for split,use in [('dev',d['dev']),('train',~d['dev'])]:
            rows=np.flatnonzero((g[:,2]==oid)&use[g[:,0]])
            target=g[rows,3+arg]-public
            assert (target>=0).all() and (target<g[rows,1]).all()
            assert current[symbols[starts[g[rows,0]]+target]].all()
            assert (eligible[rows]>0).all() and (typed[rows]>=eligible[rows]).all()
            parts.setdefault(split,{})[op+'.'+slot]=dict(choices=len(rows),
                typed=int(typed[rows].sum()),eligible=int(eligible[rows].sum()))
    totals={part:{k:sum(v[k] for v in rows.values()) for k in ('choices','typed','eligible')}
            for part,rows in parts.items()}
    print(totals)
    save(OUT/'current-literal.json',dict(inputs=sha(DEST/'typed/wire.npz'),proof=sha(proof),totals=totals,by_role=parts))

if __name__=='__main__':run()
