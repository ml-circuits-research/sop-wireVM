"""Examine the timing of distinguishing literals after measuring model-based retrieval."""
import argparse
from collections import Counter,defaultdict
import json
from identify import HERE,q,rows_from,TEST_FIELDS,publish
from wirevm.tools.result_focus import surface,speech

FIELDS=('dialogue','result_turn','first','agrees','first_offset','user_match','system_match')


def mention(text,rows):
    indices=defaultdict(set)
    for j,row in enumerate(rows):
        for value in row.values():
            tokens=surface(value)
            if tokens:
                indices[tokens].add(j)
    spans=[(i,i+len(v),matches) for v,matches in indices.items()
           for i,w in enumerate(text) if v[0]==w and text[i:i+len(v)]==v]
    relevant=[m for a,b,m in spans if len(m)<len(rows) and
              not any(c<=a and b<=d and (a,b)!=(c,d) for c,d,_ in spans)]
    if relevant:
        matches=set.intersection(*relevant)
        if len(matches)==1:
            return next(iter(matches))
    return None


def gather(split):
    _,series=q.source(split)
    syntax,info=q.f.read(series)
    assert info==q.load(HERE.parent/'first_operation'/(split+'.json'))['readings']
    ds=dict(series)
    links=rows_from('result-links-'+split,q.load(HERE/(split+'-links.json'))['manifest'],TEST_FIELDS)
    for r in links:
        uid,t=r['dialogue'],r['result_turn']
        rows=ds[uid][t][1][2]
        assert len(rows)==r['count']
        first=agrees=user=system=0
        offset=-1
        for j in range(t,r['next_turn']):
            text=ds[uid][j][0]
            choice=mention(speech(text,syntax[text]),rows)
            if choice is None:
                continue
            if not first:
                first=1 if t==j else 2 if j%2 else 3
                agrees=int(choice==r['target'])
                offset=j-t
            if choice==r['target']:
                if j%2:
                    system=1
                else:
                    user=1
        yield uid,t,first,agrees,offset,user,system


def report(rows):
    sources=['none','presentation','later_system','user']
    return dict(n=len(rows),first=Counter(sources[r['first']] for r in rows),
                right=Counter(sources[r['first']] for r in rows if r['agrees']),
                user_any=sum(r['user_match'] for r in rows),system_any=sum(r['system_match'] for r in rows),
                system_only=sum(r['system_match'] and not r['user_match'] for r in rows))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check=cli.parse_args().verify
    path=HERE/'chronology.json'
    obj=dict(protocol=q.sha((HERE/'chronology.md').read_bytes()))
    for split in ('dev','test'):
        tag='result-origin-'+split
        if check:
            digest=q.load(path)[split]['manifest']
        else:
            raw=list(gather(split))
            digest=publish('toolVSS/'+tag+'-v1',FIELDS,raw)
        rows=rows_from(tag,digest,FIELDS)
        if not check:
            assert raw==[tuple(row[k] for k in FIELDS) for row in rows]
        obj[split]=dict(report(rows),manifest=digest)
        print(split,obj[split],flush=True)
    if check:
        assert obj==q.load(path)
    else:
        path.write_text(json.dumps(obj,indent=2)+'\n')
