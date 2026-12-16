"""Evaluate the sealed decisions using the same prefixes, references and first-error rule."""
import argparse
import json
import numpy as np

from bounds import HERE, STORE, PARENT, q
from freeze_changes import ORDER, GROUPS, VIEWS, MODES, SEEDS, PLAN, pack
from ledger import PREFIX, rows_from, publish
from assess import report, contrast

ITEMS = ('hidden','visible','move','silent_move')
HEADER = (PREFIX + tuple(n+'_'+k for n in ORDER for k in ITEMS)
          + tuple(n+'_offered' for n in ORDER))
BASE = ('previous_hidden','previous_visible','previous_move','previous_silent_move')


def load_sealed(info,split,view):
    assert info['plan']==PLAN and info['order']==list(ORDER)
    assert info['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert info['parent']==q.sha((PARENT/'frozen.json').read_bytes())
    meta = info[split][view]
    path = STORE/meta['file']
    assert q.sha(path.read_bytes())==meta['sha256']
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def evaluate(record,call,opening):
    proposals,actions,silent = record
    assert len(actions)==len(silent)==len(ORDER)
    for i,(full,read) in enumerate(actions):
        assert not read or read==full>=2
        offered = int(call is not None and any((tuple(k),opts[i])==call[:2] for k,_,_,opts in proposals))
        idle = -1 if opening else silent[i]
        code,move = 0,idle
        if full>=2:
            name,tx,direction,options = proposals[full-2]
            assert options[i] is not None and not (tx and read)
            exact = call is not None and (tuple(name),options[i])==call[:2]
            code = 1+int(exact)+2*int(tx)+5*int(read>0)
            move = -1 if opening else 1 if direction is None else direction
        yield code,move,idle,offered


def records(split,info):
    ref = q.load(PARENT/'results.json')[split]
    previous = iter(rows_from('earned-operations-'+split,ref['manifest'],PREFIX+BASE))
    ds = dict(q.source(split)[1]) if split!='soda' else {}
    panels = [load_sealed(info,split,v) for v in VIEWS]
    count = 0
    for ordinal,((uid,hidden),(other,visible)) in enumerate(zip(*panels,strict=True)):
        assert uid==other
        key = str(ordinal) if split=='soda' else uid
        opening = True
        for j,(blind,full) in enumerate(zip(hidden,visible,strict=True)):
            row = next(previous)
            assert (row['dialogue'],row['turn'])==(key,j*2)
            call = ds[uid][2*j+1][1] if ds else None
            assert bool(call)==bool(row['due'])
            a,b = [list(evaluate(r,call,opening)) for r in (blind,full)]
            assert a[0][3]==int(row['availability']==2)
            if j==0:
                assert a==b
            summary = tuple(n for x,y in zip(a,b,strict=True) for n in (x[0],*y[:3]))
            assert summary[:4]==tuple(row[k] for k in BASE),(key,j,summary[:4],tuple(row[k] for k in BASE))
            yield (*[row[k] for k in PREFIX],*summary,*[x[3] for x in a])
            opening = opening and not call
            count+=1
    assert next(previous,None) is None and count==info[split]['hidden']['turns']


def opportunity(rows):
    uid = np.array([r[0] for r in rows])
    starts = np.r_[0,1+np.flatnonzero(uid[1:]!=uid[:-1])]
    due = np.array([r[2] for r in rows],bool)
    offered = np.array([r[-len(ORDER):] for r in rows],bool)
    assert not offered[~due].any()
    previous = offered[:,:1]
    assert np.all(np.add.reduceat(due,starts)>0)
    first = np.zeros(len(due),bool)
    first[np.minimum.reduceat(np.where(due,np.arange(len(due)),len(due)),starts)] = True
    full = np.logical_and.reduceat(~due[:,None]|offered,starts)
    gain = np.add.reduceat(offered.astype(int)-previous,starts,axis=0)
    return dict(calls=int(due.sum()),offered=offered.sum(0).tolist(),
                added=(offered&~previous).sum(0).tolist(),lost=(previous&~offered).sum(0).tolist(),
                first=offered[first].sum(0).tolist(),later=offered[due&~first].sum(0).tolist(),
                possible_paths=full.sum(0).tolist(),
                relative_vs_previous=contrast(gain[:,GROUPS[2]].mean(1)),
                relative_vs_pooled=contrast(gain[:,GROUPS[2]].mean(1)-gain[:,GROUPS[1]].mean(1)))


def measure(split,rows):
    result = report(split,(r[:-len(ORDER)] for r in rows),names=ORDER,groups=GROUPS,
                    modes=('previous',*MODES),online=True,unrestricted=True)
    if split!='soda':
        result['opportunities'] = opportunity(rows)
        a = result['read']['change']['relative_vs_previous']
        result['passed'] = bool(a['hidden'][0]>0 and a['balance'][0]>0 and a['hidden_tx'][0]<=0)
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    frozen = q.load(HERE/'frozen.json')
    info = dict(protocol=PLAN,order=('previous',*MODES),seeds=SEEDS,frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in pack.SPLITS:
        name = 'operation-changes-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
        else:
            rows = list(records(split,frozen))
            measure(split,rows)
            digest = publish('toolVSS/'+name+'-v1',HEADER,rows)
        loaded = rows_from(name,digest,HEADER)
        info[split] = dict(measure(split,[tuple(r[k] for k in HEADER) for r in loaded]),manifest=digest)
        for policy in ('read','all'):
            print(split,policy,info[split][policy]['mean'],flush=True)
    info['keep'] = all(info[s]['passed'] for s in ('dev','test'))
    if args.verify:
        assert json.loads(json.dumps(info))==q.load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
