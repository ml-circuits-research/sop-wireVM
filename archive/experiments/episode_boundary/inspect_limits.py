"""Offline counterfactuals only. The reference method is supplied for this audit."""
import argparse
from multiprocessing import get_context
import json
import torch
import freeze_boundary as f
from boundary_rows import norm,load,HEADER,rows_from,previous
from wirevm.tools.discourse import contracts
from experiments.e37_planning.export import publish

HEAD = ('dialogue','turn','correct_if_routed','present','earlier','literal','default','enumerated',
        'union','other_role','count_missing')


def inspect(item):
    name,rows = item
    history = []
    prior_values = set()
    records = []
    for j,(text,obs) in enumerate(f.ds[name]):
        if obs:
            c = methods[obs[0]]
            row = rows[(j-1)//2]
            local = movements[name,j-1]>=2
            p = f.machine.bind(history,c)
            extra = f.policy.dialogue.sources.fill(history,p) if local else {}
            args = p.values | {k:v.value for k,v in extra.items()}
            calendar,_,stable = f.evidence.read(history,c,args)
            args.update({k:v.value for k,v in (calendar|stable).items()})
            if row.get('method')==list(c.name):
                assert args==previous(row)[1]
            available = {k:{a.value for a in cells if a.value is not None} for k,cells in p.grid.items()}
            for k,v in args.items():
                available[k].add(v)
            missing = [(k,v) for k,v in obs[1].items() if v not in available[k]]
            texts = [norm(t) for t,_,_ in history]
            all_values = set().union(*available.values())
            overlaps = []
            for k,v in missing:
                earlier = v in prior_values
                literal = any(norm(v) in text_ for text_ in texts)
                default = defaults[c.name].get(k)==v and v!='dontcare'
                enum = v in categories[c.service,k]
                overlaps.append([earlier,literal,default,enum,earlier or literal or default or enum,
                                 v in all_values])
            record = [name,j-1,int(args==obs[1]),int(not missing)]
            record += [int(bool(missing) and all(o[i] for o in overlaps)) for i in range(6)]
            records.append(record+[len(missing)])
            for result in (obs[1],*obs[2]):
                prior_values.update(result.values())
        history.append((text,f.syntax[text],obs))
    return records


def run(split,steps):
    global methods,defaults,categories,movements
    f.init(split)
    schema = f.source(split)[0]
    methods = {c.name:c for c in contracts(schema)}
    defaults = {(s['service_name'],m['name']):m['optional_slots'] for s in schema for m in s['intents']}
    categories = {(s['service_name'],r['name']):set(r['possible_values']) if r['is_categorical'] else set()
                  for s in schema for r in s['slots']}
    movements = {(r['dialogue'],r['turn']):r['goal'] for r in steps}
    with get_context('fork').Pool(12) as pool:
        records = [r for block in pool.imap(inspect,f.raw(split),chunksize=8) for r in block]
    return [dict(zip(HEAD,r,strict=True)) for r in records]


def measure(steps,checks):
    by_id = {(c['dialogue'],c['turn']):c for c in checks}
    operations = {}
    outcomes = {}
    failing = set()
    for row in steps:
        n = row['dialogue']
        call = row['call']==1
        good = row['full_exact'] if call else not row['full_ready']
        variants = dict(current=good)
        if call:
            c = by_id.pop((n,row['turn']))
            ready = c['present']
            correct = c['correct_if_routed']
            right = row['full_right']
            assert not correct or ready
            if right:
                assert correct==row['full_exact']
            scope = 'entry' if row['first'] else 'switch' if row['goal']==1 else 'local'
            for group in ['all',scope]+(['first_failure_'+scope] if not good and n not in failing else []):
                operations.setdefault(group,[]).append(dict(n=1,exact=row['full_exact'],nominated=right,
                    available_and_nominated=ready*right,**{k:c[k] for k in HEAD[2:]}))
            variants.update(method=correct,choice=right*ready,arguments=right,method_and_choice=ready)
        else:
            variants.update(dict.fromkeys(('method','choice','arguments','method_and_choice'),good))
        for group in ('all','entry','switch','local'):
            for k,success in variants.items():
                pass_ = success if call and group in ('all',scope) else good
                if not pass_:
                    outcomes.setdefault(group,{}).setdefault(k,set()).add(n)
        if not good:
            failing.add(n)
    assert not by_id
    count = len({r['dialogue'] for r in steps})
    return dict(paths={g:{k:count-len(x) for k,x in v.items()} for g,v in outcomes.items()},
                operations={g:{k:sum(r[k] for r in entries) for k in entries[0]} for g,entries in operations.items()})


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    torch.set_num_threads(1)
    out = f.HERE/'limits.json'
    report = dict(protocol=f.sha((f.HERE/'limits.md').read_bytes()))
    for split in ('dev','test'):
        old = load(f.HERE/'results.json')[split]
        steps = rows_from('episode-boundary-'+split,old['manifest'],HEADER)
        label = 'episode-options-'+split
        if verify:
            digest = load(out)[split]['manifest']
            checks = rows_from(label,digest,HEAD)
        else:
            checks = run(split,steps)
        result = measure(steps,checks)
        assert result['paths']['all']['current']==old['complete']['totals'][0]
        assert result['operations']['first_failure_switch']['n']==old['failure_switch']['totals'][0]
        if not verify:
            digest = publish('toolVSS/'+label+'-v1',HEAD,[tuple(c[k] for k in HEAD) for c in checks])
            assert checks==rows_from(label,digest,HEAD)
        result['manifest'] = digest
        report[split] = result
        print(split,result['paths'],result['operations']['first_failure_switch'],flush=True)
    if verify:
        assert report==load(out)
    else:
        out.write_text(json.dumps(report,indent=2)+'\n')
