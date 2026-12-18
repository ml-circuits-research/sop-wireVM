"""A diagnostic of evidence use. Not an independent test or training source."""
from collections import defaultdict,Counter
from itertools import combinations
from pathlib import Path
import json,sys,subprocess
from measure import R,OUT,BASE,published,selected,save,read,tests,key

def fixtures():
    by_field=defaultdict(dict)
    trace={key(r):r for r in read(R/'wireVSS-own.jsonl')}
    for _,groups in tests('typed','dev'):
        for g in groups:
            for row in g:
                if row['source']!='talk-profile' or row.get('example')=='context':continue
                # Only the replayed reference calls and reader output determine eligibility.
                calls=trace[key(row)]['gold_calls']
                first=calls[0]
                args=first['args']
                if first['type']=='tool.frame-lookup' and len(calls)==2 and args['field'] in trace[key(row)]['refs']:
                    part='query'
                elif first['type']=='tool.frame-set' and len(calls)==1 and args['act']=='act.write':
                    part='write'
                else:continue
                k=args['subject'],args['field']
                by_field[k].setdefault(part,dict(text=row['text'],syntax=row['syntax'],calls=calls))
    complete=[dict(subject=s,field=f,**v) for (s,f),v in sorted(by_field.items()) if len(v)==2]
    pairs=[dict(a=a,b=b) for a,b in combinations(complete,2) if a['subject']==b['subject']]
    assert pairs
    target=R/'marker-pairs.json'
    save(target,pairs)
    return target

def check(trial,path):
    body=subprocess.check_output(['node',str(OUT.parent/'marker-pairs.mjs'),str(BASE),json.dumps(trial),str(path)])
    records=json.loads(body)
    data=Counter()
    for r in records:
        for outcomes in r['results']:
            data['ordered_pairs']+=1
            for i,k in enumerate(('markers','ablated')):
                data[k+'_both_fields']+=int(all(a[i]['field'] for a in outcomes))
                data[k+'_both_effects']+=int(all(a[i]['ok'] for a in outcomes))
            for a,b in outcomes:
                data['queries']+=1
                data['helps']+=int(a['ok'] and not b['ok'])
                data['hurts']+=int(b['ok'] and not a['ok'])
    return dict(archive=trial['sha256'],counts=data,
                questions=sorted({q for r in records for q in r['queries']}))

if __name__=='__main__':
    path=fixtures()
    for variant in sys.argv[1:]:
        results={}
        for mode in ('toolVSS','wireVSS'):
            trial=published(mode) if variant=='published' else selected(variant+'-'+mode)[0]
            results[mode]=check(trial,path)
            print(variant,mode,results[mode]['counts'],flush=True)
        save(OUT/(variant+'-marker-pairs.json'),results)
