"""Replay the published handoff independently from the public CSV modules, without the generation cache."""
from fail_panel import *
import csv,gzip

def validate(observations=False):
    panel='reader-observations' if observations else 'reader-cases'
    rows=list(existing(panel))
    provenance=[r for r in existing('reader-origins') if r['panel']==panel]
    bindings={r['case_id']:r['binding'] for r in provenance}
    assert len(provenance)==len(bindings)
    if bindings:
        assert set(bindings)=={r['case_id'] for r in rows}
        assert set(bindings.values())<={'expansion','logged','representative'}
    readers=['rvss'] if observations else STRATEGIES
    if observations:
        assert not {r['case_id'] for r in rows}.intersection(r['case_id'] for r in existing('reader-cases'))
    ids=defaultdict(list)
    cases=defaultdict(set)
    for r in rows:
        uid=r['case_id']
        assert uid==key([r['source'],r['session'],r['turn'],r['text'],r['calls']])
        ids[uid].append(r)
        cases[r['source'],r['session'],int(r['turn'])].add(uid)
    assert ids and all(sorted(r['reader'] for r in v)==sorted(readers) for v in ids.values())
    result=defaultdict(Counter)
    for episode in episodes(('train',)):
        if not any((r['source'],r['session'],int(r['turn'])) in cases for r in episode):continue
        s=restore(episode[0]['state'])
        for original in episode:
            expected,_=replay(s,original)
            for uid in cases.pop((original['source'],original['session'],int(original['turn'])),set()):
                for r in ids[uid]:
                    assert r['original']==original['text'] and r['calls']==original['calls']
                    for parts,column in [(False,'original_check'),(True,'literal_parts_check')]:
                        observed=outcome(s,original,expected,r['syntax'],parts)
                        assert observed==r[column],(uid,r['reader'],observed,r[column])
                        result[r['reader']][column]+=observed=='ok'
                        if not parts:result[r['reader']]['missing_reading']+=not bool(r['syntax'])
            s=expected
    assert not cases
    if bindings:
        print('Board provenance',Counter(bindings.values()),'passed without changes',
              Counter(bindings[r['case_id']] for r in rows if r['reader']=='rvss' and r['original_check']=='ok'))
    print(len(ids),'cases',len({r['text'] for r in rows}),'messages',dict(result))

if __name__=='__main__':validate('--observations' in sys.argv)
