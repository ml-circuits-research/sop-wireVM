"""Measure latent assignment coverage after the main evaluation has been frozen."""
import argparse
from collections import Counter
from itertools import groupby
import json
from multiprocessing import get_context
import torch
from transition_scores import q,HERE,rows_from,HEAD,sealed,publish
from wirevm.tools.joint_transition import bind

KEYS = ('dialogue','turn','wrong','omissions','replacements','extra','absent')
PLAN = q.sha((HERE/'coverage.md').read_bytes())


@torch.inference_mode()
def audit(task):
    n,steps = task
    prefix = []
    core = q.policy.base.policy
    machine = core.dialogue.interpreter
    result = []
    for j,(text,obs) in enumerate(q.ds[n]):
        if obs:
            proposals = steps[(j-1)//2][2]
            method,gold = obs[:2]
            for name,args,full,transaction,local in proposals:
                if tuple(name)!=method or args==gold:
                    continue
                contract = q.methods[method]
                d,_ = bind(q.policy,prefix,machine.context(prefix),contract,local)
                assert args==d.values and full==d.complete and transaction==contract.transactional
                missing = sum(v!=args.get(k) and not any(a.value==v for a in d.projection.grid[k])
                              for k,v in gold.items())
                omitted = len(gold.keys()-args.keys())
                replaced = sum(args[k]!=gold[k] for k in args.keys() & gold.keys())
                extra = len(args.keys()-gold.keys())
                changed = omitted+replaced+extra
                assert changed>0 and missing<=omitted+replaced
                result.append((n,j-1,changed,omitted,replaced,extra,missing))
        prefix.append((text,q.syntax[text],obs))
    return result


def summary(split,ref,rows):
    diff = {(r['dialogue'],r['turn']):r for r in rows}
    assert len(diff)==len(rows)
    steps = rows_from('joint-transition-'+split,ref['manifest'],HEAD)
    paths,calls,first = Counter(),Counter(),Counter()
    structure = Counter()
    for n,series in groupby(steps,lambda r:r['dialogue']):
        highest = 0
        failed = False
        for s in series:
            y = s['target']
            status = 0
            if y==1:
                if not s['nominated']:
                    status = 3
                else:
                    a = diff.pop((n,s['turn']))
                    status = 2 if a['absent'] else 1
                    if status==1:
                        group = ('extra_only' if a['extra']==a['wrong'] else 'replace_only'
                                 if a['replacements']==a['wrong'] else 'omitted_only'
                                 if a['omissions']==a['wrong'] else 'mixed')
                        structure[group] += 1
            what = ('ready','other_combination','missing_value','missing_method')[status]
            if y:
                calls[what] += 1
            if not failed and y!=s['serial_index']:
                failed = True
                first[what if y else 'extra_call'] += 1
            highest = max(highest,status)
        paths[('ready','other_combination','missing_value','missing_method')[highest]] += 1
    assert not diff and paths['ready']==ref['ceiling']['all']
    assert calls['ready']==ref['ceiling']['all_calls']['available']
    assert sum(first.values())==ref['dialogues']-ref['complete']['totals'][0]
    ceilings = dict(frozen=paths['ready'],with_grid=paths['ready']+paths['other_combination'],
                    with_all_values=ref['dialogues']-paths['missing_method'])
    return dict(paths=paths,calls=calls,first_error=first,structure=structure,ceilings=ceilings)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'coverage.json'
    report = dict(protocol=PLAN)
    torch.set_num_threads(1)
    for split in ('dev','test'):
        tag = 'joint-coverage-'+split
        ref = q.load(HERE/'results.json')[split]
        if args.verify:
            digest = q.load(path)[split]['manifest']
            rows = rows_from(tag,digest,KEYS)
        else:
            data,_ = sealed(split)
            q.setup(split)
            with get_context('fork').Pool(16) as pool:
                raw = [r for batch in pool.map(audit,data,chunksize=12) for r in batch]
            rows = [dict(zip(KEYS,r,strict=True)) for r in raw]
        result = summary(split,ref,rows)
        if not args.verify:
            digest = publish('toolVSS/'+tag+'-v1',KEYS,raw)
            assert rows_from(tag,digest,KEYS)==rows
        result['manifest'] = digest
        print(split,result,flush=True)
        report[split] = result
    if args.verify:
        assert report==q.load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
