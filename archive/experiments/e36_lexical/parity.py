"""Check concurrent and sequential inference on the same shipped SOP inputs."""
import json
import sys
import torch
from free import part
from prior import work,root
from panel import sessions


def compare(arm, a, b):
    fields=('text','circuits','status','trimmed','drift')
    counts={key:0 for key in fields}
    total=0
    for (d,u,ts),(d2,u2,other) in zip(a,b,strict=True):
        assert (d,u)==(d2,u2)
        for r,s in zip(ts,other,strict=True):
            total+=1
            for key in fields:
                counts[key]+=int(r[key]==s[key])
    print(arm,total,counts,flush=True)
    return dict(n=total,hits=counts)


if __name__=='__main__':
    assert not torch.cuda.is_available()
    items=[s for s in sessions() if s[0]=='social']
    results={}
    for arm,count in [('fixed',len(items)),('learned',4)]:
        tag=arm+'-01'
        path=work/f'{tag}-social-batch.json'
        if not path.is_file():
            path=work/f'{tag}-social.json'
        batched=json.loads(path.read_text())[:count]
        if arm=='fixed' and '--cached-control' in sys.argv:
            assert path.name.endswith('-batch.json')
            single=json.loads((work/f'{tag}-social.json').read_text())
        else:
            single=part((tag,items[:count]))
        results[arm]=compare(arm,batched,single)
    (root/'parity.json').write_text(json.dumps(results,indent=2)+'\n')
