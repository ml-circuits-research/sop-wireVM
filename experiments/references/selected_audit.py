"""Check the *selected* checkpoints and rank compatible tuples on development only."""
from collections import Counter,defaultdict
import gc,json,sys
from pathlib import Path
from safetensors.torch import load_file
import numpy as np
import torch
from train import SMALL,sha
from decision_audit import labels
from extend import save
from model import make,References
from parity import check
from recode import ROOT
from tuples import rank,shuffled_edges

@torch.no_grad()
def measure(net,data,info,shuffle=False):
    menu=data.menu
    roles=defaultdict(Counter)
    first=defaultdict(Counter)
    steps=defaultdict(Counter)
    totals=defaultdict(Counter)
    edges=Counter()
    seen=set()
    for idx in data.order(True,0):
        encoding,ids,types,rows,targets=data.batch(idx)
        if shuffle:
            wires,graph=ids
            old=graph.cpu().numpy()
            new=shuffled_edges(old,types.cpu().numpy(),rows.cpu().numpy(),
                data.constants+targets[:,1].cpu().numpy())
            edges.update(total=len(old[1]),changed=int((new[1]!=old[1]).sum()))
            ids=(wires,torch.from_numpy(new).to(graph))
        with torch.autocast('cuda',dtype=torch.bfloat16):
            table=net.embed(*encoding)
            op,scores=net(table,ids,types,rows,targets[:,1],targets[:,2])
        # The executor uses one greedy operation. Compute top-k conditional
        # tuple ranks under that policy AND when supplied the correct operation.
        best=op.argmax(-1).tolist()
        picks=scores.argsort(dim=2,descending=True,stable=True)[:,:,:8]
        values=scores.gather(2,picks).float().tolist()
        sizes=(scores>-1e4).sum(-1).tolist()
        pointers=picks.tolist()
        labels_=targets.tolist()
        chosen=rows.tolist()
        paths=defaultdict(list)
        for j,(u,step,want,*rest) in enumerate(labels_):
            assert u==int(idx[chosen[j]])
            domain=info[u][-1]
            args=[n for n in rest if n>=0]
            assert len(args)==len(menu['slots'][want])
            slots=[]
            for k,p in enumerate(args):
                assert sizes[j][k]>0
                slot=[(v,a) for v,a in zip(values[j][k],pointers[j][k]) if v>-1e4]
                slots.append(slot)
                role=menu['ops'][want]+'.'+menu['slots'][want][k]
                rec=roles[role]
                rec.update(decisions=1,visible=step+data.constants,admitted=sizes[j][k])
                for m in (1,4,8):rec['top'+str(m)]+=int(any(q==p for _,q in slot[:m]))
            r=rank(slots,args)
            picked=best[j]
            actual=r if want==picked else None
            before=len(paths[u])
            if all(a==1 for _,a in paths[u]) and actual!=1:
                if want!=picked:reason='stop' if not (want and picked) else 'operation'
                else:
                    k=next(i for i,a in enumerate(args) if a!=slots[i][0][1])
                    reason=menu['ops'][want]+'.'+menu['slots'][want][k]
                first[domain][str(before)+'/'+reason]+=1
            paths[u].append((r,actual))
            for g in ('all',domain):
                rec=steps[g]
                rec.update(decisions=1,operations=int(want==picked),expected_stop=int(not want))
                if want:
                    for m in (1,4,8):
                        rec['forced'+str(m)]+=int((r or 9)<=m)
                        rec['greedy'+str(m)]+=int((actual or 9)<=m)
        assert set(paths)==set(idx) and not seen.intersection(paths)
        seen.update(paths)
        gold=targets[:,3:]
        feasible=scores.gather(2,gold.clamp_min(0).unsqueeze(-1)).squeeze(-1)
        assert (feasible[gold>=0]>-1e4).all()
        for u,items in paths.items():
            assert len(items)==data.actions[u]
            for g in ('all',info[u][-1]):
                v=totals[g]
                v['requests']+=1
                for m in (1,4,8):
                    v['all_forced'+str(m)]+=int(all((r or 9)<=m for r,_ in items))
                    v['all_greedy'+str(m)]+=int(all((r or 9)<=m for _,r in items))
    assert len(seen)==len(info)==20604 and steps['all']['decisions']==int(data.actions[data.dev].sum())
    for g,v in first.items():assert sum(v.values())+totals[g]['all_greedy1']==totals[g]['requests']
    return dict(program_prefixes=totals,steps=steps,first=first,role=roles,edges=edges)

def main(seed):
    root=ROOT/f'seed-{seed}'
    out=ROOT/f'pointer-audit-{seed}'
    out.mkdir(exist_ok=True)
    results={}
    for variant in ('control','separate','linked'):
        data=References(variant)
        info=dict(zip(np.flatnonzero(data.dev),labels(),strict=True))
        for mode in SMALL:
            name=variant+'-'+mode
            selection=json.loads((root/name/'selected.json').read_text())
            weights=root/name/str(selection['selected'])/'weights.safetensors'
            assert sha(weights)==selection['weights']
            net=make(mode,data).cuda()
            net.load_state_dict(load_file(weights))
            net.eval()
            r=dict(weights=sha(weights),epoch=selection['selected'],seed=seed)
            r.update(measure(net,data,info))
            if variant=='linked':r['shuffled']=measure(net,data,info,True)
            print('wirevm ranked',name,r['program_prefixes']['all'],flush=True)
            r['parity']=check(net,data,out/variant)
            assert r['parity']['export']==selection['archive']
            results[name]=r
            save(out/(name+'.json'),r)
            print('wirevm parity',name,r['parity'],flush=True)
            del net
        del data
        gc.collect()
    save(ROOT/f'pointer-audit-{seed}.json',results)
if __name__=='__main__':main(int(sys.argv[1]))
