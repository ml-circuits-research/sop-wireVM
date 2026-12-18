"""Learn every precondition in the multipart training split exactly once."""
from hashlib import sha256
from pathlib import Path
import numpy as np
from experiment import (Bank, Trial, HOME, ThreadPoolExecutor, load, References, require,
                        SMALL, sha, require_fit_checks, source, save, durable)
from retention import Retained


def schedule(available,n,total):
    require(len(np.unique(available))==len(available) and len(available)>=n,'Setup slots unavailable')
    ids=np.full(total,-1,dtype=np.int32)
    ids[np.random.default_rng(731).choice(available,n,replace=False)]=np.arange(n)
    return ids


class Steps(Retained):
    def __init__(self,base,modules):
        directory=HOME/'steps'
        old,new=[load(folder/'editor-context-v1/edition.json') for folder in (HOME,directory)]
        require({k:v for k,v in old.items() if k!='code'}=={k:v for k,v in new.items() if k!='code'},
                'Pairing data changed')
        super().__init__(base,modules,directory)
        self.setup=Bank(base,'supplement',directory)
        spec=load(directory/'supplements.json')
        require(len(self.setup.lens)==1068 and spec['counts']==dict(setup=1068),'Missing step')
        require(spec['sources']['multipart']==load(HOME/'supplements.json')['sources']['multipart'],
                'Different training module')
        short=self.selection[self.alternative[self.selection]<0]
        slots=short[self.remap[short]==short]
        require(len(short)-len(slots)==3931 and not base.dev[slots].any(),'Invalid control')
        self.setup_ids=schedule(slots,len(self.setup.lens),len(base.lens))
        self.metadata.update(setup=self.setup.metadata,setup_sources=spec['sources'],
            setup_code=sha(Path(__file__)),setup_builder=sha(Path(__file__).with_name('step_data.py')),
            setup_mapping=sha256(self.setup_ids.astype('<i4').tobytes()).hexdigest())

    def pieces(self,base,batch,arm):
        require(arm=='steps','Wrong trial')
        for bank,ids in super().pieces(base,batch,'retained'):
            if bank is base:
                pick=self.setup_ids[ids]
                yield bank,ids[pick<0]
                yield self.setup,pick[pick>=0]
            else:
                yield bank,ids


def run():
    require_fit_checks()
    base=References('twice')
    info=source('typed')[0]
    require(info['arrays']['wire.npz']==load(HOME/'editor-context-v1/edition.json')['base'],'Different replay')
    pilot=Steps(base,info['modules'])
    models=[Trial(base,pilot,m,'steps',HOME/'runs',info['modules']) for m in SMALL]
    with ThreadPoolExecutor(1) as pool:
        for trial in models:
            control=load(HOME/'runs'/trial.mode/'retained/5/training.json')
            require(control['initial']==trial.initial and control['initial_steps']==trial.steps,'Different parent')
            for k in ('mapping','quota','compound','history'):
                require(pilot.metadata[k]==control['spec']['data'][k],'Control changed '+k)
            trial.advance(pool)
            require(trial.steps==control['updates'] and trial.record['order']==control['order'],'Slot schedule changed')
        for trial in models:
            trial.collect()
            print('evaluated',trial.name,trial.rows[-1]['score'],flush=True)
    durable(HOME/'runs/steps.json',lambda p:save(p,[f.summary for f in models]))


if __name__=='__main__':
    run()
