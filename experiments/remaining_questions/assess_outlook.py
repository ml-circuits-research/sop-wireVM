"""Grade frozen decisions and forecasted information separately."""
import argparse
import json
from collections import defaultdict
from itertools import groupby
from types import SimpleNamespace

import numpy as np

from run_outlook import ARMS, HERE, PLAN, STORE, BOOK, SEALED, through, q, c, binary, SPLITS
from forecast_inputs import supervision
from score_actions import rows_from, publish, HEADER, action_type
from measure import paired

KEYS = ('dialogue','turn','nodes','methods','destination','predicted','now','later','absent_now',
        'absent_later','immediate_fields','remaining_fields',*ARMS,*('ask_'+a for a in ARMS))
RESULT = HERE/'results.json'


def records(split,meta,previous):
    """Scoring alone reads the endpoint and the demonstrated requests."""
    raw = (STORE/(split+'-choices.json')).read_bytes()
    assert meta['sealed']==q.sha(raw)
    if split!='soda':
        schema,group = q.source(split)
        episodes = c.episodes(split,schema)
        methods = {uid:next(call[0] for _,call in turns if call) for uid,turns in group}
        assert meta['order']==q.sha(binary(list(methods)))
    old = iter(previous)
    for seq in json.loads(raw):
        for j,(expected,choices,item) in enumerate(seq):
            ref = next(old)
            uid = ref['dialogue']
            assert 2*j==ref['turn'] and expected==ref['target'] and choices[0]==ref['memory']
            contracts,fields,method,soon,later,asks = item
            pos = SimpleNamespace(methods=tuple(map(tuple,contracts)),fields=tuple(map(tuple,fields)))
            target, *truth = ((0,0,0,0,0) if split=='soda' else
                              supervision(pos,episodes[uid][j:],methods[uid]))
            yield (uid,2*j,len(fields),len(contracts),target,method,*truth,soon,later,*choices,*asks)
    assert next(old,None) is None


