"""E60 held action replay. Only the neighbor IDs and similarities change."""
import json
from time import perf_counter
from unittest.mock import patch
import numpy as np

from encode import ROOT, clinc, vectors
from experiments.e60_intents.train import NAMES
from experiments.e37_planning.export import publish
from intervals import compare
from wirevm.tools import intent, semantic
from wirevm.toolvss import ToolChat


def respond(bot,circuits):
    bot.reset()
    result = bot.respond(dict(circuits=circuits))
    action = bot.explanation.get('act','')
    proposal = bot.explanation.get('intent',{}).get('action','other')
    return action if action in NAMES and result['text'] else 'other', proposal


def main():
    model = 'models/toolVSS-e60.zip'
    a, b = ToolChat(model), ToolChat(model)
    bank = vectors('intent')
    source = [(i,t,label) for i,t,label,c in clinc('train') if c]
    cases = list(clinc('test'))
    assert len(source)==15067 and len(cases)==5476
    assert [i for i,_,_ in source] == b.policy['intent_source'].tolist()
    assert [NAMES.index(label) for _,_,label in source] == b.policy['intent_labels'].tolist()
    index = np.stack([bank[t] for _,t,_ in source])
    queries = np.stack([bank[t] for _,t,_,c in cases if c])
    start = perf_counter()
    ids, scores = semantic.neighbors(index,queries,int(b.policy['intent_k'][0]))
    print('neighbor seconds',perf_counter()-start,flush=True)
    pos = 0
    data = []
    for i,t,label,c in cases:
        old, proposal = respond(a,c)
        if c:
            with patch.object(intent,'neighbors',semantic.fixed_neighbors(ids[pos],scores[pos])):
                new, dense = respond(b,c)
            neighbors = [source[p][0] for p in ids[pos]]
            pos += 1
        else:
            new, dense = respond(b,c)
            neighbors = ['']*3
        data.append([i,label,old,new,proposal,dense,*neighbors])
    assert pos==len(queries)
    output = {}
    for k,offset in [('final',2),('proposal',4)]:
        positive = [(r[0],r[offset]==r[1],r[offset+1]==r[1]) for r in data if r[1]!='other']
        negative = [(r[0],r[offset]!='other',r[offset+1]!='other') for r in data if r[1]=='other']
        output[k] = dict(correct=compare(positive,70002),false_activation=compare(negative,70002))
    assert [output['final'][k]['original']['count'] for k in ('correct','false_activation')] == [194,127]
    output.update(index_bytes=index.nbytes,unread=len(data)-pos,k=int(b.policy['intent_k'][0]),
                  threshold=float(b.policy['intent_threshold'][0]))
    output['manifest_sha256'] = publish('toolVSS/semantic-intents-v1',
        ['index','label','original','vector','old_proposal','new_proposal','neighbor1','neighbor2','neighbor3'],data)
    (ROOT/'intents.json').write_text(json.dumps(output,indent=2)+'\n')
    print(output['final'],flush=True)


if __name__=='__main__':
    main()
