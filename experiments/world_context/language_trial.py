"""One additional joint request vs one duplicate original on the identical prior state."""
from hashlib import sha256
from pathlib import Path
import csv,sys
import numpy as np
from train import DEST
from detour_trial import Returns,data
from experiment import (Bank,Trial,HOME,ThreadPoolExecutor,load,References,require,SMALL,
                        sha,require_fit_checks,source,save,durable,cpu_layout)

variants=('single-language','joint-language')
folder=HOME/'language'
pin=Path(__file__).with_name('results')/'language-input.json'


class Dialogue(Returns):
    def __init__(self,base,modules):
        super().__init__(base,modules)
        self.base_stop=len(self.length)
        self.language=Bank(base,'supplement',folder)
        s=load(folder/'supplements.json')
        for name,h in s['source'].items():
            require(sha(data/name/'edition.json')==h,'Changed module '+name)
        require(s['split']=='train' and s['base']==source('typed')[0]['arrays']['wire.npz'],'Training scope')
        require(s['old']==sha(HOME/'detours/mixed/supplements.json'),'Missing control')
        self.singles=s['counts']['single']
        require(0<self.singles<len(self.language.lens)==s['distinct'],'Empty additions')
        self.control=self.banks['mixed-returns']
        self.rows=np.concatenate((self.rows,self.base_stop+np.arange(s['distinct'])))
        require(np.array_equal(self.control.actions[self.language.ids[:self.singles]],
                               self.language.actions[:self.singles]),'Rewording changed program length')
        lengths=np.maximum(self.language.lens,self.control.lens[self.language.ids])
        self.length=np.concatenate((self.length,lengths))
        self.metadata.update(language=s,language_code=sha(Path(__file__)),unknown_language=self.language.unknown)

    def pieces(self,base,batch,arm):
        require(arm in variants,'Unknown language arm')
        yield from super().pieces(base,batch[batch<self.base_stop],'mixed-returns')
        extra=batch[batch>=self.base_stop]-self.base_stop
        if arm=='single-language':
            yield self.control,self.language.ids[extra[extra>=self.singles]]
            extra=extra[extra<self.singles]
        yield self.language,extra


def plan(base,pilot):
    digest=sha256()
    order=pilot.groups(4)
    counts=dict.fromkeys(variants,0)
    seen=[]
    for batch in order:
        digest.update(batch.astype('<i4').tobytes())
        seen.extend(batch)
        for arm in variants:
            parts=list(pilot.pieces(base,batch,arm))
            require(sum(len(ii) for _,ii in parts)==len(batch),'Dropped requests')
            counts[arm]+=sum(int(bank.actions[ii].sum()) for bank,ii in parts)
    require(sorted(seen)==sorted(pilot.rows) and len(set(seen))==len(pilot.rows),'Repeated slot')
    with (pin.parent/'review.csv').open() as f:
        ref=next(csv.DictReader(f))
    require(ref['case']=='all' and int(ref['slots'])==len(pilot.rows)-len(pilot.language.lens)-len(pilot.control.lens),'Control changed')
    long=int(ref['both'])+pilot.metadata['returns']['mixed-returns']['meta']['long']
    return dict(order=digest.hexdigest(),decisions=counts,turns=len(seen),batches=len(order),
                long=long+len(pilot.language.lens),inputs=pilot.metadata['language'])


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
    pilot=Dialogue(base,modules)
    expected=plan(base,pilot)
    if check:
        save(pin,expected)
        print(expected['turns'],expected['decisions'],expected['order'])
        return
    require(load(pin)==expected,'Different CPU preflight')
    fits=[Trial(base,pilot,mode,arm,HOME/'runs',modules) for mode in SMALL for arm in variants]
    with ThreadPoolExecutor(1) as pool:
        for f in fits:
            old=load(HOME/'runs'/f.mode/'mixed-returns/5/training.json')
            require(old['initial']==f.initial and old['initial_steps']==f.steps,'Different parent')
            require(old['spec']['optimizer']==f.spec['optimizer'],'Different optimizer')
            f.advance(pool)
            require(all(f.record[k]==expected[k] for k in ('turns','order')) and
                    f.record['decisions']==expected['decisions'][f.arm] and
                    f.record['updates']-f.record['initial_steps']==expected['batches'],'Different budget')
        for f in fits:
            f.collect()
            print('evaluated',f.name,f.rows[-1]['score'],flush=True)
    durable(HOME/'runs/language.json',lambda p:save(p,[f.summary for f in fits]))


if __name__=='__main__':
    require(sys.argv[1:] in (['--cpu'],['--pworker']),'Specify --cpu or --pworker')
    run(sys.argv[1]=='--cpu')
