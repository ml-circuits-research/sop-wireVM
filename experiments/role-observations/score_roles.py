"""Autonomous dev evaluation on the same ordered sessions as the original paired run."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import subprocess
from queue import SimpleQueue
from time import monotonic
from zipfile import ZipFile

from domains import category
from evaluate import tests
from extend import save
from measure import key, selected
from report import BASE
from role_data import read, check
from prepare_roles import HERE, EDITION, NODE, sha, send

CONTROL = read(HERE/'control-roles.json')


def header(path):
    with ZipFile(path) as z:
        assert z.namelist()==['manifest.json','weights']
        h=json.loads(z.read('manifest.json'))
    assert h['variant']=='twice'
    return h


def control(mode):
    spec, root=selected('twice-'+mode)
    pins=CONTROL[mode]
    for name,digest in pins.items():
        check(root/name,digest)
    check(BASE/'preview/manifest.json',CONTROL['manifest'])
    check(BASE/'packed.json',CONTROL['packed'])
    check(Path(spec['path']),spec['sha256'])
    assert spec['dataset']==EDITION['sourceMenu']
    h=header(spec['path'])
    assert h['mode']==mode and h['dataset']==spec['dataset']
    return root,dict(**spec,arm='control',mode=mode,roles=h['roles'],split='train')


def candidate(path,record,split):
    check(path,record['archive'])
    assert record['variant']=='twice'
    return dict(mode=record['model'],dataset=EDITION['dataset'],roles=record['spec']['roles'],
                path=str(path),sha256=record['archive'],arm='roles',split=split)


@contextmanager
def evaluator(spec):
    p=subprocess.Popen([*NODE,str(HERE/'evaluate-roles.mjs'),json.dumps(spec)],
                       stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        p.stdout.close()
        if p.wait()!=0:
            raise RuntimeError('JS effect evaluator failed')


def run_jobs(spec,jobs,workers):
    available=SimpleQueue()
    def score(groups):
        node=available.get()
        try:
            return groups,send(node,groups)
        finally:
            available.put(node)
    with ExitStack() as opened:
        for _ in range(workers):
            available.put(opened.enter_context(evaluator(spec)))
        with ThreadPoolExecutor(workers) as pool:
            yield from pool.map(score,jobs)


def dev_jobs():
    for panel,groups in tests('typed','dev'):
        assert not panel
        assert all(r['split']=='dev' for g in groups for r in g)
        yield groups


def align(root,batches):
    with (root/'development.jsonl').open() as previous:
        for groups,hits in batches:
            for i,group in enumerate(groups):
                for j,r in enumerate(group):
                    if r.get('example')=='context':
                        continue
                    old=json.loads(next(previous))
                    domain='supplement' if r.get('module') else category(r)[0]
                    assert (key(r),r['text'],domain)==(key(old),old['text'],old['domain'])
                    social=len(old['gold_calls'])==1 and old['gold_calls'][0]['type']=='tool.dialog-reply'
                    result=dict(source=r.get('source'),session=r['session'],turn=r['turn'],domain=domain,
                                social=social,control=old['ok'],first_reference=old['gold_calls'][0]['type'])
                    if hits is not None:
                        ok,flag,content=hits[i][j]
                        assert flag is social and type(ok) is bool and type(content) is bool
                        result.update(ok=ok,content=content)
                    yield result
                assert hits is None or len(hits[i])==len(group)
            assert hits is None or len(hits)==len(groups)
        assert not previous.readline()


def totals(rows):
    stats=defaultdict(Counter)
    for row in rows:
        names=['all',row['domain'],row['first_reference']]
        if row['domain']!='supplement':
            names.extend(['ordinary','catalog' if row['social'] else 'without_catalog'])
        a,b=row['control'],row['ok']
        for name in names:
            stats[name].update(total=1,success=int(b),control=int(a),content=int(row['content']),
                               wins=int(b and not a),losses=int(a and not b))
    return dict(stats)


def validate(record,path):
    start=monotonic()
    mode=record['model']
    root,_=control(mode)
    spec=candidate(path/'model.zip',record,'dev')
    trace=path/'development.jsonl'
    target=path/'development.json'
    pins=dict(epoch=record['epoch'],archive=record['archive'],training=sha(path/'training.json'),
              control=CONTROL[mode]['development.jsonl'],dataset=spec['dataset'])
    if target.exists():
        report=read(target)
        assert all(report[k]==v for k,v in pins.items())
        check(trace,report['trace'])
    else:
        workers=int(os.getenv('EVALUATORS','12'))
        print('wirevm evaluating',mode,path,flush=True)
        partial=trace.with_suffix('.partial')
        batches=run_jobs(spec,dev_jobs(),workers)
        with partial.open('w') as out:
            for i,row in enumerate(align(root,batches),1):
                out.write(json.dumps(row,separators=(',',':'))+'\n')
                if i%4000==0:
                    print('wirevm evaluated',mode,i,round(monotonic()-start),flush=True)
        partial.replace(trace)
        report=dict(**pins,trace=sha(trace),workers=workers,seconds=monotonic()-start)
    with trace.open() as result:
        groups=totals(map(json.loads,result))
    assert report.setdefault('groups',groups)==groups
    assert groups['all']['total']==20604 and groups['ordinary']['total']==19703
    reference=read(root/'development.json')['groups']
    for name in ('all','dialog','draw','supplement','ordinary','catalog','without_catalog'):
        assert groups[name]['total']==reference[name]['total']
        assert groups[name]['control']==reference[name]['success']
        assert groups[name]['success']-groups[name]['control']==groups[name]['wins']-groups[name]['losses']
    if not target.exists():
        save(target,report)
    print('evaluated',path,groups['all']['success'],round(report['seconds'],1),flush=True)
    return report
