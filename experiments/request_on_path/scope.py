"""Post-score decomposition by required operations. No change to grading."""
from collections import Counter, defaultdict
from itertools import groupby
import json

from score_risk import ARMS, HEADER, HERE, q, rows_from


def scope(split):
    report = q.load(HERE/'risk-results.json')[split]
    rows = rows_from('request-risk-'+split, report['manifest'], HEADER)
    schema, series = q.source(split)
    operations = {c.name:c.transactional for c in q.contracts(schema)}
    counts = defaultdict(lambda: {a:Counter() for a in ARMS})
    for (uid,turns),(name,group) in zip(series,groupby(rows,key=lambda r:r['dialogue']),strict=True):
        assert uid==name
        path = list(group)
        assert len(turns)==2*len(path)
        required = [None if not call else ('transaction' if operations[call[0]] else 'read')
                    for text,call in turns[1::2]]
        kind = 'transaction' if 'transaction' in required else 'reads' if 'read' in required else 'idle'
        for arm in ARMS:
            for i,(r,target) in enumerate(zip(path,required,strict=True)):
                assert r['turn']==2*i
                code = r['hidden_'+arm]
                assert code>=0
                if code in (1,3):
                    outcome = 'wrong_read' if code==1 else 'wrong_transaction'
                    break
                if code==0 and target:
                    outcome = 'missed_'+target
                    break
                assert code=={None:0,'read':2,'transaction':4}[target]
            else:
                outcome = 'complete'
            counts[kind][arm][outcome]+=1
    for i,arm in enumerate(ARMS):
        total = sum((part[arm] for part in counts.values()),Counter())
        assert total.total()==report['hidden']['n']
        assert total['complete']==report['hidden']['totals'][i]
        assert total['missed_read']+total['missed_transaction']==report['costs'][arm]['counts']['omitted']
    return counts


if __name__=='__main__':
    results = {split:scope(split) for split in ('dev','test')}
    (HERE/'scope.json').write_text(json.dumps(results,indent=2)+'\n')
