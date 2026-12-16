"""Generate the held-out turns in closed loop without ever passing the reply to the VM."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from train import bank,Model,work,root,kb,start,NAMES,cert,serialize,canonical,grade,surfaces
import json,random

models={name:Model.load(work/(name+'.npz')) for name in ['step','balanced']}


def run(item):
    i,uid,n,hist,_,cur=item
    variants=list(bank)
    random.Random(f'{i}/{uid}/{n}').shuffle(variants)
    outputs=[]
    for model in models.values():
        vm=start(dict(kb,options=variants),cur,hist)
        model.solve(vm,max_steps=4)
        assert vm.halted and len(vm.trace)==4
        key=vm.proof[vm.trace[1].get('source')]
        out=serialize([vm.wmem[k] for k in vm.proof['output']])
        assert canonical(out)==canonical(cert[key]['sop'])
        outputs.append((surfaces.index(cert[key]['output']),serialize(vm.circuit())))
    return outputs


if __name__=='__main__':
    held=[r for line in (work/'pairs.jsonl').read_text().splitlines() if (r:=json.loads(line))[0]>=120]
    gold=[surfaces.index(cert[r[6]]['output']) for r in held]
    outcomes={name:[] for name in models}
    with ProcessPoolExecutor(6) as pool,(work/'runs.jsonl').open('w') as f:
        for outputs in pool.map(run,[r[:6] for r in held],chunksize=12):
            for name,(index,sop) in zip(models,outputs):
                f.write(json.dumps(sop)+'\n')
                outcomes[name].append(index)
    report={key:grade(v,gold) for key,v in outcomes.items()}
    for k,indices in outcomes.items():
        print(k,report[k]['exact'],Counter(surfaces[i] for i in indices),flush=True)
        report[k]['outputs']=Counter(surfaces[i] for i in indices)
    (root/'execution.json').write_text(json.dumps(report,indent=2)+'\n')
