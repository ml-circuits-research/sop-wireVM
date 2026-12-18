"""All single-turn studio-connections dev scenes, with balanced edge identities."""
from collections import Counter
import json,subprocess,sys
from measure import R,OUT,selected,published,read,save,tests,key,digest

def fixtures():
    for _,groups in tests('typed','dev'):
        for rows in groups:
            if rows[0].get('source')=='studio-connections':
                assert len(rows)==1 and rows[0]['example']!='context'
                yield rows[0]

def check(variant,mode,rows):
    if variant=='published':
        spec,trace=published(mode),R/(mode+'-own.jsonl')
    else:
        spec,folder=selected(variant+'-'+mode)
        trace=folder/'development.jsonl'
    original={key(r):r['ok'] for r in read(trace) if r['source']=='studio-connections'}
    assert len(original)==len(rows)==1375
    cmd=['node',str(OUT.parent/'edge-rotation.mjs'),json.dumps(spec)]
    output=subprocess.check_output(cmd,input=b''.join(json.dumps(r).encode()+b'\n' for r in rows))
    counts={}
    for row,line in zip(rows,output.splitlines(),strict=True):
        record=json.loads(line)
        cases=record['trials']
        assert cases[0]['ok']==original[key(row)]
        assert sorted(t['target'] for t in cases)==[0,1,2]
        for name in ('all',record['type']):
            c=counts.setdefault(name,Counter())
            c.update(texts=1,original_ok=int(cases[0]['ok']),named=int(record['named']),
                     unique=int(record['unique']),all_effects=int(all(t['ok'] for t in cases)),
                     follows=int(all(t['pick']==t['target'] for t in cases)),
                     fixed=int(cases[0]['pick']>=0 and len({t['pick'] for t in cases})==1))
            c['original_target_'+str(cases[0]['target']+1)]+=1
            for t in cases:
                c.update(requests=1,effect=int(t['ok']),target=int(t['pick']==t['target']))
                c['pick_'+str(t['pick']+1)]+=1
    print(variant,mode,dict(counts['all']),flush=True)
    return dict(archive=spec['sha256'],trace=digest(trace),counts=counts)

if __name__=='__main__':
    rows=list(fixtures())
    for variant in sys.argv[1:]:
        results={mode:check(variant,mode,rows) for mode in ('toolVSS','wireVSS')}
        save(OUT/(variant+'-edge-rotation.json'),results)
