"""Count reference-assisted upper bounds before choosing whether to test clarification."""
from collections import Counter
import json
import os
from pathlib import Path

from wirevm.tools.value_frames import kind
from freeze_contract import sha,raw,load,previous,contracts,source,DATA as STORE,HERE as PREV

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ['QDATA'])


def nominations(split):
    blob = (STORE/(split+'.json')).read_bytes()
    assert sha(blob)==load(PREV/'frozen.json')[split]['sha256']
    for (name,steps),(uid,changes) in zip(raw(split),json.loads(blob),strict=True):
        assert name==uid
        extra = dict(changes)
        candidates = []
        for j,step in enumerate(steps):
            pred = previous(step)
            if pred and 2*j in extra:
                added = {k:v['evidence']['value'] for k,v in extra[j*2][1].items()}
                assert not added.keys() & pred[1].keys()
                pred[1].update(added)
            candidates.append((tuple(pred[0]),pred[1]) if pred else None)
        yield name,candidates


def opportunity(split):
    schema,series = source(split)
    calls = {c.name:c for c in contracts(schema)}
    slots = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
    failures,holes,first = Counter(),Counter(),Counter()
    for (name,preds),(uid,turns) in zip(nominations(split),series,strict=True):
        assert name==uid and len(preds)*2==len(turns)
        diffs = []
        position = None
        possible = None
        for i,pred in enumerate(preds):
            ref = turns[2*i+1][1]
            c = calls[pred[0]] if pred else None
            missing = set(c.required)-pred[1].keys() if c else set()
            if len(missing)==1:
                holes['conditional'] += 1
                if position is None:
                    position = i
                if not diffs:
                    holes['before_divergence'] += 1
            expected = ref[:2] if ref else None
            if (None if missing else pred)==expected:
                continue
            if not ref or not pred or ref[0]!=pred[0]:
                diffs.append('method_or_timing')
                continue
            gold,actual = ref[1],pred[1]
            delta = [k for k in gold.keys()|actual.keys() if gold.get(k)!=actual.get(k)]
            for k in delta:
                category = ('erase' if k not in gold else 'replace' if k in actual
                            else 'required' if k in c.required else 'optional')
                diffs.append(category)
                if i==position and category=='required':
                    spec = slots[c.service,k]
                    possible = 'enum' if spec['is_categorical'] else kind(gold[k])
        if not diffs:
            failures['exact'] += 1
        else:
            if 'method_or_timing' in diffs:
                failures['method_or_timing'] += 1
            elif len(diffs)>1:
                failures['several_fields'] += 1
            else:
                failures[diffs[0]] += 1
                if possible:
                    first[possible] += 1
    assert failures['exact']==load(PREV/'results.json')[split]['complete']['totals'][2]
    return dict(dialogues=len(series),paths=failures,one_required_hole=holes,first_opportunity=first)


if __name__=='__main__':
    report = {s:opportunity(s) for s in ('dev','test')}
    print(report)
    (HERE/'opportunity.json').write_text(json.dumps(report,indent=2)+'\n')
