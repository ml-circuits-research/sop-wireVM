"""Post-comparison localization of the zero-hit classes. No retraining or interventions."""
import json,csv,hashlib,gzip
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from wirevm.tools import toolvss,routing,chat
from examples import joined
from data import ROOT,WORK,base
from choice_audit import candidate


def worker():
    global models
    models=[base(),candidate()]


def trace(row):
    i,uid,j,target,circuits=row
    sop=joined(circuits)
    result=[]
    for bot in models:
        bot.reset()
        policy=bot.policy
        vm=toolvss.begin(bot.kb,sop,0,machine=chat.ChatVM)
        ids,_=routing.evidence(vm)
        at=policy['vocab'].searchsorted(ids).clip(max=len(policy['vocab'])-1)
        at=at[policy['vocab'][at]==ids]
        raw=policy['bias']+policy['weights'][at].sum(axis=0,dtype=np.float32)*policy['scales']
        top=str(policy['names'][raw.argmax()])
        output=chat.run(bot,vm,8,4)
        result.append((top,output.proof.get('act'),output.proof.get('appraisal',{}).get('sign')))
    return target,result


def run():
    raw=gzip.decompress((WORK/'held.jsonl.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads((ROOT/'held.json').read_text())['sha256']
    policy=base().policy
    family=dict(policy['tone_families'])
    actions=dict(policy['affect_actions'])
    seen=Counter()
    counts=Counter()
    with ProcessPoolExecutor(10,initializer=worker) as pool:
        for target,pair in pool.map(trace,map(json.loads,raw.splitlines()),chunksize=128):
            seen[target]+=1
            for tag,(first,choice,sign) in zip(['e63','e65'],pair):
                counts[tag,target,'raw']+=int(target==first)
                counts[tag,target,'final']+=int(target==choice)
                if target in family:
                    counts[tag,target,'compatible']+=int(sign==family[target])
                    counts[tag,target,'compatible_default']+=int(sign==family[target] and choice==actions[sign])
    with (ROOT/'trace.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['model','reference','cases','raw_top','selected','sign','sign_compatible','default_selected_if_compatible'])
        for tag in ['e63','e65']:
            for target,n in sorted(seen.items()):
                w.writerow([tag,target,n,counts[tag,target,'raw'],counts[tag,target,'final'],family.get(target,''),
                            counts[tag,target,'compatible'],counts[tag,target,'compatible_default']])
    report=json.loads((ROOT/'primary.json').read_text())
    for tag in ['e63','e65']:
        assert sum(counts[tag,k,'final'] for k in seen)==report[tag]['matches']
        print(tag,sum(counts[tag,k,'raw'] for k in seen),report[tag]['matches'],flush=True)


if __name__=='__main__':
    run()
