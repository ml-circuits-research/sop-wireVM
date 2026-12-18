"""One new data treatment against the frozen history control."""
from pathlib import Path
from experiment import (Bank, Pilot, Trial, HOME, ThreadPoolExecutor, load, References, require,
                        SMALL, sha, require_fit_checks, source, save, durable)

def run():
    require_fit_checks()
    previous=load(HOME/'runs/completed.json')
    require(len(previous)==6,'Incomplete controls')
    base=References('twice')
    info=source('typed')[0]
    require(info['arrays']['wire.npz']==load(HOME/'editor-context-v1/edition.json')['base'],'Different replay')
    pilot=Pilot(base)
    addition=Bank(base,'compound')
    require(len(addition.lens)==len(pilot.extra.lens)==4990,'Changed slot count')
    # Preserve the original ordering and length buckets, even when a slot
    # becomes longer. The collator pads to the true maximum of each batch.
    pilot.extra=addition
    pilot.metadata.update(compound=addition.metadata,compound_unknown=addition.unknown,
                          schedule=sha(Path(__file__)),parents=sha(HOME/'runs/completed.json'))
    trials=[Trial(base,pilot,m,'compound',HOME/'runs',info['modules']) for m in SMALL]
    with ThreadPoolExecutor(1) as pool:
        for f in trials:
            control=load(HOME/'runs'/f.mode/'history/5/training.json')
            require(control['initial']==f.initial and control['initial_steps']==f.steps,'Different parent')
            f.advance(pool)
            require(f.steps==control['updates'] and f.record['order']==control['order'],'Different optimization schedule')
        for f in trials:
            f.collect()
            print('evaluated',f.name,f.rows[-1]['score'],flush=True)
    durable(HOME/'runs/compound.json',lambda p:save(p,[f.summary for f in trials]))

if __name__=='__main__':run()
