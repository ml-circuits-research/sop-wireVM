"""Run on fixed nominations. The reference for each step stays outside the proposal."""
from dataclasses import asdict
import json
from multiprocessing import get_context
from count_relations import HERE,ENTRY,DATA,PLAN,MODEL,source,read,load,sha,contracts,Votes
from residual import DESIGN,RESIDUAL
from freeze_boundary import raw,PREV
from boundary_rows import previous
from freeze_entry import fetch,Readings,ENTRY as FIRST
from wirevm.tools.contract_grounding import ContractGrounding

SPLITS = ('dev','test','soda')
ARMS = ('before','shared','remaining','rotated','remaining_rotated')


def data(split):
    if split=='soda':
        schema = source('test')[0]
        panel = load(FIRST/'social.json')['readings']
        sample = load(ENTRY.parent/'e75_persona/sample.json')
        series = [(r['uid'],[(r['text'],None),(None,None)]) for r in fetch('persona-sample',sample['sha'])]
        assert len(series)==5000 and sha(json.dumps(series).encode())==panel['panel']
        reader = Readings('rvss')
        syntax = {t[0][0]:reader.known[t[0][0]] for _,t in series}
        assert sha(json.dumps([syntax[t[0][0]] for _,t in series]).encode())==panel['readings']
    else:
        schema,series = source(split)
        syntax,info = read(series)
        assert info==load(FIRST/(split+'.json'))['readings']
    return schema,dict(series),syntax


def project(item):
    n,steps = item
    prefix = []
    proposals = []
    for j,(text,obs) in enumerate(ds[n]):
        if j%2:
            if text is not None:
                prefix.append((text,syntax[text],obs))
            continue
        prefix.append((text,syntax[text],None))
        base = steps[j//2]
        if base['move'] not in (-1,1) or 'method' not in base:
            continue
        name,values = previous(base)
        c = methods[tuple(name)]
        predictions = []
        for reader in readers:
            extra = reader.read(prefix,c,values)
            assert not extra.keys() & values.keys()
            for k,a in extra.items():
                w = a.evidence
                assert 0<=w.anchor_step<=w.step<=j and not w.step%2
                assert w.start<w.end and a.support.roles>=2 and w.value in reader.signals.roles[c.name][k][1]
            predictions.append({k:asdict(a) for k,a in extra.items()})
        if any(predictions):
            proposals.append([j,predictions])
    return [n,proposals]


def freeze(split):
    global ds,syntax,methods,readers
    schema,ds,syntax = data(split)
    methods = {c.name:c for c in contracts(schema)}
    readers = [ContractGrounding(schema,Votes.load(p),rotated=rotate)
               for rotate in (False,True) for p in (MODEL,RESIDUAL)]
    with get_context('fork').Pool(12) as pool:
        results = list(pool.imap(project,raw(split),chunksize=16))
    blob = json.dumps(results,separators=(',',':'),sort_keys=True).encode()
    (DATA/(split+'.json')).write_bytes(blob)
    return dict(sha256=sha(blob),dialogues=len(results),affected_turns=sum(len(r) for _,r in results))


if __name__=='__main__':
    hashes = [sha(p.read_bytes()) for p in (MODEL,RESIDUAL)]
    for h,name,plan in zip(hashes,('counts','residual'),(PLAN,DESIGN),strict=True):
        meta = load(HERE/(name+'.json'))
        assert meta['protocol']==plan and meta['sha256']==h
    frozen = dict(protocol=PLAN,additional=DESIGN,arms=ARMS,tables=hashes,
                  previous=sha((PREV/'frozen.json').read_bytes()))
    for s in SPLITS:
        frozen[s] = freeze(s)
        print(s,frozen[s],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(frozen,indent=2)+'\n')
