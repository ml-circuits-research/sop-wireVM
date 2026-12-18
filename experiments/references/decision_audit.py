"""Replay the selected native checkpoints. Count one first deviation per supervised request."""
from collections import Counter,defaultdict
from pathlib import Path
import json,os
import numpy as np
from safetensors.torch import load_file
from train import DEST,HERE,SMALL,arrays,Comparison,EditorPolicy,sha,torch
from extend import save
from evaluate import tests
from domains import category

OUT=Path(__file__).parent/'results'
def labels():
    for panel,groups in tests('typed','dev'):
        assert not panel
        for g in groups:
            for r in g:
                if r.get('example')=='context':continue
                yield (r.get('source'),r['session'],r['turn'],category(r)[0] if 'module' not in r else 'supplement')

@torch.inference_mode()
def audit(mode,data,menu,info,weights,record,output):
    m=EditorPolicy(mode,catalog=menu)
    m.load_state_dict(load_file(weights))
    m.cuda().eval()
    exact=Counter()
    slots=Counter()
    index=defaultdict(Counter)
    domains=defaultdict(Counter)
    detail=defaultdict(Counter)
    covered=set()
    for batch in data.order(True,0):
        encoding,ids,types,rows,t=data.batch(batch)
        with torch.autocast('cuda',dtype=torch.bfloat16):
            table=m.embed(*encoding)
            actions,score=m(table,ids,types,rows,t[:,1],t[:,2])
        best=score.argmax(-1)
        valid=t[:,3:]>=0
        pos=t[:,3:].clamp(min=0)
        gold=score.gather(2,pos.unsqueeze(-1)).squeeze(-1)
        other=score.scatter(2,pos.unsqueeze(-1),-1e4).max(-1).values
        assert (gold[valid]>-1e4).all()
        diff=(gold-other).float().cpu().numpy()
        alternatives=(other>-1e4).tolist()
        counts=Counter()
        seen=set()
        for j,(r,target,got,values) in enumerate(zip(rows.tolist(),t.tolist(),actions.argmax(-1).tolist(),best.tolist(),strict=True)):
            uid=int(batch[r])
            assert uid==target[0] and j>=0
            n=counts[r]
            counts[r]+=1
            if r in seen:continue
            want=target[2]
            error=None
            if want!=got:error='stop' if not want or not got else 'tool'
            else:
                for k,(arg,pick) in enumerate(zip(target[3:],values,strict=True)):
                    if arg<0:continue
                    role=menu['ops'][want]+'.'+menu['slots'][want][k]
                    row=detail[role]
                    row['offered']+=1
                    if alternatives[j][k]:
                        row['with_competitor']+=1
                        row['margin_sum']+=float(diff[j,k])
                        row['tied']+=int(diff[j,k]==0)
                    if arg!=pick:
                        error='argument'
                        slots[role]+=1
                        row['wrong']+=1
                        index[n][role]+=1
                        break
            if error:
                exact[error]+=1
                index[n][error]+=1
                domains[info[uid][-1]][error]+=1
                seen.add(r)
            elif want==0:
                exact['ok']+=1
                domains[info[uid][-1]]['ok']+=1
            index[n]['decisions_before_divergence']+=1
            if want==0:index[n]['stop_expected']+=1
        for r,uid in enumerate(batch):
            assert uid not in covered and counts[r]==data.actions[uid]
            covered.add(uid)
    assert covered==set(info) and sum(exact.values())==len(info)
    for row in detail.values():
        count=row['with_competitor']
        total=row.pop('margin_sum',0)
        if count:row['mean_gold_minus_best_other']=total/count
    result=dict(model=mode,weights=sha(weights),counts=exact,first_arguments=slots,
                by_completed_calls=dict(sorted(index.items())),domains=domains,reachable=detail)
    if record:
        assert exact==record['counts'] and dict(record['arguments'])=={k:slots[k] for k,_ in record['arguments']}
        result['checked_against_native']=True
    save(output,result)
    print(mode,dict(exact),{i:sum(c[k] for k in ('argument','stop','tool')) for i,c in index.items()},flush=True)
    return result

def main():
    menu,raw=arrays('typed','wire')
    data=Comparison(menu,raw)
    info=dict(zip(np.flatnonzero(data.dev),labels(),strict=True))
    assert len(info)==len(set(tuple(x[:3]) for x in info.values()))==20604
    root=Path(os.environ['R'])
    checks={}
    for mode in SMALL:
        name='typed-'+mode
        original=json.loads((HERE/'results'/(name+'-first-error.json')).read_text())
        sel=json.loads((HERE/'results/continued'/name/'selection.json').read_text())
        assert original['epoch']==sel['epoch']==3
        weights=DEST/'typed'/(mode+'.safetensors')
        assert sha(weights)==sel['weights']
        logfile=json.loads((DEST/'typed'/(mode+'-fit.json')).read_text())[2]['dev']
        path=root/(name+'-audit.json')
        r=audit(mode,data,menu,info,weights,original,path)
        assert r['counts']['ok']==logfile['teacher_forced_exact'] and logfile['turns']==len(info)
        checks[name]=sha(path)
    save(root/'audit.json',checks)

if __name__=='__main__':main()
