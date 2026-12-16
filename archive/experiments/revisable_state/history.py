"""Post-score audit of factual continuity versus changing an initial extraction.

An inherited assignment is a preliminary reading of the current prefix. A previous
call is an actual committed step in the recorded trajectory. They are different.
"""
from collections import Counter, defaultdict
import json
from evidence import HERE, OUT, PLAN, load, sha, source, SPLITS
from prefixes import timeline
from wirevm.tools.discourse import contracts


def inspect(split):
    raw = (OUT/(split+'.json')).read_bytes()
    lock = load(HERE/'frozen.json')
    assert lock['protocol']==PLAN and sha(raw)==lock['held'][split]['sha256']
    selected = {tuple(v['key']):v for v in json.loads(raw)}
    by_call,by_role = defaultdict(Counter),defaultdict(Counter)
    for n,turns in source(split)[1]:
        latest = {}
        for i,(_,seen),_,anchor in timeline(turns):
            if seen:
                for role,value in seen[1].items():
                    latest[seen[0][0],role] = value
            call = turns[i+1][1]
            if not (anchor and call and anchor[0]==call[0][0]):
                continue
            method,args,_ = call
            prior = {k:latest[method[0],k] for k in args if (method[0],k) in latest}
            change = {k for k in prior if args[k]!=prior[k]}
            family = 'changed' if change else 'reused' if prior else 'no_shared_field'
            calls = by_call[family]
            calls['total']+=1
            pick = selected.get((n,i))
            same = bool(pick and tuple(pick['method'])==method)
            calls['method']+=int(same)
            for k,old in prior.items():
                part = by_role['changed' if k in change else 'reused']
                part['total']+=1
                if same:
                    part['right_method']+=1
                    part['reachable']+=int(args[k] in pick['choices'][k])
                    for mode in ('locked','free'):
                        v = pick[mode]['values'].get(k)
                        part[mode+'_correct']+=int(v==args[k])
                        part[mode+'_copied_prior']+=int(v==old)
            if same:
                for mode in ('locked','free'):
                    calls[mode]+=int(pick[mode]['complete'] and pick[mode]['values']==args)
    expected = load(HERE/'results.json')['results'][split]['exact']
    assert sum(v['total'] for v in by_call.values())==expected['n']
    for j,k in enumerate(('locked','free'),1):
        assert sum(v[k] for v in by_call.values())==expected['totals'][j][0]
    return dict(operations=by_call,fields=by_role)


def check_contracts(split):
    schema,ds = source(split)
    methods = {c.name:c for c in contracts(schema)}
    seen = Counter()
    for _,turns in ds:
        for _,call in turns:
            if call:
                method,args,_ = call
                c = methods[method]
                assert args.keys()<=set(c.required+c.optional)
                seen[len(set(c.required)-args.keys())]+=1
    return dict(operations_by_missing_required=dict(seen))


if __name__=='__main__':
    report = {s:inspect(s) for s in SPLITS[1:]}
    report["contract_audit"] = {s:check_contracts(s) for s in SPLITS}
    print(json.dumps(report))
    (HERE/'history.json').write_text(json.dumps(report,indent=2)+'\n')
