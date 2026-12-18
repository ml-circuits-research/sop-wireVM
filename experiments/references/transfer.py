"""Paired effects on first reference operations, preserving autonomous state and population."""
from collections import Counter,defaultdict
import json,sys
from measure import OUT,R,selected,read,interval,key,save,digest,population_hash

def inputs(stem,split):
    spec,where=selected(stem)
    trace=where/'development.jsonl' if split=='dev' else R/'final-731'/(stem+'-test.jsonl')
    report=json.loads(trace.with_suffix('.json').read_text())
    assert report['archive']==spec['sha256']
    if split=='test':assert digest(trace)==report['trace']
    return trace,report['groups']

def paired_effects(before,after,split):
    a,one=inputs(before,split)
    b,two=inputs(after,split)
    by=defaultdict(Counter)
    clusters=defaultdict(lambda:defaultdict(lambda:[0,0]))
    first=defaultdict(Counter)
    sessions=defaultdict(dict)
    for x,y in zip(read(a,split),read(b,split),strict=True):
        assert key(x)==key(y) and x['domain']==y['domain']
        d=x['domain']
        if d=='paired':continue
        assert x['gold_calls']==y['gold_calls']
        op=x['gold_calls'][0]['type']
        group=key(x)[:2]
        for label in (d,d+'/'+op):
            n=by[label]
            n.update(total=1,base=int(x['ok']),candidate=int(y['ok']),
                     wins=int(y['ok'] and not x['ok']),losses=int(x['ok'] and not y['ok']),
                     refusals_before=int(bool(x['error'])),refusals_after=int(bool(y['error'])))
            delta=clusters[label][group]
            delta[0]+=int(y['ok'])-int(x['ok'])
            delta[1]+=1
        for arm,r in [('before',x),('after',y)]:
            scope='different' if r['altered'] else 'matching'
            c=first[d+'/'+arm+'/'+scope]
            c['total']+=1
            if r['ok']:c['ok']+=1
            elif not r['first']:c['failed_with_same_program']+=1
            else:
                i,reason,which=r['first']
                c[str(i)+'/'+reason+'/'+which]+=1
        pair=sessions[d].setdefault(group,[True,True])
        pair[0]&=x['ok']
        pair[1]&=y['ok']
    summary={}
    for d,values in sessions.items():
        assert by[d]['base']==one[d]['success'] and by[d]['candidate']==two[d]['success']
        assert by[d]['total']==one[d]['total']==two[d]['total']
        parts=[x for k,x in by.items() if k.startswith(d+'/')]
        assert sum(parts,Counter())==by[d]
        summary[d]=dict(sessions=len(values),base=sum(x for x,_ in values.values()),
                        candidate=sum(y for _,y in values.values()))
    for label,n in by.items():
        n['points']=round(100*(n['wins']-n['losses'])/n['total'],3)
        n['ci95']=interval(clusters[label].values())
    return dict(split=split,population=population_hash(split),base=before,candidate=after,
                traces=[digest(a),digest(b)],by_operation=by,scored_sessions_per_domain=summary,
                first_on_failed_requests=first)

if __name__=='__main__':
    prev,new,part=sys.argv[1:4]
    for mode in (sys.argv[4:] or ['toolVSS','wireVSS']):
        data=paired_effects(prev+'-'+mode,new+'-'+mode,part)
        save(OUT/'round'/(new+'-vs-'+prev+'-'+mode+'-'+part+'.json'),data)
        print(mode,data['scored_sessions_per_domain'])
