"""Recheck identities, direction and predictions against each donor's own disclosures."""
from collections import Counter
import os
import json
from pathlib import Path

from linked_live import make
from streams import sha, key
from replay import project

OUT = Path(os.environ['ND'])
HERE = Path(__file__).parent


def error(goal, guess):
    if not guess:
        return 'empty'
    if goal==guess:
        return 'exact'
    if guess<goal:
        return 'subset'
    return 'extra' if goal<guess else 'different'


def audit(split):
    raw = (OUT/(split+'-ledger.json')).read_bytes()
    assert sha(raw)==json.loads((HERE/'results.json').read_text())[split]['ledger']
    records = json.loads(raw)
    groups = json.loads((OUT/(split+'.json')).read_bytes())
    s, maps, rows = make(split, quote=True)
    obs = {key(r):r['obs'] for r in rows}
    pred = {(tuple(r[:2]),tuple(r[2:4])):set(r[9].split()) for r in records if r[5]=='planner_text'}
    actions = {(tuple(r[:2]),tuple(r[2:4]),r[5],r[6],r[7]):r for r in records}
    assert len(actions)==len(records)==len(pred)*16
    orig, switched = Counter(), Counter()
    donors, services = {}, Counter()
    for g in groups:
        recipient = tuple(g['questions'][0]['key'])
        passed = []
        for i,q in enumerate(g['questions']):
            k = tuple(q['key'])
            assert (i==0)==(k[0]==recipient[0])
            o = obs[k]
            assert o['utterance']==q['text'] and o['service']==g['service']
            t = set(q['target'])
            a, b, c = [{f:r[f] for f in t} for r in g['records']]
            assert (a==b, a==c)==(i==0,i==1)
            guess = pred[recipient,k]
            passed.append(guess==t)
            for other in (1,2):
                for rev in (0,1):
                    for arm in ('learned_text','planner_text'):
                        line = actions[recipient,k,arm,other,rev]
                        assert set(line[9].split())==guess and set(line[8].split())==t
            if not i:
                orig[error(t,guess)]+=1
                continue
            services[g['service']]+=1
            _, own = project(s,maps[g['service']],o['visible'],q['text'])
            donors[k] = error(t,set(own))
            switched['original_correct']+=int(passed[0])
            switched['donor_correct']+=int(passed[1])
            switched['both']+=int(all(passed))
            switched['donor_in_own_context']+=int(set(own)==t)
            switched['lost_in_transfer']+=int(set(own)==t and guess!=t)
            switched['gained_in_transfer']+=int(set(own)!=t and guess==t)
    return dict(original=orig, crossed=switched, unique_donors_in_own_context=Counter(donors.values()),
                recipient_services=services)


if __name__=='__main__':
    checks = {split:audit(split) for split in ('dev','test')}
    print(checks)
    (HERE/'audit.json').write_text(json.dumps(checks,indent=2)+'\n')
