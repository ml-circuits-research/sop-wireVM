"""Grade only after both complete prediction files are sealed."""
from collections import Counter
from itertools import groupby
import json

from earned import HERE, OUT, SOURCE, files, key, sha
from observations import samples
from experiments.e37_planning.export import publish


def references(split):
    for _,name,group in files((split,)):
        if name!='schema.json':
            for d in group:
                for r in samples(d):
                    target = {f:set() for f in r['requested']}
                    for k,values in r['answer']:
                        if k in target:
                            target[k].update(values)
                    yield key(r), {k:next(iter(v)) if len(v)==1 else None for k,v in target.items()}


def score(split, rows):
    ref = json.loads((SOURCE/'integration-results.json').read_bytes())[split]
    truth = dict(references(split))
    by = Counter()
    full = Counter()
    diagnostics = Counter()
    interventions = Counter()
    ledger = []
    for uid,steps in groupby(rows, key=lambda r:r['dialogue']):
        sequence = list(steps)
        end = sequence[-1]
        assert all(r['match'] for r in sequence[:-1])
        full.update(dialogues=1,complete=int(end['match']),
                    wrong=int(end['proposed'] and not end['match']),
                    wrong_transaction=int(end['transaction'] and not end['match']))
        trigger = next((r for r in sequence if r['delivered']),None)
        active = next((r for r in sequence if r['selected']),None)
        if end['proposed'] and not end['match']:
            by[('transaction' if end['transaction'] else 'read')+
               ('_call_due' if end['due'] else '_no_call_due')]+=1
        for prefix,selected in [('delivered',trigger),('activity',active)]:
            if end['match'] and not selected:
                interventions[prefix+'_kept']+=1
            if not selected:
                continue
            interventions[prefix+'_intercepts']+=1
            if selected['match']:
                interventions[prefix+'_stopped_correct_call']+=1
            elif not selected['due']:
                interventions[prefix+'_unknown_continuation']+=1
            else:
                interventions[prefix+'_replaced_error_with_omission']+=1
            if not end['match'] and end['transaction'] and not end['due']:
                interventions[prefix+'_directly_prevented' if selected is end else prefix+'_lost_earlier']+=1
            if prefix=='delivered':
                q = truth[key(selected)]
                outcome = 'unsolicited' if not q else 'correct' if q==selected['delivered'] else 'wrong'
                interventions['replacement_'+outcome]+=1
        for row in sequence:
            if row['proposed'] and row['after']:
                assert key(row) in truth
            goal = truth.get(key(row),{})
            if row is end and not row['match'] and row['transaction'] and not row['due']:
                diagnostics.update(total=1,has_earned_result=int(row['after']),
                                   recorded_request_with_earned_result=int(row['after'] and bool(goal)),
                                   active=int(bool(row['selected'])),delivered=int(bool(row['delivered'])),
                                   any_prior_result=int(any(r['after'] for r in sequence)))
            if row['proposed']:
                ledger.append([uid,row['turn'],int(row['transaction']),int(row['due']),
                               int(row['match']),int(end['match']),int(row['after']),
                               int(bool(goal)) if row['after'] else -1, ' '.join(row['selected']),
                               int(bool(row['delivered'])),int(row is trigger),int(row is active),
                               int(bool(goal) and goal==row['delivered'])])
    assert dict(by)==ref['overlap']['combined_errors_by_timing']
    for local,old in [('complete','hidden'),('wrong','hidden_wrong'),('wrong_transaction','hidden_tx')]:
        assert full[local]==ref[old]['totals'][-1]
    headers = 'dialogue turn transaction due correct complete result requested selected delivered first_delivery first_activity exact_reply'.split()
    digest = publish('toolVSS/request-on-path-'+split+'-v1', headers, ledger)
    return dict(baseline=full,wrong_by_type=by,premature=diagnostics,interventions=interventions,
                ledger=dict(n=len(ledger),manifest=digest))


if __name__=='__main__':
    book = json.loads((HERE/'frozen.json').read_bytes())
    assert book['plan']==sha((HERE/'protocol.md').read_bytes())
    assert book['integration']==sha((SOURCE/'integration-frozen.json').read_bytes())
    cases = {}
    for split in ('dev','test'):
        raw = (OUT/(split+'.json')).read_bytes()
        assert sha(raw)==book[split]
        cases[split] = json.loads(raw)
    results = {s:score(s,rows) for s,rows in cases.items()}
    print(results)
    (HERE/'results.json').write_text(json.dumps(results,indent=2)+'\n')
