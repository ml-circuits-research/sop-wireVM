"""Post-score decomposition of where selected interruptions transfer. No changes to decisions."""
from collections import Counter,defaultdict
import json
from effect_score import q,HERE,HEAD,prior,rows_from,effects
from reasons import cause


def inspect(split):
    result = q.load(HERE/'results.json')[split]
    _,base = prior(split)
    rows = {r['dialogue']:r for r in rows_from('ask-or-wait-'+split,result['manifest'],HEAD)}
    seen = {s['service_name'] for s in q.source('train')[0]}
    schema,series = q.source(split)
    turns = dict(series)
    defaults = {(s['service_name'],c['name']):{k:v for k,v in c['optional_slots'].items() if v!='dontcare'}
                for s in schema for c in s['intents']}
    blob = (q.DATA/(split+'.json')).read_bytes()
    assert q.sha(blob)==q.load(q.HERE/'frozen.json')[split]['sha256']
    report = defaultdict(Counter)
    failed = Counter()
    for (n,preds),(uid,questions),r in zip(q.nominations(split),json.loads(blob),base,strict=True):
        assert n==uid==r['dialogue']
        if n not in rows:
            continue
        row = rows[n]
        t = row['turn']
        method,args = preds[t//2]
        service = method[0]
        gaps = {u:(k,m) for u,k,m in questions}
        key = gaps[t][0]
        source = 'public' if row['public'] else 'language'
        history = effects(row,'history')
        reason = cause(turns[n],preds,gaps,r,'choice')
        if history.ask:
            if reason.startswith('other_'):
                target = turns[n][t+1][1][1]
                actual = args|{key:target[key]}
                if (defaults[method]|actual)==(defaults[method]|target):
                    reason = 'declared_default_only'
            failed[reason] += 1
        for group in ['all',source,'seen_service' if service in seen else 'new_service',
                      'domain_'+service.rsplit('_',1)[0]]:
            totals = report[group]
            totals.update(opportunities=1,possible=r['choice_productive'],possible_gains=r['choice_strict'])
            if history.ask:
                extra = r['choice_wrong']-r['silence_wrong']
                totals.update(selected=1,predicted=history.productive,correct=r['choice_productive'],
                              gained=r['choice_strict']-r['silence_strict'],
                              later_errors=extra*r['choice_productive'],extra_errors=extra)
    totals = report['all']
    assert totals['correct']==result['counts']['productive'][-1]
    assert totals['gained']==result['strict']['totals'][-1]-result['strict']['totals'][0]
    assert totals['extra_errors']==result['wrong']['totals'][-1]-result['wrong']['totals'][0]
    for v in report.values():
        if v['selected']:
            v['predicted'] = round(v['predicted'],3)
    return dict(groups=report,selected=failed)


if __name__=='__main__':
    output = {s:inspect(s) for s in ('dev','test')}
    for s,r in output.items():
        print(s,r['selected'])
        for k,v in r['groups'].items():
            if not k.startswith('domain_') or v['gained']>=3:
                print(k,dict(v))
    (HERE/'transfer.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
