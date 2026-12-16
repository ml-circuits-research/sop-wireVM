"""Replay the fitted fixed cutoff with the first reset model on actual reached steps."""
from multiprocessing import get_context
import json
import torch
from menus import q, pack, names, HERE
from freeze_actions import models
from transfer_volume import PLAN, SEEDS, predictions
from wirevm.tools.joint_transition import transitions


@torch.inference_mode()
def replay(uid):
    series = q.ds[uid]
    steps = proposed = 0
    history = []
    for i in range(0,len(series),2):
        text = series[i][0]
        history.append((text,q.syntax[text],None))
        view = names.table.alternate(history,names.table.episode(history),names.syntax.__getitem__)
        options = transitions(q.policy,history,binding_view=view)
        point = torch.from_numpy(q.policy.base.policy.catalog.encode(q.syntax[text])[0])[None,None]
        x = torch.from_numpy(options.features)[None,None]
        logits = net.step(point,x,torch.ones(x.shape[:3],dtype=torch.bool))[0]
        p = logits.flatten().double().softmax(0)
        choices = [(float(p[k]),k) for k,a in enumerate(options.decisions,2)
                   if a.complete and not a.projection.contract.transactional]
        peak = max((mass for mass,k in choices),default=0.)
        winners = [k for mass,k in choices if mass==peak and mass>threshold]
        index = winners[0] if len(winners)==1 else 0
        menu,expected = records[uid][steps]
        assert index==expected and menu==json.loads(json.dumps([pack.key(a) for a in options.decisions]))
        act = options.action(index)
        steps+=1
        proposed+=int(act is not None)
        call = series[i+1][1]
        if act!=(call[:2] if call else None):
            return steps,proposed,0
        history.append(('',None,(*act,call[2]) if act else None))
    return steps,proposed,1


if __name__=='__main__':
    torch.set_num_threads(1)
    cal = q.load(HERE/'calibration.json')
    assert cal['protocol']==PLAN
    net = models()['current_'+str(SEEDS[0])]
    threshold = cal['cutoffs'][str(SEEDS[0])]['value']
    info = dict(seed=SEEDS[0],cutoff=threshold)
    for split in pack.SPLITS:
        names.setup(split)
        (menus,indices),_ = predictions(split,cal)
        pairs = iter(zip(menus,indices[:,0],strict=True))
        records = {uid:[(v,k) for (_,v),k in (next(pairs) for _ in turns[::2])]
                   for uid,turns in q.ds.items()}
        assert next(pairs,None) is None
        with get_context('fork').Pool(14) as workers:
            results = workers.map(replay,q.ds,chunksize=6)
        steps,proposed,exact = map(sum,zip(*results))
        ref = q.load(HERE/'online.json')[split]['read']['raw']
        if split!='soda':
            assert ref['hidden'][4]==exact
            assert ref['hidden_calls'][4]+ref['hidden_wrong'][4]==proposed
        else:
            assert ref['proposals'][4]==proposed
        info[split] = dict(dialogues=len(results),steps=steps,proposed=proposed)
        print(split,info[split],flush=True)
    (HERE/'transfer-replay.json').write_text(json.dumps(info,indent=2)+'\n')
