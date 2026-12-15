"""Each path receives a result only when the corresponding operation was proposed."""
from collections import Counter
from multiprocessing import get_context
import argparse
import json
import torch
from menu_audit import HERE,OUT,source,read,load,sha,Interpreter,BASE,networks
from wirevm.tools.argument_sources import Dialogue
from wirevm.tools.catalog_model import CatalogModel
from wirevm.tools.operation_path import PathPolicy
from scorecard import rows_from,publish,ARMS,stats,PAIRS,np

WEIGHTS = HERE.parents[1]/'models/toolVSS/destination.npz'
KEY = ('dialogue','operations','local','steps')
MEASURES = ('through','replayed','failure')
HEADER = KEY+tuple(a+'_'+k for a in ARMS for k in MEASURES)
REASON = ('complete','extra','missing','method','arguments')


def mismatch(proposed,observed):
    if not observed:
        return int(bool(proposed))
    if not proposed:
        return 2
    if proposed[0]!=observed[0]:
        return 3
    return 4 if proposed[1]!=observed[1] else 0


def replay(n):
    turns = ds[n]
    prefix = []
    alive = {0,1}
    count = 0
    ends = {}
    for i in range(0,len(turns),2):
        user = turns[i][0]
        prefix.append((user,syntax[user],None))
        proposals = policy.choose(prefix)
        text,obs = turns[i+1]
        for a in list(alive):
            why = mismatch(proposals[a],obs)
            if why:
                ends[a] = (i//2,count,why)
                alive.remove(a)
        if not alive:
            break
        chosen = proposals[min(alive)]
        assert all(proposals[a]==chosen for a in alive)
        result = None
        if chosen:
            count += 1
            result = (*chosen,obs[2])
        prefix.append((text,syntax[text],result))
    for a in alive:
        ends[a] = (len(turns)//2,count,0)
    # These strata are computed only after the path is closed.
    services = [c[0][0] for _,c in turns if c]
    local = sum(x==y for x,y in zip(services,services[1:]))
    return n,len(services),local,len(turns)//2,*ends[0],*ends[1]


def execute(split):
    global ds,syntax,policy
    schema,pairs = source(split)
    syntax,info = read(pairs)
    assert info==load(HERE/(split+'.json'))['inputs']
    ds = dict(pairs)
    machine = Dialogue(Interpreter(schema,BASE,*networks(),year=2019),schema)
    policy = PathPolicy(schema,CatalogModel.load(WEIGHTS),machine)
    with get_context('fork').Pool(12) as pool:
        return pool.map(replay,ds,chunksize=10)


def results(rows):
    x = {k:np.asarray([r[k] for r in rows]) for k in HEADER}
    complete = np.column_stack([x[a+'_failure']==0 for a in ARMS])
    matched = np.column_stack([x[a+'_replayed'] for a in ARMS])
    ops = x['operations']
    result = stats(x['dialogue'],{name:(mask,complete[:,:,None]) for name,mask in [
        ('all',ops>=0),('single',ops==1),('multiple',ops>=2),('local',x['local']>0)]},ARMS,PAIRS)
    result['operations'] = int(ops.sum())
    result['matched'] = matched.sum(0).tolist()
    result['first'] = (matched>0).sum(0).tolist()
    for a in ARMS:
        failed = x[a+'_failure']
        assert np.all((failed==0)==(x[a+'_through']==x['steps']))
        result[a] = {name:int((failed==j).sum()) for j,name in enumerate(REASON)}
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    torch.set_num_threads(1)
    path = HERE/'path.json'
    report = dict(protocol=sha((HERE/'path.md').read_bytes()),catalog=sha(WEIGHTS.read_bytes()))
    assert report['catalog']==load(HERE.parent/'first_operation/replay.json')['sha256']
    for split in ('dev','test'):
        tag = 'operation-path-'+split
        if check:
            digest = load(path)[split]['manifest']
        else:
            data = execute(split)
            digest = publish('toolVSS/'+tag+'-v1',HEADER,data)
        rows = rows_from(tag,digest,HEADER)
        if not check:
            assert data==[tuple(r[k] for k in HEADER) for r in rows]
        info = results(rows)
        info['manifest'] = digest
        print(split,info,flush=True)
        report[split] = info
    if check:
        assert report==load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
