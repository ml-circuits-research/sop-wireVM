"""Repeat online, without loading archived nominations. Verify every reached intervention."""
import json
from multiprocessing import get_context
import numpy as np
import torch

from fit_effects import q,models,profile,NAMES,HERE
from simulation import respond
from effect_score import prior,records,effects,ARMS


def replay(item):
    uid,n = item
    turns = q.ds[n]
    prefix = []
    active = set(ARMS)
    pending = q.OneChoice(q.offers)
    counts = {a:dict(turn=-1,answered=0,matched=0,productive=0,wrong=0,wrong_transaction=0) for a in ARMS}
    asked = set()
    for i in range(0,len(turns),2):
        t = turns[i][0]
        prefix.append((t,q.syntax[t],None))
        d = q.policy.propose(prefix)
        proposal = (d.projection.contract.name,d.values) if d and d.complete else None
        actions = dict.fromkeys(active,proposal)
        offer = pending.ask(prefix,d)
        if offer:
            assert active==set(ARMS)
            token,menu = offer
            views = profile(q.policy,prefix,d,menu)
            asked.add('always')
            if menu.options[0].source=='public':
                asked.add('public')
            for a,m in zip(NAMES,weights):
                est = m.effects(views)
                if est.ask:
                    asked.add(a)
                assert est==effects(ledger[uid],a)
            # The response is only visible after the decision.
            future = next((r for _,r in turns[i+1::2] if r),None)
            v = respond(future,menu.service,menu.role,[o.value for o in menu.options])
            new = pending.reply(prefix,token,v)
            for a in asked:
                counts[a].update(turn=i,answered=int(bool(new)))
                actions[a] = new
        text,obs = turns[i+1]
        expected = obs[:2] if obs else None
        for a,p in actions.items():
            info = counts[a]
            if p!=expected:
                active.remove(a)
                info.update(wrong=int(bool(p)),wrong_transaction=int(bool(p and d.projection.contract.transactional)))
            elif p:
                info['matched'] += 1
                if info['turn']==i:
                    info['productive'] = 1
        if not active:
            break
        chosen = actions[min(active)]
        assert all(actions[a]==chosen for a in active)
        if text is not None:
            prefix.append((text,q.syntax[text],(*chosen,obs[2]) if chosen else None))
    for a,info in counts.items():
        info.update(complete=int(a in active),strict=int(a in active and (a not in asked or info['productive'])))
        for k,v in info.items():
            assert v==reference[uid][('choice_' if a in asked else 'silence_')+k],(uid,a,k)
    assert (uid in ledger)==bool(asked)
    if asked:
        assert ledger[uid]['turn']==counts['always']['turn']
        assert ledger[uid]['public']==('public' in asked)
    return [[a in asked,counts[a]['strict'],counts[a]['wrong'],counts[a]['wrong_transaction']] for a in ARMS]


if __name__=='__main__':
    torch.set_num_threads(1)
    weights = models()
    out = dict(arms=ARMS)
    for split in q.SPLITS:
        q.setup(split)
        _,base = prior(split)
        reference = {r['dialogue']:r for r in base}
        ledger = {r['dialogue']:r for r in records(split,base)}
        jobs = [(str(j) if split=='soda' else n,n) for j,n in enumerate(q.ds)]
        assert len(jobs)==len(base)
        with get_context('fork').Pool(12) as pool:
            results = pool.map(replay,jobs,chunksize=10)
        metrics = ('offered','strict','wrong','wrong_transaction')
        report = dict(zip(metrics,np.asarray(results).sum(0).T.tolist()))
        if split=='soda':
            del report['strict']
        out[split] = dict(dialogues=len(jobs),**report)
        print(split,out[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(out,indent=2)+'\n')
