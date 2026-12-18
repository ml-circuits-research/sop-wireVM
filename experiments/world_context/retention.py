"""Restore the pre-existing supplemental sampling rates in the short common slots."""
from hashlib import sha256
from pathlib import Path
import numpy as np
from train import DEST
from experiment import (Bank, Pilot, Trial, HOME, ThreadPoolExecutor, load, References, require,
                        SMALL, sha, require_fit_checks, source, save, durable)


def restore_mix(module,dev,slots,n,modules):
    rng=np.random.default_rng(731)
    counts=[round(total*weight) for total,_,weight in modules.values()]
    quota=[round(n*count/sum(counts)) for count in counts[1:]]
    chosen=[]
    require((module[slots]==0).all() and not dev[slots].any(),'Unexpected replacement pool')
    for k,amount in enumerate(quota,1):
        available=np.flatnonzero((module==k)&~dev)
        require(len(available)==list(modules.values())[k][0] and amount<=len(available),'Invalid source')
        chosen.extend(rng.choice(available,amount,replace=False))
    mapping=np.arange(len(module))
    mapping[rng.choice(slots,len(chosen),replace=False)]=chosen
    require(not dev[chosen].any() and len(set(chosen))==len(chosen),'Invalid cohort')
    return mapping,dict(zip(list(modules)[1:],quota,strict=True))


class Retained(Pilot):
    def __init__(self,base,modules,history_dir=HOME):
        super().__init__(base,history_dir)
        addition=Bank(base,'compound')
        require(len(addition.lens)==len(self.extra.lens)==4990,'Changed slot count')
        self.extra=addition
        short=self.selection[self.alternative[self.selection]<0]
        with np.load(DEST/'typed/wire.npz',allow_pickle=False) as bank:
            require(np.array_equal(bank['dev'],base.dev),'Changed partition')
            self.remap,quota=restore_mix(bank['module'],base.dev,short,len(self.rows),modules)
        self.metadata.update(compound=addition.metadata,compound_unknown=addition.unknown,
                             schedule=sha(Path(__file__)),parents=sha(HOME/'runs/compound.json'),
                             quota=quota,mapping=sha256(self.remap.astype('<i4').tobytes()).hexdigest())
        print('wirevm restored',quota,flush=True)

    def pieces(self,base,batch,arm):
        require(arm=='retained','Unexpected treatment')
        for source,ids in super().pieces(base,batch,'compound'):
            yield source,self.remap[ids] if source is base else ids


def run():
    require_fit_checks()
    base=References('twice')
    info=source('typed')[0]
    require(info['arrays']['wire.npz']==load(HOME/'editor-context-v1/edition.json')['base'],'Different replay')
    pilot=Retained(base,info['modules'])
    trials=[Trial(base,pilot,m,'retained',HOME/'runs',info['modules']) for m in SMALL]
    with ThreadPoolExecutor(1) as pool:
        for f in trials:
            control=load(HOME/'runs'/f.mode/'compound/5/training.json')
            require(control['initial']==f.initial and control['initial_steps']==f.steps,'Different parent')
            f.advance(pool)
            require(f.steps==control['updates'] and f.record['order']==control['order'],'Different slot schedule')
        for f in trials:
            f.collect()
            print('evaluated',f.name,f.rows[-1]['score'],flush=True)
    durable(HOME/'runs/retained.json',lambda p:save(p,[f.summary for f in trials]))

if __name__=='__main__':run()
