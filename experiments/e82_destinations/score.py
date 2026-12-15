"""Freeze the observation before reading targets. Score complete requests with grouped uncertainty."""
import collections,json
import numpy as np
from observations import HERE,load
from train import SEED,BRANCHES,infer,checked
from wirevm.tools.destinations import compatible,resolve
from experiments.e37_planning.export import publish


def reference(r):
    target=set(r['requested'])
    values=collections.defaultdict(set)
    for k,vs in r['answer']:
        if k in target:
            values[k].update(vs)
    if set(values)==target and all(len(vs)==1 for vs in values.values()):
        return {k:next(iter(vs)) for k,vs in values.items()}


def interval(pairs):
    counts=np.array(list(pairs.values()),dtype=np.int32)
    rng=np.random.default_rng(SEED)
    reps=[]
    for _ in range(100):
        outcomes=counts[rng.integers(len(counts),size=(100,len(counts)))].sum(1)
        reps.extend(outcomes[:,1]/outcomes[:,0])
    return [float(counts[:,1].sum()/counts[:,0].sum()),*np.quantile(reps,[.025,.975]).tolist()]


def main():
    data=load('test')
    seen=set(load('train')['schema'])
    syntax=checked()
    predictions={}
    for arm in BRANCHES:
        y,literal=infer(arm,data,syntax)
        predictions[arm]=y
        if 'literal' in predictions:
            assert np.array_equal(literal,predictions['literal'])
        predictions['literal']=literal
    # All models have finished inference before any held-out scoring.
    counts=collections.Counter()
    stats={arm:collections.Counter() for arm in [*predictions,'supplied']}
    ledger=[]
    paired=collections.defaultdict(lambda:[0,0])
    for i,r in enumerate(data['rows']):
        o=r['obs']
        name=o['service']
        schema=data['schema'][name]
        goal=set(r['requested'])
        unseen=name not in seen
        multi=len(goal)>1
        answer=reference(r)
        labeled=bool(goal) and answer is not None
        rows=compatible(o['rows'],o['visible'],schema)
        known=resolve(rows,goal)
        if goal:
            assert known==resolve(compatible(o['rows'][::-1],o['visible'],schema),goal)
            hidden=[{k:v for k,v in row.items() if k not in goal} for row in o['rows']]
            assert not resolve(compatible(hidden,o['visible'],schema),goal)
        counts.update(dict(turns=1,requests=int(bool(goal)),empty=int(not goal),multi=int(multi),
                      unseen_requests=int(unseen and bool(goal)),outside_service=int(r['outside']>0),
                      unread=int(not syntax.get(o['utterance'])),labeled=int(labeled),
                      labeled_multi=int(labeled and multi),fully_grounded=int(bool(goal) and set(known)==goal),
                      no_matching_rows=int(bool(goal) and not rows),several_rows=int(bool(goal) and len(rows)>1)))
        outputs={}
        for arm,metrics in stats.items():
            proposed=goal if arm=='supplied' else {k for k,want in zip(schema,predictions[arm][i]) if want}
            observed=resolve(rows,proposed)
            correct=int(proposed==goal)
            success=int(labeled and correct and observed==answer)
            outputs[arm]=correct
            metrics.update(dict(all_exact=correct,request_exact=int(bool(goal))*correct,
                           multiple_exact=int(multi)*correct,empty_false=int(not goal and bool(proposed)),
                           unseen_exact=int(unseen and bool(goal))*correct,executed_exact=success,
                           executed_multi_exact=success*int(multi),
                           wrong_value_despite_correct_goals=int(labeled and correct and
                                 any(v!=answer[k] for k,v in observed.items()))))
            ledger.append((r['dialogue'],r['turn'],arm,int(unseen),len(goal),len(proposed),correct,len(rows),
                           len(observed),int(labeled),success))
        if goal:
            pair=paired[r['dialogue']]
            pair[0]+=1
            pair[1]+=outputs['bound']-outputs['independent']
    report=dict(counts=counts,arms=stats,paired_bound_minus_independent=interval(paired),
                request_dialogues=len(paired))
    report['manifest']=publish('toolVSS/destinations-v1',
            ['dialogue','turn','branch','unseen_service','targets','predicted','exact','matching_rows',
             'resolved_fields','reference_available','grounded_exact'],ledger)
    (HERE/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    main()
