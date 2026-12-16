"""Post-score diagnosis of the simulated interaction, including newly reached later failures."""
from collections import Counter,defaultdict
import json
from simulation import HERE,DATA,ARMS,HEAD,nominations,source,load,sha
from frame_score import rows_from


def cause(turns,preds,gaps,row,a):
    at = row[a+'_turn']
    assert at>=0
    role,menu = gaps[at]
    name,args = preds[at//2]
    future = next((r for _,r in turns[at+1::2] if r),None)
    now = turns[at+1][1]
    if not row[a+'_answered']:
        if not future:
            return 'no_next_goal'
        if name[0]!=future[0][0]:
            return 'different_service'
        if role not in future[1]:
            return 'role_not_requested'
        assert a=='choice' and future[1][role] not in {o['value'] for o in menu['options']}
        return 'unavailable_option'
    if not now:
        return 'premature'
    if now[0]!=name:
        return 'different_method'
    actual = args|{role:now[1][role]}
    if actual==now[1]:
        assert row[a+'_productive']
        return 'exact'
    assert not row[a+'_productive']
    if actual.keys()==now[1].keys():
        return 'other_value'
    if any(actual[k]!=now[1][k] for k in actual.keys() & now[1].keys()):
        return 'other_value_and_keys'
    return 'other_keys'


def inspect(split):
    prior = load(HERE/'results.json')[split]
    rows = rows_from('one-clarification-'+split,prior['manifest'],HEAD)
    schema,series = source(split)
    turns = dict(series)
    defaults = {(s['service_name'],c['name']):{k:v for k,v in c['optional_slots'].items() if v!='dontcare'}
                for s in schema for c in s['intents']}
    data = (DATA/(split+'.json')).read_bytes()
    assert sha(data)==load(HERE/'frozen.json')[split]['sha256']
    results = {a:defaultdict(Counter) for a in ARMS[1:]}
    for (n,preds),(uid,questions),row in zip(nominations(split),json.loads(data),rows,strict=True):
        assert n==uid==row['dialogue']
        gaps = {t:(k,q) for t,k,q in questions}
        for a,report in results.items():
            if not row[a+'_offered']:
                continue
            reason = cause(turns[n],preds,gaps,row,a)
            if reason in ('other_keys','other_value_and_keys','other_value'):
                i = row[a+'_turn']
                method,args = preds[i//2]
                expected = turns[n][i+1][1][1]
                role,_ = gaps[i]
                actual = args|{role:expected[role]}
                same = (defaults[method]|actual)==(defaults[method]|expected)
                report['argument_mismatch']['defaults_only' if same else 'other'] += 1
            group = 'input' if a=='form' else 'public' if row[a+'_public'] else 'observed'
            report[group][reason] += 1
            report['all'][reason] += 1
            if row[a+'_wrong'] and not row['silence_wrong']:
                report['extra_wrong']['later' if reason=='exact' else 'immediate'] += 1
            if row[a+'_strict'] and not row['silence_strict']:
                report['gains'][group] += 1
            if row['silence_strict'] and not row[a+'_strict']:
                report['losses'][group] += 1
    for j,a in enumerate(ARMS[1:],1):
        r = results[a]
        assert sum(r['all'].values())==prior['counts']['offered'][j]
        assert r['all']['exact']==prior['counts']['productive'][j]
        assert sum(r['extra_wrong'].values())==prior['wrong']['gained'][j]
    return results


if __name__=='__main__':
    output = {s:inspect(s) for s in ('dev','test')}
    print(json.dumps(output['test']))
    (HERE/'reasons.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
