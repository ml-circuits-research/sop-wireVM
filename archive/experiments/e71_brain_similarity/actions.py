"""Only the E60 neighbor call changes. Final action is read from the executed policy."""
from unittest.mock import patch
from encode import clinc
from intents import respond, NAMES
from wirevm.tools import intent,semantic
from wirevm.toolvss import ToolChat
from paired import ARMS,measure,store
from stars71 import Bank
from rank import rank


def main():
    source = [(i,t,label) for i,t,label,c in clinc('train') if c]
    cases = list(clinc('test'))
    bot = ToolChat('models/toolVSS-e60.zip')
    assert len(source)==15067 and len(cases)==5476
    assert [i for i,_,_ in source]==bot.policy['intent_source'].tolist()
    assert [NAMES.index(label) for _,_,label in source]==bot.policy['intent_labels'].tolist()
    k = int(bot.policy['intent_k'][0])
    gate = float(bot.policy['intent_threshold'][0])
    assert k==3 and abs(gate-0.27)<1e-6
    queries = [t for _,t,_,c in cases if c]
    bank = Bank('intent')
    assert set(bank.ids)==set(queries)|{r[1] for r in source}
    rankings = {a:rank(bank,a,[t for _,t,_ in source],queries,k) for a in ARMS[1:]}
    data, outcomes = [],{'correct':[],'false_activation':[]}
    pos = 0
    for i,t,label,c in cases:
        old, proposal = respond(bot,c)
        row = [i,label,old,proposal]
        actions = [old]
        for a,(ids,scores,_) in rankings.items():
            if c:
                fixed = semantic.fixed_neighbors(ids[pos],scores[pos])
                with patch.object(intent,'neighbors',fixed):
                    action, proposed = respond(bot,c)
                indices = [source[p][0] if p>=0 else '' for p in ids[pos]]
                sims = scores[pos].tolist()
            else:
                action, proposed = respond(bot,c)
                indices, sims = ['']*k,['']*k
            row.extend([action,proposed,*indices,*sims])
            actions.append(action)
        if label=='other':
            outcomes['false_activation'].append([i,*(a!='other' for a in actions)])
        else:
            outcomes['correct'].append([i,*(a==label for a in actions)])
        data.append(row)
        pos += bool(c)
    assert pos==len(queries)
    assert [(len(rows),sum(r[1] for r in rows)) for rows in outcomes.values()]==[(225,194),(5251,127)]
    header = ['index','label','A','A_proposal']
    for a in rankings:
        header.extend([a,a+'_proposal',*(f'{a}_row{j}' for j in range(k)),*(f'{a}_sim{j}' for j in range(k))])
    store('actions',{name:measure(values,70002) for name,values in outcomes.items()},header,data,
          indices={a:r[2] for a,r in rankings.items()},threshold=gate,k=k,unread=len(cases)-pos)


if __name__=='__main__':
    main()
