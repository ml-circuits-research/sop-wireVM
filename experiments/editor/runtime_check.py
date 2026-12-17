"""Audit legacy observations independently from the outcomes of the current executable program."""
from shared import *
import sys,time
from itertools import islice


def diff(a,b):
    i=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    return [x[max(0,i-28):i+75] for x in (a,b)]


def audit(split,limit=None):
    start=time.monotonic()
    counts=Counter()
    first={}
    for ep in islice(episodes((split,)),limit):
        state=restore(ep[0]['state'])
        counts['sessions']+=1
        for row in ep:
            counts['turns']+=1
            def record(field,details):
                counts[field]+=1
                if field not in first:
                    first[field]=[row['session'],row['turn'],row['calls'],details]
                    print(field,first[field],flush=True)
            try:state,new=simulate(state,row)
            except ValueError as e:
                record('refusal',str(e))
                counts['unreachable']+=len(ep)-int(row['turn'])-1
                break
            for key in 'input state state_sha256 trace response svg_sha256'.split():
                if row[key]!=new[key]:record(key,diff(row[key],new[key]))
            if row['trace']!=new['trace']:
                def hide(r):return r['trace'].replace(r['svg_sha256'],'SVG') if r['svg_sha256'] else r['trace']
                if hide(row)!=hide(new):record('other_trace',diff(hide(row),hide(new)))
    seconds=time.monotonic()-start
    print(dict(counts),seconds,flush=True)
    if not limit:
        result=dict(split=split,dataset=fingerprint(),counts=dict(counts),seconds=seconds,first=first)
        (WORK/('runtime-'+split+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    if any(counts[k] for k in ('refusal','unreachable','state_sha256','response')):
        raise ValueError('Review changes to the intended effect before training')


if __name__=='__main__':
    audit(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None)
