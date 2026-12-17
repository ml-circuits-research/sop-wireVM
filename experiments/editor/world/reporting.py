"""Summarise actual executions, keeping target order and speaker evidence separate."""
from collections import Counter
import sys
from shared import WORK, WORLD, CIRCUITS, SPEC, fingerprint, json, parse, digest, specification
from compare import totals


def audit(mode):
    folder=SPEC.parent/'comparison'
    source=WORK/(mode+'-test-report.json')
    meta=json.loads(source.read_text())
    rows=json.loads((WORK/(mode+'-test.json')).read_text())
    assert WORLD and meta['manifest']==fingerprint() and meta['model']==mode
    assert totals(rows)==meta['counts']
    assert len(rows)==specification()['counts']['test.turns']
    assert meta['counts']['complete'][1]==specification()['counts']['test.sessions']
    identity=digest(json.dumps([[r[k] for k in ('i','source','session','turn','text','target')] for r in rows]))
    errors=Counter(r['error'] for r in rows if r['error'])
    assert sum(errors.values())==meta['counts']['refusal'][0]
    first=Counter()
    groups={'dialogue':[], 'drawing':[], 'mixed':[]}
    def domain(t):
        if t.startswith('tool.draw-'):return 'drawing'
        if t.startswith('tool.dialog-'):return 'dialogue'
        return 'other'
    for r in rows:
        expected=[domain(w.type) for w in parse(r['target'])]
        actual=list(map(domain,r['proposed_tools']))
        first[expected[0]+' to '+(actual[0] if actual else 'none')]+=1
        groups[expected[0] if len(set(expected))==1 else 'mixed'].append(r)
    result=dict(dataset=fingerprint(),model=mode,test_order=identity,first_family=first,
                by_request={k:totals(v) for k,v in groups.items()},refusals=errors)
    # Optional comparison against the previous local deployment on matched requests.
    baseline=WORK.parent/'reference-dialogue'/(mode+'-test.json')
    # The old baseline contains grammar-labelled sessions excluded from circuits.
    if not CIRCUITS and baseline.is_file():
        from references.routing import results, summary, compare
        before,stamp=results('reference-dialogue',mode)
        after,_=results('world',mode)
        result['original_panel']=dict(baseline=stamp,previous=summary(before),
                                      current=summary(after),changes=compare(before,after))
    for file in folder.glob('*-execution.json'):
        other=json.loads(file.read_text())
        if other['test_order']!=identity or other['dataset']!=fingerprint():
            raise ValueError('mismatched comparison '+str(file))
    (folder/(mode+'-total.json')).write_bytes(source.read_bytes())
    (folder/(mode+'-execution.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(mode,'success',meta['counts']['success'],'first family',first,'errors',errors.most_common(4))


if __name__=='__main__':
    audit(sys.argv[1])
