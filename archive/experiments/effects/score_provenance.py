"""Measure the source attribution intervention on already frozen projections."""
import json

from provenance import ROOT, OUT, PLAN, SPLITS, SEEDS, key, sha
from streams import read, half
from source import files
from score_automatic import reference
from measure import compare, parent
from wirevm.tools.effects import EffectIndex, ResultSession, lookup
from wirevm.tools.quotation import QuotedValues
from wirevm.tools.dialogue import assertion
from publish_links import ledger

METHODS = ('linked','isolated')


def group(rows, measures):
    report = dict(n=len(rows))
    for m in measures:
        paired = [dict(dialogue=r['dialogue'], **{name+'_'+m:sum(x[m] for x in r[name])
                                                   for name in METHODS}) for r in rows]
        counts = {a:[sum(r[a][i][m] for r in rows) for i in range(len(SEEDS))] for a in METHODS}
        delta = compare(paired,m,'isolated','linked')
        report[m] = dict(counts=counts,delta=[round(v/len(SEEDS),6) for v in delta] if delta else [])
    return report


def score(split, frozen, publish):
    data, _, syntax = read(split)
    cases = [r for r in data['rows'] if half(r)]
    assert frozen['keys'] == [list(key(r)) for r in cases]
    seen, refs = reference(split)
    assert set(refs)==set(map(key,cases))
    changed = {(d['dialogue_id'],i-1) for _, name, group_ in files((split,)) if name!='schema.json'
               for d in group_ for i,t in enumerate(d['turns']) if t['speaker']=='SYSTEM'
               and any(f.get('service_results') for f in t['frames'])}
    choices = frozen['decisions']
    axes = {s:EffectIndex(fields) for s,fields in data['schema'].items()}
    surfaces = set()
    for i,r in enumerate(cases):
        o=r['obs']
        for goals in {tuple(run[a][i]) for run in choices.values() for a in METHODS}:
            values = lookup(axes[o['service']].axes,o['rows'],o['visible'],goals)
            surfaces.update(assertion(v) for v in values.values())
    bot = parent()
    bot.reader.read(sorted(surfaces),jobs=6,chunk=80)
    s = ResultSession(bot,None,None,None)
    s.checked = QuotedValues(bot)
    rows = []
    for i,r in enumerate(cases):
        o = r['obs']
        truth = refs[key(r)]
        s.index=axes[o['service']]
        s.attach(o['rows'],o['visible'])
        item = dict(dialogue=r['dialogue'],turn=r['turn'],count=len(truth),
                    new=o['service'] not in seen,changed=key(r) in changed)
        memo = {}
        for name in METHODS:
            item[name] = []
            for seed in SEEDS:
                selected=tuple(choices[str(seed)][name][i])
                if selected not in memo:
                    result, _ = s.execute(syntax[o['utterance']],selected)
                    values = result['values'] if result else {}
                    if values:
                        assert len(s.calls)==4*len(selected)
                        assert values==lookup(s.index.axes,s.records,s.facts,selected)
                    memo[selected] = dict(axes=int(set(selected)==set(truth)),
                        correct=int(bool(truth) and values==truth), spoken=int(bool(values)),
                        wrong=int(bool(values) and values!=truth), partial=int(bool(values) and values.items()<truth.items()))
                item[name].append(memo[selected])
        rows.append(item)
    requested = [r for r in rows if r['count']]
    empty = [r for r in rows if not r['count']]
    metrics = ('axes','correct','wrong','partial')
    report = dict(requests=group(requested,metrics),multiple=group([r for r in requested if r['count']>1],metrics),
                  unseen=group([r for r in requested if r['new']],metrics),empty=group(empty,('spoken',)),
                  empty_with_result=group([r for r in empty if r['changed']],('spoken',)),
                  empty_without_result=group([r for r in empty if not r['changed']],('spoken',)))
    previous = json.loads((ROOT/'literals.json').read_text())['results'][split]['quoted']
    assert report['requests']['correct']['counts']['linked'][0]==previous['requests']['complete']
    assert report['empty']['spoken']['counts']['linked'][0]==previous['unsolicited']
    for name,entry in report.items():
        print(split,name,entry['n'],{k:{a:sum(c)/len(c) for a,c in detail['counts'].items()}
                                    for k,detail in entry.items() if k!='n'},flush=True)
    if publish:
        report['ledger']=ledger('provenance-'+split,rows)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    args=p.parse_args()
    hashes=json.loads((OUT/'frozen.json').read_text())
    assert hashes['plan']==PLAN and hashes['fits']==sha((OUT/'fit.json').read_bytes())
    both = {}
    for split in SPLITS:
        raw=(OUT/(split+'.json')).read_bytes()
        assert sha(raw)==hashes[split]
        both[split]=json.loads(raw)
    results={s:score(s,both[s],args.publish) for s in SPLITS}
    path = ROOT if args.publish else OUT
    (path/'provenance.json').write_text(json.dumps(dict(hashes=hashes,seeds=SEEDS,results=results),indent=2)+'\n')
