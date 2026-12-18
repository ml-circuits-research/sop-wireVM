"""Single-wire decisions. Only compare whole sessions on the identical development panel."""
from collections import Counter
import argparse
import json
from results import PUB,records,report,manifest
from sample import digest

LOCAL=('wireVSS-state','toolVSS-state')
REMOTE=('sol-receipt','terra-receipt','opus-receipt','sonnet-receipt','luna-receipt','haiku-receipt')

def run(partial=()):
    groups,meta=manifest()
    arms=(*LOCAL,*REMOTE)
    assert set(partial)<=set(REMOTE)
    runs={name:records(name,partial=name in partial) for name in arms}
    assert len({spec['menu'] for _,spec in runs.values()})==1
    keys=set.intersection(*(set(rows) for rows,_ in runs.values()))
    common=[g for g in groups if (g['uid'],0) in keys]
    assert keys=={(g['uid'],i) for g in common for i in range(len(g['turns']))}
    assert keys and (partial or len(keys)==meta['turns'])
    domains=Counter(r['domain'] for g in common for r in g['turns'])
    result={'split':'dev','parent':meta['sha256'],'panel':digest(common),'domains':domains,
        'n':len(keys),'sessions':len(common),'partial':sorted(partial),'results':{}}
    if partial:result['ids']=[g['uid'] for g in common]
    ref={key:r for key,r in runs[LOCAL[0]][0].items() if key in keys}
    for name,(rows,version) in runs.items():
        paired={k:rows[k] for k in ref}
        assert all(all(r[k]==ref[key][k] for k in ('text','domain','family','target')) for key,r in paired.items())
        data=report(paired,None if name==LOCAL[0] else ref)
        data['version']=version
        data['available_turns']=len(rows)
        if name in REMOTE:
            first=[r['trace'][0] for r in paired.values()]
            failures=Counter(t['error'] for row in paired.values() for t in row['trace'] if t['error'])
            data['all_refusals']=failures
            data['turns_with_refusal']=Counter(error for row in paired.values()
                for error in sorted({t['error'] for t in row['trace'] if t['error']}))
            data['first_step']=dict(rejected=sum(bool(t['error']) for t in first),
                errors=Counter(t['error'] for t in first if t['error']),
                stop=sum(t['raw'].strip()=='STOP' for t in first),
                exact=sum(t['call']==r['target'][0] for t,r in zip(first,paired.values(),strict=True)))
        result['results'][name]=data
    # Denominators below can differ. The comparison table always uses only the intersection.
    result['coverage']={}
    for name,(rows,version) in runs.items():
        observed=report(rows,None if name==LOCAL[0] else runs[LOCAL[0]][0])
        result['coverage'][name]=dict(
            version=version,turns=len(rows),sessions=len({k[0] for k in rows}),
            missing=meta['turns']-len(rows),missing_sessions=[g['uid'] for g in groups if (g['uid'],0) not in rows],
            **{k:v for k,v in observed.items() if k not in ('source','family')})
    return result

def table(d):
    draws,dialogs=d['domains']['draw'],d['domains']['dialog']
    others=d['n']-draws-dialogs
    lines=[f"| Model | Rezolvate din {d['n']} | Desen din {draws} | Dialog din {dialogs} | Rest din {others} | Sesiuni integrale din {d['sessions']} | USD estimat |",
           '|---|---:|---:|---:|---:|---:|---:|']
    for row in sorted(d['results'].values(),key=lambda r:-r['strict']):
        a,b=(row['domain'][x]['strict'] for x in ['draw','dialog'])
        n=row['strict']
        price=f"{row['execution']['usd']:.2f}" if 'execution' in row else 'local'
        lines.append(f"| {row['version']['model']} | {n} ({100*n/d['n']:.1f}%) | {a} | {b} | {n-a-b} | {row['complete_sessions']} | {price} |")
    return '\n'.join(lines)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--partial',nargs='+',choices=REMOTE,default=[])
    data=run(p.parse_args().partial)
    stem='paired-partial' if data['partial'] else 'paired'
    (PUB/(stem+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    print(table(data))
