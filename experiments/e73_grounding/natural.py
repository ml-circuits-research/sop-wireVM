"""Upper bound on E73 lookup opportunities on the archived SODA turns, both speakers."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import json,csv
from wirevm import parse,corpus
from wirevm.tools import session,dialogue,source_match
from ground_data import HERE
from train_ground import DELTA
import numpy as np


@lru_cache(maxsize=1)
def model():
    with np.load(DELTA,allow_pickle=False) as p:
        return source_match.GroundedSupport(p)


def analyze(module):
    name = 'scale-soda-%04d'%module
    c = Counter()
    examples = []
    m = model()
    for uid,_,turns in corpus.load(name):
        c['conversations']+=1
        for i,t in enumerate(turns):
            c['turns']+=1
            graphs = t['circuits']
            if not graphs or not all(graphs):
                c['empty']+=1
                continue
            ws = parse(graphs[-1])
            if not any(w.get('form')=='interrogative' for w in ws):
                continue
            c['final_questions']+=1
            header = dialogue.turn(ws,i,'user')[0]
            if not source_match.request_candidate(ws,header):
                continue
            c['candidates']+=1
            query = m.query(ws,header)
            if query:
                c['classified']+=1
            timeline = []
            for j in range(i,-1,-1):
                if t['role']!=turns[j]['role']:
                    continue
                history = turns[j]['circuits']
                prior = history[:-1] if i==j else history
                if prior and all(prior):
                    timeline.append((dialogue.turn(prior[0],j,'user')[0],[parse(s) for s in prior]))
            if query:
                c['prior_available']+=int(bool(timeline))
                facts = [fact for h,ss in timeline for s in ss if (fact:=source_match.projected_claim(s,h))]
                c['any_claim']+=int(bool(facts))
                c['owner_claim']+=int(any(f['owner']==query[0] for f in facts))
                c['same_field']+=int(any(f['field']==query[1] for f in facts))
                for f in facts:
                    j=int(f['turn'][1:])
                    examples.append([module,uid,i,j,turns[j]['text'],t['text'],query[0],query[1],f['owner'],f['field'],f['value']])
            result = m.consult(ws,header,timeline)
            if result:
                c[result['status']]+=1

    c['module'] = module
    return c,examples


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(analyze,range(120,145)))
    summary = sum((Counter({k:v for k,v in c.items() if k!='module'}) for c,_ in results),Counter())
    with (HERE/'natural-claims.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('module uid index source_turn source question requested_owner requested_field owner field value'.split())
        for _,rs in results:
            w.writerows(rs)
    summary['found']+=0
    print(summary)
    (HERE/'natural.json').write_text(json.dumps(dict(summary=summary,modules=[r[0] for r in results]),indent=2)+'\n')
