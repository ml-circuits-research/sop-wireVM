"""Post-score check. Revert additions in each single public domain and recount entire paths."""
from collections import Counter,defaultdict
import json
import numpy as np
from score_contract import HERE,HEAD,ARMS,load,rows_from,load_base,matrices,source,contracts,SIGNALS,OUTCOMES


def concentration(split):
    report = load(HERE/'results.json')[split]
    changes = rows_from('contract-grounding-'+split,report['manifest'],HEAD)
    base = load_base(split)
    ready,exact = matrices(base,changes)
    schema = source(split)[0]
    labels = sorted({(c.service,k) for c in contracts(schema) for k in c.required+c.optional})
    pos = {(r['dialogue'],r['turn']):j for j,r in enumerate(base)}
    uid,ix = np.unique([r['dialogue'] for r in base],return_inverse=True)
    agree = np.where(np.array([r['call'] for r in base])[:,None],exact,~ready)
    def passed(good):
        out = np.ones(len(uid),bool)
        np.logical_and.at(out,ix,good)
        return int(out.sum())
    result = {}
    for arm in (1,2):
        groups = defaultdict(set)
        stats = defaultdict(Counter)
        for r in changes:
            if r['arm']==arm:
                service,k = labels[r['role']]
                group = service.rsplit('_',1)[0]
                groups[group].add(pos[r['dialogue'],r['turn']])
                stats[group]['additions'] += 1
                stats[group]['correct'] += int(r['outcome']==4)
        assert passed(agree[:,arm])==report['complete']['totals'][arm]
        for name,affected in groups.items():
            changed = agree[:,arm].copy()
            where = list(affected)
            changed[where] = agree[where,0]
            stats[name]['paths_if_disabled'] = passed(changed)
        result[ARMS[arm]] = stats
    roles = defaultdict(Counter)
    for r in changes:
        if r['arm']==1 and r['outcome'] in (2,3) and SIGNALS[r['signal']]=='boolean':
            roles[labels[r['role']][1]][OUTCOMES[r['outcome']]] += 1
    result['boolean_disagreements_on_correct_method'] = roles
    return result


if __name__=='__main__':
    result = {s:concentration(s) for s in ('dev','test')}
    (HERE/'concentration.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    for split,arms in result.items():
        for name in ARMS[1:3]:
            counts = arms[name]
            print(split,name,sorted([(c['paths_if_disabled'],k,c['correct'],c['additions']) for k,c in counts.items()]))
