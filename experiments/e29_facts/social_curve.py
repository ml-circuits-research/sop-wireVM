"""Intermediate, descriptive free generation on the existing rVSS social scripts."""
from pathlib import Path
import sys,json,hashlib
from concurrent.futures import ProcessPoolExecutor
import torch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e28_scale'))
from assess import base,artifact,predict,sessions,quality
work=base/'e29/blend'
keys=['wire12','point12','circuit6','wire6','point6','circuit12']


def score(tag,items,df,n):
    path=work/(tag+'-social.json')
    digest=hashlib.sha256(artifact(tag).read_bytes()).hexdigest()
    if path.exists():
        saved=json.loads(path.read_text())
        assert saved['sha256']==digest
        return saved
    with ProcessPoolExecutor(1) as pool:
        rows=pool.submit(predict,(tag,0,items)).result()
    data=[]
    for (domain,uid,users),(name,key,answers) in zip(items,rows,strict=True):
        assert domain==name=='social' and key==uid
        segment=None
        for user,reply in zip(users,answers,strict=True):
            if user['group']!='social':
                segment=None
                continue
            if segment is None:
                segment=([],[])
                data.append(segment)
            segment[0].append(user)
            segment[1].append(reply)
    result=quality.quality(data,df,n)
    assert result['denominators']['total']==131
    if not tag.startswith('wire'):result['metrics']['drift']=None
    if tag.startswith('circuit'):result['metrics']['trimmed']=None
    result['sha256']=digest
    (work/(tag+'-social-raw.json')).write_text(json.dumps(rows))
    path.write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    assert not torch.cuda.is_available()
    items=[s for s in sessions() if s[0]=='social']
    assert sum(t['group']=='social' for _,_,ts in items for t in ts)==131
    _,df,n=quality.prepare()
    for epoch in [1,4]:
        for key in keys:
            tag=f'{key}-{epoch}'
            d=score(tag,items,df,n)
            print(tag,{k:d['metrics'][k] for k in ['syntax_valid','empty','repeat','top10','new_detail']},flush=True)
