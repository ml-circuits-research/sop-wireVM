"""Paired, fixed-sample DEV comparison. Only pre-existing traces and offline proof checks."""
from pathlib import Path
from collections import Counter,defaultdict
import json,os,sys
from sample import digest

DIR=Path(os.environ['R'])/'api'/'compact'
PUB=Path(__file__).parent/'results'
def load(p):return json.loads(p.read_text())
def key(row):return (row['source'],row['session'],row['turn'])
def manifest():
    meta=load(PUB/'panel.json')
    groups=load(DIR/'groups.json')
    assert meta==load(DIR/'manifest.json') and meta['sha256']==digest(groups)
    assert [g['uid'] for g in groups]==meta['ids']
    assert sum(map(lambda g:len(g['turns']),groups))==meta['turns']
    assert all(t['split']==meta['split']=='dev' for g in groups for t in g['turns'])
    return groups,meta

def records(name,short=False,partial=False):
    groups,meta=manifest()
    if short:
        index=load(PUB/'short.json')
        assert index['parent']==meta['sha256'] and index==load(DIR/'short.json')
        groups=[g for g in groups if g['uid'] in index['ids']]
        assert digest(groups)==index['sha256']
    assert not (short and partial)
    proof=load(DIR/(name+('-short' if short else '-partial' if partial else '')+'-proof.json'))
    if partial:
        groups=[g for g in groups if g['uid'] in proof]
    assert set(proof)=={g['uid'] for g in groups}
    rows={}
    machine=set()
    for g in groups:
        uid=g['uid']
        f=load(DIR/name/(uid+'.json'))
        assert (f['uid'],f['panel'],f['name']+'-'+f['mode'])==(uid,meta['sha256'],name)
        machine.add((f['menu'],f['model'],f['engine'],f.get('weights')))
        history=False
        for i,(r,t,p) in enumerate(zip(f['rows'],g['turns'],proof[uid],strict=True)):
            assert key(r)==key(t) and all(r[k]==t[k] for k in ('text','domain','family'))
            assert (uid,i) not in rows
            rows[uid,i]=dict(r,proof=p['strict'],v2content=p['content'],prior=history)
            if name not in ('toolVSS-state','wireVSS-state'):
                assert len(r['trace'])==r['usage']['requests']<=13
                assert r['usage']['usd'] is not None
            history|=not r['error']
    assert len(machine)==1 and len(rows)==sum(len(g['turns']) for g in groups)
    menu,model,engine,weights=machine.pop()
    if name in ('toolVSS-state','wireVSS-state'):
        with (DIR.parent.parent/(model+'-own.jsonl')).open() as f:
            reference={key(x):x for x in map(json.loads,f)}
        assert len(reference)==20604
        for r in rows.values():
            z=reference[key(r)]
            assert all(r[k]==z[k] for k in ('text','calls','ok','response','content'))
    return rows,dict(menu=menu,model=model,engine=engine,weights=weights)

def scores(rows,other):
    by=Counter()
    for k,r in rows.items():
        a,b=r['ok'],other[k]['ok']
        by['both' if a and b else 'api_only' if a else 'wire_only' if b else 'neither']+=1
    return {k:by[k] for k in ('both','api_only','wire_only','neither')}

def report(rows,wire):
    def stats(x):
        z=list(x.values())
        return dict(n=len(z),strict=sum(r['ok'] for r in z),content=sum(r['content'] for r in z),
          proof=sum(r['proof'] for r in z),proof_flips=sum(r['ok']!=r['proof'] for r in z),
          rejected=sum(bool(r['error']) for r in z),different_at_entry=sum(not r['sameIn'] for r in z),
          **(scores(x,wire) if wire else {}))
    root=stats(rows)
    for field in ('domain','family','source'):
        root[field]={x:stats({k:r for k,r in rows.items() if r[field]==x}) for x in sorted({r[field] for r in rows.values()})}
    sessions=defaultdict(list)
    for (uid,i),r in rows.items():sessions[uid].append(r['ok'])
    root['complete_sessions']=sum(map(all,sessions.values()))
    root['first_turn']=stats({k:r for k,r in rows.items() if k[1]==0})
    root['unchanged_entry_projection']=stats({k:r for k,r in rows.items() if r['sameIn']})
    root['changed_entry_projection']=stats({k:r for k,r in rows.items() if not r['sameIn']})
    if wire:
        root['both_fail_entry']=Counter(
          ('wire_changed' if not wire[k]['sameIn'] else 'wire_same')+
          ('_api_changed' if not r['sameIn'] else '_api_same')
          for k,r in rows.items() if not r['ok'] and not wire[k]['ok'])
    if wire and all(x['usage'] is not None for x in rows.values()):
        z=list(rows.values())
        price=sum(x['usage']['usd'] for x in z)
        root['execution']=dict(calls=sum(x['usage']['requests'] for x in z),
          usd=round(price,6),usd_per_turn=round(price/len(z),6),
          failed_step=sum(any(s['error'] for s in x['trace']) for x in z),
          repaired=sum(x['repaired'] for x in z),repaired_correct=sum(x['repaired'] and x['ok'] for x in z),
          reasons=Counter(x['error'] for x in z if x['error']))
    return root

def compare(hist,orig):
    without=[k for k in hist if not hist[k]['prior']]
    for k in without:
        assert not orig[k]['prior']
        assert all(orig[k][f]==hist[k][f] for f in ('ok','error','trace','expected','response'))
    changed=[k for k in hist if hist[k]['prior']]
    out=dict(eligible=len(changed),eligible_with=sum(hist[k]['ok'] for k in changed),
        eligible_without=sum(orig[k]['ok'] for k in changed),
        wins=sum(r['ok'] and not orig[k]['ok'] for k,r in hist.items()),
        losses=sum(not r['ok'] and orig[k]['ok'] for k,r in hist.items()),
        additional_usd=round(sum(hist[k]['usage']['usd'] for k in changed),6))
    return out

def main(history):
    data={}
    info={}
    reportable={}
    for a in ['wireVSS-state','luna-state','haiku-state']+(['luna-history','haiku-history'] if history else []):
        rows,spec=records(a)
        data[a]=rows
        info[a]=spec
        wire=data['wireVSS-state'] if a!='wireVSS-state' else None
        result=report(rows,wire)
        if a.endswith('history'):result['history']=compare(rows,data[a.replace('history','state')])
        reportable[a]=result
        print(a,result['strict'],result['n'],result['proof_flips'],result['complete_sessions'],result.get('history',''))
    assert len({v['menu'] for v in info.values()})==len({v['engine'] for v in info.values()})==1
    dest=PUB/('comparison.json' if history else 'state.json')
    dest.write_text(json.dumps(dict(panel=manifest()[1]['sha256'],config=info,results=reportable),indent=2)+'\n')
if __name__=='__main__':main('--state' not in sys.argv)
