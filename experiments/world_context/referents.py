"""Swap short reference prefixes for verified inventories or drawings in the same training slots."""
from pathlib import Path
import numpy as np
from experiment import (Bank, Trial, HOME, ThreadPoolExecutor, load, References, require,
                        SMALL, sha, require_fit_checks, source, save, durable)
from steps import Steps


class Referents(Steps):
    def __init__(self,base,modules):
        super().__init__(base,modules)
        folder=HOME/'referents'
        published=Path(__file__).with_name('results')/'referents-input.json'
        for name,digest in load(published)['sources'].items():
            require(sha(Path('../sop-llm-dataset/dataset/assistant')/name/'edition.json')==digest,'Changed '+name)
        require(sha(published)==sha(folder/'supplements.json'),'Dataset version conflict')
        self.new=Bank(base,'supplement',folder)
        ids=self.new.ids
        require(np.array_equal(self.new.actions,base.actions[ids]),'Changed decision count')
        require(len(np.unique(ids))==len(ids)==load(published)['counts']['matched'],'Duplicate pairing')
        require(np.isin(ids,self.selection).all() and not base.dev[ids].any() and
                (self.remap[ids]==ids).all() and (self.setup_ids[ids]<0).all() and
                (self.alternative[ids]<0).all(),'Changed a reserved slot')
        self.mapping=np.full(len(base.lens),-1,dtype=np.int32)
        self.mapping[ids]=np.arange(len(ids))
        self.metadata.update(referents=sha(published),referents_code=sha(Path(__file__)),
                             referents_unknown=self.new.unknown)

    def pieces(self,base,batch,arm):
        require(arm=='referents','Wrong trial')
        for bank,ids in super().pieces(base,batch,'steps'):
            if bank is base:
                mapped=self.mapping[ids]
                yield bank,ids[mapped<0]
                yield self.new,mapped[mapped>=0]
            else:
                yield bank,ids


def run():
    require_fit_checks()
    base=References('twice')
    info=source('typed')[0]
    require(info['arrays']['wire.npz']==load(HOME/'referents/supplements.json')['base'],'Different replay')
    pilot=Referents(base,info['modules'])
    trials=[Trial(base,pilot,m,'referents',HOME/'runs',info['modules']) for m in SMALL]
    with ThreadPoolExecutor(1) as pool:
        for trial in trials:
            control=load(HOME/'runs'/trial.mode/'steps/5/training.json')
            require(control['initial']==trial.initial and control['initial_steps']==trial.steps,'Different parent')
            require(control['spec']['optimizer']==trial.spec['optimizer'],'Different optimizer')
            for k,v in control['spec']['data'].items():
                require(pilot.metadata[k]==v,'Different control '+k)
            trial.advance(pool)
            for k in ('order','turns','updates','decisions'):
                require(trial.record[k]==control[k],'Changed '+k)
        for trial in trials:
            trial.collect()
            print('evaluated',trial.name,trial.rows[-1]['score'],flush=True)
    durable(HOME/'runs/referents.json',lambda p:save(p,[f.summary for f in trials]))


if __name__=='__main__':
    run()
