"""Drive each dialogue from the opening. Receive a result only after a matching proposal."""
import json
from multiprocessing import get_context
import torch

import freeze_questions as policy
from wirevm.tools.operation_clarification import gap,OneChoice
from score_questions import rows_from,load,HERE,HEAD,ARMS
from simulation import respond


def replay(name):
    prefix = []
    turns = policy.ds[name]
    active = set(ARMS)
    counts = {a:dict(turn=-1,answered=0,matched=0,complete=1,productive=0,wrong=0,
                     wrong_transaction=0) for a in ARMS}
    pending = OneChoice(policy.offers)
    for i in range(0,len(turns),2):
        text = turns[i][0]
        prefix.append((text,policy.syntax[text],None))
        d = policy.policy.propose(prefix)
        proposal = (d.projection.contract.name,d.values) if d and d.complete else None
        choices = dict.fromkeys(active,proposal)
        g = gap(d)
        if g:
            def response(service,role,options):
                future = next((r for _,r in turns[i+1::2] if r),None)
                return respond(future,service,role,options)
            if 'choice' in active:
                offer = pending.ask(prefix,d)
                if offer:
                    token,menu = offer
                    counts['choice']['turn'] = i
                    v = response(menu.service,menu.role,[o.value for o in menu.options])
                    p = pending.reply(prefix,token,v)
                    assert bool(p)==(v is not None)
                    counts['choice']['answered'] = int(bool(p))
                    choices['choice'] = p
            if 'form' in active and counts['form']['turn']==-1:
                counts['form']['turn'] = i
                v = response(g.method[0],g.role,None)
                if v is not None:
                    choices['form'] = g.method,dict(g.assigned)|{g.role:v}
                    counts['form']['answered'] = 1
        answer,record = turns[i+1]
        expected = record[:2] if record else None
        for a,p in choices.items():
            info = counts[a]
            if p!=expected:
                active.remove(a)
                info.update(complete=0,wrong=int(bool(p)),
                            wrong_transaction=int(bool(p and d.projection.contract.transactional)))
            elif p:
                info['matched'] += 1
                if info['turn']==i:
                    info['productive'] = 1
        if not active:
            break
        chosen = choices[min(active)]
        assert all(choices[a]==chosen for a in active)
        prefix.append((answer,policy.syntax[answer],(*chosen,record[2]) if chosen else None))
    for a,values in counts.items():
        for key,v in values.items():
            assert v==reference[name][a+'_'+key],(name,a,key)
    return [counts[a]['complete'] for a in ARMS]


if __name__=='__main__':
    torch.set_num_threads(1)
    result = dict(arms=ARMS)
    for split in ('dev','test'):
        report = load(HERE/'results.json')[split]
        reference = {r['dialogue']:r for r in rows_from('one-clarification-'+split,report['manifest'],HEAD)}
        policy.setup(split)
        with get_context('fork').Pool(12) as pool:
            outcomes = pool.map(replay,policy.ds,chunksize=10)
        complete = list(map(sum,zip(*outcomes)))
        assert complete==report['complete']['totals'] and len(outcomes)==len(reference)
        result[split] = dict(dialogues=len(outcomes),complete_including_rejections=complete)
        print(split,result[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
