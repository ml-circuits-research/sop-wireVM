"""Paired resampling of entire sessions preserves correlation between adjacent turns."""
import json,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e25_point'))
from panel import sessions,base,norm
from quality import validate
work=base/'e28'
pairs=[('circuit1','circuit2'),('wire','wire12-8'),('point','point12-8'),('circuit1','circuit6-8')]
for family in ('wire','point','circuit'):
    pairs.append((family+'6-8',family+'12-8'))

def metrics(tag,inputs):
    out=json.loads((work/(tag+'-free.json')).read_text())
    groups=defaultdict(list)
    for (d,key,users),(name,uid,answers) in zip(inputs,out,strict=True):
        assert (d,key)==(name,uid)
        if d not in ('social','soda'):continue
        group=[]
        for u,r in zip(users,answers,strict=True):
            if u.get('group','social')!='social':group=[]
            else:
                if not group:groups[d].append(group)
                group.append(r)
    result={}
    for panel,s in groups.items():
        flags=iter(validate([r for g in s for r in g]))
        data=[]
        for group in s:
            seen=set()
            said=set()
            repeated=questions=valid=sentences=0
            prev=False
            for r in group:
                y=norm(r['text'])
                repeated+=int(bool(y) and y in seen)
                current={norm(s) for s in r['sentences'] if norm(s)}
                sentences+=int(bool(current&said))
                said.update(current)
                valid+=int(next(flags))
                seen.add(y)
                now='?' in r['text']
                questions+=int(prev and now)
                prev=now
            data.append([len(group),len(group)-1,valid,repeated,questions,sentences])
        result[panel]=np.array(data)
    return result

def run():
    inputs=sessions()
    report={}
    for a,b in pairs:
        if not all((work/(k+'-quality.json')).exists() for k in (a,b)):continue
        x,y=metrics(a,inputs),metrics(b,inputs)
        out={}
        for panel in ('soda','social'):
            p,q=x[panel],y[panel]
            assert np.array_equal(p[:,:2],q[:,:2])
            samples=np.random.default_rng(238).integers(len(p),size=(5000,len(p)))
            out[panel]={}
            for col,name in enumerate(('syntax_valid','repeat','questions_in_row','repeat_sentence'),2):
                n=p[:,int(col>2)]
                delta=q[:,col]-p[:,col]
                vals=delta[samples].sum(1)/n[samples].sum(1)
                d=delta.sum()/n.sum()
                old,new=[json.loads((work/(k+'-quality.json')).read_text())[panel]['metrics'][name] for k in [a,b]]
                assert abs(new-old-d)<.000011
                out[panel][name]=[float(d),*np.quantile(vals,[.025,.975]).tolist()]
        report[b+' minus '+a]=out
    (work/'intervals.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(report),'completed pairs')
if __name__=='__main__':run()
