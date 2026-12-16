"""Verify reached decisions and count changes by the first divergence in each dialogue."""
import argparse
from collections import Counter
import json
from itertools import groupby

from hidden import rows_from, publish, HEAD, PARENT
from measure import paired
from replay_observed import ARMS, HERE, STORE, PLAN, pack, q
from score_focus import summary

HEADER = ('dialogue','turn') + tuple(k+'_'+arm for k in ('visible','move','hidden') for arm in ARMS) + (
    'target','index_retained','index_observed')


def code(index,target,transaction):
    return 0 if index<2 else 1+int(index==target)+2*int(transaction)


def records(split,ref):
    frozen = q.load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and frozen['fit']==q.sha((HERE/'fit.json').read_bytes())
    meta = frozen[split]
    blob = (STORE/(split+'-decisions.json')).read_bytes()
    assert meta['sha256']==q.sha(blob) and frozen['arms']==list(ARMS)
    assert meta['archive']==q.sha((pack.HERE/(split+'.json')).read_bytes())
    visible,shadow = json.loads(blob)
    _,groups = pack.arrays(split)
    assert meta['order']==q.sha(json.dumps([u for u,_ in groups]).encode())
    old = iter(ref)
    votes = iter(visible)
    for ordinal,((uid,series),branch) in enumerate(zip(groups,shadow,strict=True)):
        name = str(ordinal) if split=='soda' else uid
        assert 1<=len(branch)<=len(series)
        for j,(move,serial,methods) in enumerate(series):
            row = next(old)
            assert (name,2*j)==(row['dialogue'],row['turn'])
            indices = next(votes)
            assert indices[0]==row['scores_index']
            act,direction = [],[]
            for i in indices:
                k = move if not serial or row['opening'] else 0
                tx = 0
                if i>=2:
                    _,_,complete,tx,local = methods[i-2]
                    assert complete
                    k = -1 if row['opening'] else 1 if local is None else local
                act.append(code(i,row['target'],tx))
                direction.append(k)
            if j<len(branch):
                ids,flags,target = branch[j]
                assert bool(target)==bool(row['target'])
                hidden = [code(i,target,flag) for i,flag in zip(ids,flags,strict=True)]
                if not j:
                    assert hidden==act and ids==indices and target==row['target']
            else:
                hidden,ids,target = [-1,-1],[-1,-1],-1
            yield name,2*j,*act,*direction,*hidden,target,*ids
    assert next(votes,None) is next(old,None) is None


def obstacles(split,rows,score):
    # The index of the reference can depend on the visible observations.
    hist = {a:Counter() for a in ARMS}
    transactions = {a:Counter() for a in ARMS}
    first,choices = [],[]
    for _,it in groupby(rows,lambda r:r['dialogue']):
        steps = list(it)
        reached_first,ends = [],[]
        for a in ARMS:
            matched = 0
            for r in steps:
                action = r['index_'+a]
                y = r['target']
                assert min(action,y)>=0
                c = r['hidden_'+a]
                assert code(action,y,c>=3)==c
                if y>=2 and y==action:
                    matched += 1
                elif y or action>=2:
                    stage = 'later_' if matched else 'first_'
                    reason = ('early' if not y else 'missing' if y==1 else 'offered')
                    outcome = 'wrong' if action>=2 else 'wait' if action==0 else 'unavailable'
                    hist[a][stage+reason+'_'+outcome] += 1
                    if c==3:
                        transactions[a][stage+reason] += 1
                    break
            else:
                hist[a]['complete'] += 1
            reached_first.append(int(matched>0))
            ends.append(matched)
        first.append(reached_first)
        choices.append(ends)
    assert [h['complete'] for h in hist.values()]==score['hidden']['totals']
    assert [sum(col) for col in zip(*choices)]==score['hidden_calls']['totals']
    totals = [sum(col) for col in zip(*first)]
    bound = q.load(HERE.parent/'combined_evidence'/'reach.json')[split]['original']
    assert max(score['hidden']['totals'])<=bound
    assert [sum(c.values()) for c in transactions.values()]==score['hidden_tx']['totals']
    return dict(breakdown=hist,wrong_transactional=transactions,first_call=totals,
                first_effect=paired([b-a for a,b in first]),
                attainable=bound)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    path = HERE/'results.json'
    obj = dict(protocol=PLAN,arms=list(ARMS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in pack.SPLITS:
        old = rows_from('joint-transition-'+split,q.load(PARENT/'results.json')[split]['manifest'],HEAD)
        tag = 'observed-history-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
        else:
            raw = list(records(split,old))
            rows = [dict(zip(HEADER,r,strict=True)) for r in raw]
            preview = summary(split,old,rows,arms=ARMS)
            if split!='soda':
                obstacles(split,rows,preview)
            digest = publish('toolVSS/'+tag+'-v1',HEADER,raw)
        rows = rows_from(tag,digest,HEADER)
        if not args.verify:
            assert raw==[tuple(r[k] for k in HEADER) for r in rows]
        stats = summary(split,old,rows,arms=ARMS)
        if split!='soda':
            stats.update(obstacles(split,rows,stats))
        obj[split] = dict(stats,manifest=digest)
        print(split,{k:v['totals'] for k,v in stats.items() if isinstance(v,dict) and 'totals' in v})
    if args.verify:
        assert obj==q.load(path)
    else:
        path.write_text(json.dumps(obj,indent=2)+'\n')
