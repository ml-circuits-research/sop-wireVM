"""Next-question and subsequent operation evidence only during training."""
from collections import Counter
import json

from fit_effects import (OUT as BASE, HERE, ROOT, SEEDS, SPLITS, files, key, sha, fit, prepare,
                         vocabulary, infer, a)
from wirevm.tools.observed_values import redirected

OUT = BASE/'direction'
PLAN = sha((HERE/'direction.md').read_bytes())


def following_calls(split):
    steps = {}
    for _,name,dialogs in files((split,)):
        if name=='schema.json':
            continue
        for d in dialogs:
            for i,t in enumerate(d['turns']):
                if i>=3 and t['speaker']=='SYSTEM':
                    steps[d['dialogue_id'],i-3] = [(f['service'], f['service_call']['parameters'])
                                                   for f in t['frames'] if f.get('service_call')]
    return steps


def train():
    from fit_effects import continuations
    assert a.DEVICE=='cuda'
    batch, original, data, _ = prepare('train',vocabulary(),isolate=True)
    notes = json.loads((HERE/'fit.json').read_bytes())
    matrix = original.cpu().numpy().copy()
    assert sha(matrix.tobytes()) == notes['original']
    raw = (BASE/'training.json').read_bytes()
    assert sha(raw)==notes['ledger']
    for dialogue,turn,i,service,added,_ in json.loads(raw):
        assert key(data['rows'][i])==(dialogue,turn)
        fields = list(data['schema'][service])
        for k in added.split():
            matrix[i,fields.index(k)] = 1
    assert sha(matrix.tobytes())==notes['targets']
    replies, calls = continuations('train'), following_calls('train')
    rows, totals = [], Counter()
    for i,r in enumerate(data['rows']):
        o = r['obs']
        fields = list(data['schema'][o['service']])
        targets = {k for j,k in enumerate(fields) if matrix[i,j]}
        asks, reused = redirected(o,replies[key(r)],calls.get(key(r),()),targets)
        removed = asks | reused
        if removed:
            rows.append([*key(r),i,o['service'],' '.join(sorted(asks)),' '.join(sorted(reused))])
            totals.update(removed=len(removed),question=len(asks),reused=len(reused),both=len(asks&reused))
            for k in removed:
                matrix[i,fields.index(k)] = 0
    ledger = json.dumps(rows).encode()
    (OUT/'training.json').write_bytes(ledger)
    report = dict(protocol=PLAN,turns=len(matrix),base=notes['targets'],targets=sha(matrix.tobytes()),
                  changes=totals,changed=len(rows),active=int(matrix.any(1).sum()),ledger=sha(ledger),fits={})
    print(report,flush=True)
    labels = a.tensor(matrix)
    for seed in SEEDS:
        result = fit('linked',batch,labels,seed,OUT)
        assert result['start']==notes['fits'][str(seed)]['start']
        report['fits'][str(seed)]=result
        (OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


def predict():
    report = json.loads((OUT/'fit.json').read_bytes())
    assert report['protocol']==PLAN
    hashes = dict(protocol=PLAN, fits=sha((OUT/'fit.json').read_bytes()))
    base = json.loads((HERE/'results.json').read_bytes())
    for split in SPLITS:
        batch, _, data, _ = prepare(split,vocabulary(),isolate=True)
        raw = (BASE/(split+'.json')).read_bytes()
        assert sha(raw)==base['hashes'][split]
        cases = json.loads(raw)
        assert cases['keys']==[list(key(r)) for r in data['rows']]
        for seed in map(str,SEEDS):
            cases['decisions'][seed]['direction'] = infer('linked',batch,data,int(seed),OUT,report['fits'][seed])
        raw = json.dumps(cases,separators=(',',':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        hashes[split] = sha(raw)
    (OUT/'frozen.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(hashes,flush=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    train()
    predict()
