"""Standalone check of the selected first fit with isolated support signals."""
import argparse
import json
import numpy as np
from linked_live import make, attach, ARCHIVE as SOURCE
from streams import PATH, ROOT, sha, key

ARCHIVE = SOURCE.with_name('provenance.npz')
OUT = PATH/'provenance'


def build(report):
    seed = report['seeds'][0]
    weights = OUT/f'linked-{seed}.npz'
    notes = (OUT/'fit.json').read_bytes()
    assert sha(notes)==report['hashes']['fits']
    assert sha(weights.read_bytes())==json.loads(notes)['fits'][str(seed)]['sha256']
    assert sha(SOURCE.read_bytes())==json.loads((ROOT/'linked-live.json').read_text())['sha256']
    with np.load(SOURCE,allow_pickle=False) as control, np.load(weights,allow_pickle=False) as net:
        np.savez_compressed(ARCHIVE, **dict(net), vocabulary=control['vocabulary'])


def check(report, split):
    raw = (OUT/(split+'.json')).read_bytes()
    assert sha(raw)==report['hashes'][split]
    frozen = json.loads(raw)
    goals = frozen['decisions'][str(report['seeds'][0])]['isolated']
    s,maps,rows = make(split,quote=True,weights=ARCHIVE,isolate=True)
    assert frozen['keys']==[list(key(r)) for r in rows]
    spoken, calls = 0,0
    for r, expected in zip(rows,goals,strict=True):
        prompt=attach(s,maps,r)
        delivered=s.ask(prompt)['grounded']
        assert list(s.proposed)==expected
        assert len(s.calls)==4*len(expected)*delivered
        assert bool(s.bot.history)==delivered
        if delivered:
            assert s.bot.evidence==(s.source,s.proposed)
        calls+=len(s.calls)
        spoken+=delivered
    scores=report['results'][split]
    assert spoken==sum(scores[area][metric]['counts']['isolated'][0] for area,metric in
                       [('requests','correct'),('requests','wrong'),('empty','spoken')])
    return dict(checked=len(rows),spoken=spoken,calls=calls)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--build',action='store_true')
    p.add_argument('--split',choices=['dev','test'],default='dev')
    p.add_argument('--index',type=int,default=0)
    p.add_argument('--ask')
    args=p.parse_args()
    dest=ROOT/'provenance-live.json'
    if args.build:
        report=json.loads((ROOT/'provenance.json').read_text())
        build(report)
        results=dict(bytes=ARCHIVE.stat().st_size,sha256=sha(ARCHIVE.read_bytes()),
                     results={s:check(report,s) for s in ('dev','test')})
        print(results)
        dest.write_text(json.dumps(results,indent=2)+'\n')
    else:
        assert sha(ARCHIVE.read_bytes())==json.loads(dest.read_text())['sha256']
        session,maps,rows=make(args.split,quote=True,weights=ARCHIVE,isolate=True)
        prompt=attach(session,maps,rows[args.index])
        result=session.ask(args.ask or prompt)
        print(args.ask or prompt)
        print(session.proposed)
        print(result.get('text') or result['reason'])
