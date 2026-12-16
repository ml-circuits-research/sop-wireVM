"""What the existing full call logs can certify with recorded user messages."""
from multiprocessing import get_context
import json
import torch
from replay_budget import HERE,STORE,q,r,ConditionalReads,rows_from


# End: 0 exact, 1 incorrect operation, 2 missing operation.
# Detail: 0 none, 1 off schedule, 2 method, 3 optional omission only,
# 4 optional addition only, 5 other arguments.
FIELDS=('end','detail','matched','due_write')
HEADER=('dialogue','calls','writes','first_write',*(tag+'_'+k for tag in ('base','package') for k in FIELDS))


def detail(predicted,target,methods):
    if not target:
        return 1
    method,args=predicted
    if method!=target[0]:
        return 2
    expected=target[1]
    diff=args.keys()^expected.keys()
    if (diff and diff<=set(methods[method].optional)
          and all(args[k]==expected[k] for k in args.keys()&expected.keys())):
        if args.keys()<expected.keys():
            return 3
        if args.keys()>expected.keys():
            return 4
    return 5


def replay(uid,base):
    history=[]
    count=0
    turns=q.ds[uid]
    for i in range(0,len(turns),2):
        text=turns[i][0]
        history.append((text,q.syntax[text],None))
        if base:
            item=prior[uid][i//2][1][0][0]
            pred=(tuple(item[0]),item[1]) if item else None
        else:
            d=actor.propose(history)
            pred=(d.projection.contract.name,d.values) if d else None
            assert not pred or not q.methods[pred[0]].transactional
        target=turns[i+1][1]
        if pred!=(target[:2] if target else None):
            write=int(bool(target) and q.methods[target[0]].transactional)
            if pred is None:
                return 2,0,count,write
            return 1,detail(pred,target,q.methods),count,write
        count+=int(bool(pred))
        history.append(('',None,(*pred,target[2]) if pred else None))
    return 0,0,count,0


@torch.inference_mode()
def one(uid):
    calls=[q.methods[op[0]].transactional for _,op in q.ds[uid] if op]
    a=replay(uid,True)
    b=replay(uid,False)
    assert b[0]==record[uid]['outcome'] and b[2]==record[uid]['exact_calls']
    return uid,len(calls),sum(calls),int(calls[0]),*a,*b


def panel(split):
    global prior,record,actor
    r.names.setup(split)
    old=q.load(HERE.parent/'request_on_path/risk-frozen.json')
    assert old['arms'][0]=='retained'
    data=(STORE.parent/'request-on-path'/(split+'-risk.json')).read_bytes()
    assert q.sha(data)==old[split]['sha256']
    assert q.sha(json.dumps(list(q.ds)).encode())==old[split]['order']
    prior=dict(zip(q.ds,json.loads(data),strict=True))
    meta=q.load(r.PARENT)
    chk=rows_from('conditional-reads-'+split,meta[split]['manifest'],
                  ('dialogue','reached','exact_calls','outcome'))
    record={row['dialogue']:row for row in chk}
    path=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(path.read_bytes())==meta['file']['sha256']
    actor=ConditionalReads.load(path,q.policy,r.names.syntax.__getitem__)
    with get_context('fork').Pool(12) as pool:
        rows=pool.map(one,q.ds,chunksize=5)
    ref=q.load(HERE.parent/'request_on_path/risk-results.json')[split]
    assert sum(row[4]==0 for row in rows)==ref['hidden']['totals'][0]
    assert sum(row[4]==1 for row in rows)==ref['hidden_wrong']['totals'][0]
    blob=json.dumps(rows,separators=(',',':')).encode()
    (STORE/(split+'-calls.json')).write_bytes(blob)
    return dict(n=len(rows),sha256=q.sha(blob),previous=old[split]['sha256'],package=meta['file']['sha256'])


if __name__=='__main__':
    torch.set_num_threads(1)
    result={}
    for split in ('dev','test'):
        result[split]=panel(split)
        print(split,result[split],flush=True)
    (HERE/'calls.json').write_text(json.dumps(result,indent=2)+'\n')
