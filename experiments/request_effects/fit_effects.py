"""Vary automatic training targets alone. No annotated request attributes."""
from collections import Counter
import json
import os
from pathlib import Path
import numpy as np

from links import a, ROOT, SEEDS, SPLITS, fit, prepare, vocabulary, key, sha, infer
from provenance import OUT as PREVIOUS
from streams import files, strip_annotations, text
from wirevm.tools.observed_values import additional

HERE = Path(__file__).parent
OUT = Path(os.environ['PD'])
PROTOCOL = sha((HERE/'protocol.md').read_bytes())


def continuations(split):
    result = {}
    for _,filename,source in files((split,)):
        if filename=='schema.json':
            continue
        for original in source:
            d = strip_annotations(original)
            for i,t in enumerate(d['turns']):
                if i and t['speaker']=='SYSTEM':
                    result[d['dialogue_id'],i-1] = '' if t['frames'] else text(t)
    return result


def train():
    assert a.DEVICE=='cuda'
    batch, original, data, _ = prepare('train',vocabulary(),isolate=True)
    old = json.loads((ROOT/'provenance-fit.json').read_bytes())
    matrix = original.cpu().numpy().copy()
    assert sha(matrix.tobytes()) == old['targets']
    following = continuations('train')
    rows, changes = [], Counter()
    for i,r in enumerate(data['rows']):
        obs = r['obs']
        fields = list(data['schema'][obs['service']])
        reply = following[key(r)]
        new = additional(obs, fields, reply)
        added = [k for j,k in enumerate(fields) if not matrix[i,j] and k in new]
        if added:
            rows.append([*key(r),i,obs['service'],' '.join(added),' '.join(new[k] for k in added)])
            for k in added:
                changes[new[k]]+=1
                matrix[i,fields.index(k)] = 1
    ledger = json.dumps(rows).encode()
    (OUT/'training.json').write_bytes(ledger)
    report = dict(protocol=PROTOCOL, turns=len(matrix), original=old['targets'], targets=sha(matrix.tobytes()),
                  changes=changes, changed=len(rows), active=int(matrix.any(1).sum()),ledger=sha(ledger),fits={})
    print(report,flush=True)
    (OUT/'control').mkdir(exist_ok=True)
    reference = fit('linked',batch,original,SEEDS[0],OUT/'control')
    assert reference['sha256']==old['fits'][str(SEEDS[0])]['sha256']
    report['control']=reference['sha256']
    new_y = a.tensor(matrix)
    for seed in SEEDS:
        result = fit('linked',batch,new_y,seed,OUT)
        assert result['start']==old['fits'][str(seed)]['start']
        report['fits'][str(seed)]=result
        (OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


def predict():
    report = json.loads((OUT/'fit.json').read_bytes())
    assert report['protocol']==PROTOCOL
    base = json.loads((ROOT/'provenance.json').read_bytes())
    hashes = dict(protocol=PROTOCOL, fits=sha((OUT/'fit.json').read_bytes()))
    for split in SPLITS:
        batch, _, data, _ = prepare(split,vocabulary(),isolate=True)
        raw = (PREVIOUS/(split+'.json')).read_bytes()
        assert sha(raw)==base['hashes'][split]
        old = json.loads(raw)
        assert old['keys']==[list(key(r)) for r in data['rows']]
        runs = {}
        for seed in map(str,SEEDS):
            pred = infer('linked',batch,data,int(seed),OUT,report['fits'][seed])
            runs[seed] = dict(prior=old['decisions'][seed]['isolated'],equivalent=pred)
        raw = json.dumps(dict(keys=old['keys'],decisions=runs),separators=(',',':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        hashes[split]=sha(raw)
    (OUT/'frozen.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(hashes,flush=True)


if __name__=='__main__':
    train()
    predict()
