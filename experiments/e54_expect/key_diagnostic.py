"""One separate measurement of the resumed key rule, independent of the stage-three gate."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from wirevm import corpus,parse
from wirevm.tools.event_key import wordnet
from wirevm.tools.expectations import project
from read_sides import ROOT


def scan(i):
    counts=Counter()
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for t in ts:
            for graph in t['circuits']:
                levels,route,clause=project(parse(graph) if graph else [])
                counts['total']+=1
                counts['with_key']+=bool(levels)
                counts['with_predicate']+='verb' in levels
                counts[route]+=1
                counts[route+'_with_key']+=bool(levels)
                counts[route+'_with_predicate']+='verb' in levels
                if route in ('main','tie'):
                    assert clause
                if route in ('social','unread','unresolved'):
                    assert not levels
    return counts


def measure():
    target=ROOT/'key-diagnostic.json'
    if target.exists():
        raise FileExistsError('The separate test measurement is already recorded')
    wordnet()
    results={}
    with ProcessPoolExecutor(10) as pool:
        for i,counts in enumerate(pool.map(scan,range(120,145)),120):
            results[i]=counts
            print(i,counts['total'],flush=True)
    total=Counter()
    for counts in results.values():
        total.update(counts)
    before=json.loads((ROOT/'stage2.json').read_text())['test_sentences']
    assert total['total']==before['total']
    assert total['total']==sum(total[k] for k in ('single','social','unread','main','tie','unresolved'))
    report=dict(original=before,current=total,modules=results)
    with target.open('x') as f:
        f.write(json.dumps(report,indent=2)+'\n')
    print(total,flush=True)


if __name__=='__main__':
    measure()