def aggregate(split,meta,rows,previous):
    paths,openings = [],[]
    samples = defaultdict(list)
    def add(k,v):
        samples[k].append(tuple(map(int,v)))
    for uid,matched in groupby(zip(rows,previous,strict=True),key=lambda pair:pair[0]['dialogue']):
        block = list(matched)
        r,o = block[0]
        assert r['turn']==0
        depth = o['depth']
        positions = []
        for j,(entry,old) in enumerate(block):
            assert (entry['dialogue'],2*j)==(old['dialogue'],entry['turn'])==(uid,old['turn'])
            assert entry['prior']==old['memory'] and entry['now'] & entry['later']==entry['now']
            assert 0<=entry['destination']<=entry['methods'] and 0<=entry['predicted']<=entry['methods']
            assert all(0<=entry[k]<1<<entry['nodes'] for k in
                       ('now','later','remaining_fields','immediate_fields',*('ask_'+a for a in ARMS)))
            assert all((action_type(old,entry[a])==1)==bool(entry['ask_'+a]) for a in ARMS)
            positions.append((old['target'],[entry[a] for a in ARMS]))
        reached = through(positions)
        paths.append(reached)
        first = [action_type(o,r[a]) for a in ARMS]
        add('contact',[x!=0 for x in first])
        add('question',[x%4 in (1,2) for x in first])
        add('operation',[x%4==3 for x in first])
        if split=='soda':
            continue
        wins,wrong,other,stops,tx,won_tx = [],[],[],[],[],[]
        for i in range(len(ARMS)):
            step = max(j for j,t in enumerate(reached) if t[i+1]>=0)
            goal,pick = reached[step][0],reached[step][i+1]
            kind = action_type(block[step][1],pick)
            good = goal>0 and goal==pick
            if good:
                assert step+1==depth and kind%4==3
            wins.append(good)
            stops.append(kind==0)
            wrong.append(kind%4==3 and not good)
            other.append(kind%4 in (1,2))
            tx.append(kind==7 and not good)
            won_tx.append(kind==7 and good)
        assert all(sum(s)==1 for s in zip(wins,wrong,other,stops))
        for label,value in [('all',wins),('wrong_call',wrong),('unknown',other),
                            ('stopped',stops),('wrong_transaction',tx),('matched_transaction',won_tx)]:
            add(label,value)
        if o['new']:
            add('unseen',wins)
        if depth==1:
            add('direct',wins)
        else:
            add('with_intervention',wins)
        if depth>=3:
            add('long',wins)
            add('long_first',[o['target']>0 and r[a]==o['target'] for a in ARMS])
            if o['new']:
                add('long_unseen',wins)
            if block[-1][1]['target']>0:
                add('long_available_first',[r[a]==o['target'] for a in ARMS])
        openings.append((r,o,wins))
    assert q.sha(binary(paths))==meta['live'] and sum(map(len,paths))==meta['positions']
    stats = {}
    for k,values in samples.items():
        x = np.array(values,dtype=int)
        stats[k] = dict(n=len(x),totals=x.sum(0).tolist(),longer_vs_immediate=paired(x[:,2]-x[:,1]),
                        longer_vs_prior=paired(x[:,2]-x[:,0]),longer_vs_replaced=paired(x[:,2]-x[:,3]))
    if split=='soda':
        return stats
    prior = q.load(c.HERE/'results.json')[split]
    for k,old in [('all','all'),('wrong_call','wrong_call'),('with_intervention','one_or_more'),
                  ('long','two_or_more'),('long_first','earned_first_on_long')]:
        assert stats[k]['totals'][0]==prior[old]['totals'][1]
    def forecast(group):
        out = dict(n=len(group))
        out['method'] = sum(x['destination']>0 and x['predicted']==x['destination'] for x,_,_ in group)
        out['missing_method'] = sum(x['destination']==0 for x,_,_ in group)
        out['absent_fields'] = sum(x['absent_later'] for x,_,_ in group)
        out['gold_fields'] = sum(x['later'].bit_count()+x['absent_later'] for x,_,_ in group)
        for arm in ('immediate','remaining'):
            exact = both = first = complete = hits = predicted = 0
            for x,old,wins in group:
                p = x[arm+'_fields']
                hits += (p&x['later']).bit_count()
                predicted += p.bit_count()
                if x['absent_later']==0 and p==x['later']:
                    exact += 1
                    if x['destination']>0 and x['destination']==x['predicted']:
                        both += 1
                        first += int(old['target']>0 and x[arm]==old['target'])
                        complete += int(wins[ARMS.index(arm)])
            out[arm] = dict(exact=exact,method_and_set=both,then_first=first,then_complete=complete,
                            hits=hits,predicted=predicted)
        for a in ARMS:
            issued = relevant = entire = 0
            for x,_,_ in group:
                ask = x['ask_'+a]
                issued += int(bool(ask))
                relevant += int(bool(ask) and ask & x['later']==ask)
                entire += int(bool(ask) and ask==x['later'] and not x['absent_later'])
            out['ask_'+a] = dict(issued=issued,subset=relevant,entire=entire)
        return out
    stats['forecast'] = dict(all=forecast(openings),
                              requested=forecast([row for row in openings if row[0]['later'] or row[0]['absent_later']]),
                              long=forecast([row for row in openings if row[1]['depth']>=3]),
                              long_requested=forecast([row for row in openings if row[1]['depth']>=3 and
                                                       (row[0]['later'] or row[0]['absent_later'])]))
    return stats


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    book = q.load(SEALED)
    assert book['fit']==q.sha(BOOK.read_bytes()) and book['design']==PLAN and book['arms']==list(ARMS)
    result = dict(design=PLAN,arms=list(ARMS),sealed=q.sha(SEALED.read_bytes()))
    for split in SPLITS:
        meta = book[split]
        ref = q.load(c.HERE/'results.json')[split]
        old = rows_from('matched-interventions-'+split,ref['manifest'],HEADER)
        name = 'remaining-questions-'+split
        if verify:
            digest = q.load(RESULT)[split]['manifest']
        else:
            raw = list(records(split,meta,old))
            aggregate(split,meta,[dict(zip(KEYS,line,strict=True)) for line in raw],old)
            digest = publish('toolVSS/'+name+'-v1',KEYS,raw)
        stats = aggregate(split,meta,rows_from(name,digest,KEYS),old)
        result[split] = dict(stats,manifest=digest)
        print(split,{k:v['totals'] for k,v in stats.items() if 'totals' in v},flush=True)
    if verify:
        assert result==q.load(RESULT)
    else:
        RESULT.write_text(json.dumps(result,indent=2)+'\n')
