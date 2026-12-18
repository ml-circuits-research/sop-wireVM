"""Two matched continuations. Vary only the prior world of the appended inputs."""
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from train import DEST
from steps import Steps
from experiment import (Bank,Trial,HOME,ThreadPoolExecutor,load,References,require,SMALL,
                        sha,require_fit_checks,source,save,durable,cpu_layout)

arms={'short-returns':'old','mixed-returns':'mixed'}
folder=HOME/'detours'
data=Path('../sop-llm-dataset/dataset/assistant')
pin=Path(__file__).with_name('results')/'detour-input.json'


class Returns(Steps):
    def __init__(self,base,modules):
        super().__init__(base,modules)
        self.offset=len(base.lens)
        self.banks={}
        stamps={}
        for arm,name in arms.items():
            meta=load(folder/name/'supplements.json')
            require(meta['arm']==name and meta['split']=='train','Unexpected bank')
            for k,v in meta['source'].items():
                require(sha(data/k/'edition.json')==v,'Changed '+k)
            bank=Bank(base,'supplement',folder/name)
            self.banks[arm]=bank
            stamps[arm]=dict(meta=meta,unknown=bank.unknown)
        left,right=self.banks.values()
        a,b=[x['meta'] for x in stamps.values()]
        require(a['cohort']==b['cohort'] and a['source']==b['source'],'Different inputs')
        require(a['base']==b['base']==source('typed')[0]['arrays']['wire.npz'],'Base changed')
        require(np.array_equal(left.gold[:,[0,2]],right.gold[:,[0,2]]) and
                np.array_equal(left.actions,right.actions),'Changed operations')
        require(len(left.lens)==len(right.lens)==14736 and a['long']==0 and b['long']==14736,
                'Incomplete overlay')
        require(len(self.rows)==89893 and np.max(self.rows)<self.offset,'Unexpected steps cohort')
        self.rows=np.concatenate((self.rows,self.offset+np.arange(len(left.lens))))
        self.length=np.concatenate((self.length,np.maximum(left.lens,right.lens)))
        self.metadata.update(returns=stamps,trial=sha(Path(__file__)))

    def pieces(self,base,batch,arm):
        extra=batch>=self.offset
        yield from super().pieces(base,batch[~extra],'steps')
        yield self.banks[arm],batch[extra]-self.offset


def plan(base,pilot):
    order=sha256()
    n=decisions=0
    labels=[]
    for batch in pilot.groups(4):
        order.update(batch.astype('<i4').tobytes())
        counts=[]
        for arm in arms:
            slices=list(pilot.pieces(base,batch,arm))
            require(sum(len(ii) for _,ii in slices)==len(batch),'Lost training position')
            counts.append(sum(int(bank.actions[ii].sum()) for bank,ii in slices))
        require(counts[0]==counts[1],'Changed decision count')
        decisions+=counts[0]
        n+=len(batch)
        labels.extend(batch[batch>=len(base.lens)]-len(base.lens))
    require(n==104629 and sorted(labels)==list(range(14736)),'Missing labels')
    for mode in SMALL:
        old=load(HOME/'runs'/mode/'steps/5/training.json')
        require(all(pilot.metadata[k]==v for k,v in old['spec']['data'].items()),'Earlier inputs changed')
        require(decisions==old['decisions']+int(next(iter(pilot.banks.values())).actions.sum()),'Decision count')
    return dict(turns=n,decisions=decisions,order=order.hexdigest(),added=len(labels),batches=(n+255)//256,
                inputs=pilot.metadata['returns'],implementation=pilot.metadata['trial'])


def run(check):
    if check:
        base=cpu_layout('twice')
        with np.load(DEST/'typed/wire.npz',allow_pickle=False) as f:
            base.lens=f['lens']
            base.dev=f['dev']
            base.actions=np.bincount(f['gold'][:,0])
    else:
        require_fit_checks()
        base=References('twice')
    modules=source('typed')[0]['modules']
    pilot=Returns(base,modules)
    expected=plan(base,pilot)
    if check:
        save(pin,expected)
        print(expected['turns'],expected['decisions'],expected['order'])
        return
    require(load(pin)==expected,'Different CPU preflight')
    fits=[Trial(base,pilot,mode,arm,HOME/'runs',modules) for mode in SMALL for arm in arms]
    with ThreadPoolExecutor(1) as pool:
        for f in fits:
            old=load(HOME/'runs'/f.mode/'steps/5/training.json')
            require(old['initial']==f.initial and old['initial_steps']==f.steps,'Different parent')
            require(old['spec']['optimizer']==f.spec['optimizer'],'Different optimizer')
            f.advance(pool)
            require(all(f.record[k]==expected[k] for k in ('turns','order','decisions')) and
                    f.record['updates']-f.record['initial_steps']==expected['batches'],'Different budget')
        for f in fits:
            f.collect()
            print('evaluated',f.name,f.rows[-1]['score'],flush=True)
    durable(HOME/'runs/returns.json',lambda p:save(p,[f.summary for f in fits]))


if __name__=='__main__':
    require(sys.argv[1:] in (['--cpu'],['--pworker']),'Specify --cpu or --pworker')
    run(sys.argv[1]=='--cpu')
