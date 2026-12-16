"""Distinguish logged episode bindings from reproductions reconstructed on another compatible board."""
from fail_panel import *
from collections import defaultdict, Counter


def collect():
    cx=db()
    logged={x[0] for x in cx.execute('select task from attempted')}
    entries=defaultdict(list)
    for e in read(HOME/'replayed-errors.json.gz'):
        blob,t=cx.execute('select b.data,e.turn from example e join episode b on b.n=e.ep where e.idx=?',
                          (e['idx'],)).fetchone()
        _,_,r=initial(blob,t)
        uid=key([r['source'],r['session'],r['turn'],e['text'],r['calls']])
        source=('expansion' if e['kind']=='expanded' else
                'logged' if e['task'] in logged else 'representative')
        entries[uid].append((source,e['reason']))
    prior={r['case_id']:r for r in existing('reader-origins')}
    rows=defaultdict(list)
    counts=defaultdict(Counter)
    for module in ['reader-cases','reader-observations']:
        for r in existing(module):
            if r['reader']!='rvss':continue
            uid=r['case_id']
            sources=entries[uid]
            assert sources
            # The early expansion recorded an exact board even before distinct attempts logged theirs.
            binding,reason=min(sources)
            counts[module][binding]+=1
            if r['original_check']=='ok':counts[module]['replay_passed']+=1
            if uid in prior:
                assert prior[uid]['binding']==binding and prior[uid]['panel']==module
                continue
            rows[module].append([uid,module,binding,reason])
    print(dict(counts))
    append_modules('reader-origins',['case_id','panel','binding','logged_reason'],rows)


if __name__=='__main__':collect()
