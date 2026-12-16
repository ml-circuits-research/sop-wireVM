"""Locate the first error of the priced actor in the previously frozen observability audit."""
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path
import json

from score_risk import HERE as RISK, HEADER, rows_from, q
from visibility import FIELDS

HERE = Path(__file__).resolve().parent
VISIBILITY = HERE.parent/'combined_evidence'/'visibility.json'


def audit(split):
    source = q.load(RISK/'risk-results.json')[split]
    previous = q.load(VISIBILITY)[split]
    candidates = rows_from('observable-arguments-'+split,previous['manifest'],FIELDS)
    index = {(a['dialogue'],a['turn']):a for a in candidates}
    tx = {uid for (uid,t),a in index.items() if a['transaction']}
    rows = rows_from('request-risk-'+split,source['manifest'],HEADER)
    counts = defaultdict(lambda:defaultdict(Counter))
    presence = defaultdict(Counter)
    details = defaultdict(Counter)
    coverage = defaultdict(Counter)
    for uid,group in groupby(rows,key=lambda a:a['dialogue']):
        scope = 'transaction' if uid in tx else 'reads'
        series = list(group)
        complete = coverage[scope]
        calls = [index[uid,r['turn']] for r in series if (uid,r['turn']) in index]
        assert calls
        reads = [a for a in calls if not a['transaction']]
        complete['paths']+=1
        for k in FIELDS[2:10]:
            complete[k]+=int(all(a[k] for a in reads))
        for r in series:
            a = index.get((uid,r['turn']))
            predicted = r['hidden_priced']
            assert predicted in (0,1,2)
            if a is None:
                if predicted:
                    counts[scope]['wrong_read']['no_call_due']+=1
                    break
                continue
            if predicted==2:
                assert not a['transaction'] and a['exact']
                continue
            outcome = 'wrong_read' if predicted else ('missed_transaction' if a['transaction'] else 'missed_read')
            level = next((k for k in FIELDS[2:10] if a[k]),'method_absent')
            counts[scope][outcome]['transaction_due' if a['transaction'] else level]+=1
            if not a['transaction']:
                presence[scope][level]+=1
                if level=='same_role':
                    details[scope][a['errors']//8]+=1
            break
        else:
            counts[scope]['complete']['paths']+=1
    for scope,parts in q.load(RISK/'scope.json')[split].items():
        assert {k:sum(v.values()) for k,v in counts[scope].items()}==parts['priced']
    return dict(first=counts,due_reads=presence,role_disagreement=details,all_reads_upper_bound=coverage)


if __name__=='__main__':
    result = {split:audit(split) for split in ('dev','test')}
    (HERE/'barrier.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['test']['first'])
    print(result['test']['all_reads_upper_bound'])
    print(result['test']['role_disagreement'])
