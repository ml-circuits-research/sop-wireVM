"""Intervene on a previous binding, then ask the same question in both table orders."""
from collections import Counter
import json
import re

from linked_live import make
from live import make as base
from measure import compare
from score_automatic import reference
from source import files, text
from streams import ROOT, PATH, key, sha
from wirevm.tools.dialogue import assertion
from wirevm.tools.effects import revealed, lookup


def paired(o, prior, axes, gold):
    fields = tuple(gold)
    visible, rows = o['visible'], o['rows']
    if not gold or lookup(axes, rows, visible, fields) != gold:
        return
    for k, vals in sorted(visible):
        if k in gold or len(vals) != 1:
            continue
        before, = vals
        pattern = re.compile(r'(?<!\w)'+re.escape(before)+r'(?!\w)', re.I)
        if pattern.search(o['utterance']) or len(pattern.findall(prior)) != 1:
            continue
        others = [(f,vs) for f,vs in visible if f != k]
        for value in sorted({r[k] for r in rows if r.get(k)}-{before}):
            if re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)', o['utterance'], re.I):
                continue
            updated = pattern.sub(lambda _:value, prior)
            observed = revealed(rows,axes,updated)
            if observed != tuple(sorted(others+[(k,(value,))])):
                continue
            alternate = lookup(axes,rows,observed,fields)
            if alternate and alternate != gold:
                return (visible,gold),(observed,alternate),tuple(others)


def run(split):
    before = {}
    for _,name,group in files((split,)):
        if name != 'schema.json':
            for d in group:
                for i,t in enumerate(d['turns']):
                    if t['speaker']=='SYSTEM':
                        before[d['dialogue_id'],i+1]=text(t)
    old, old_maps, rows = base(split,'boolean')
    new, maps, linked_rows = make(split)
    assert linked_rows == rows
    seen, refs = reference(split)
    cases, surfaces = [],set()
    for r in rows:
        gold = refs[key(r)]
        if not gold:
            continue
        o = r['obs']
        prior = before[key(r)]
        axes = maps[o['service']].axes
        pair = paired(o, prior, axes, gold)
        if pair:
            cases.append((r,pair))
            for _,truth in pair[:2]:
                surfaces.update(assertion(v) for v in truth.values())
    print(split,len(cases),'positions',len(surfaces),'target surfaces',flush=True)
    for s in [old,new]:
        s.bot.reader.read(sorted(surfaces),jobs=6,chunk=80)
    saved = []
    for r,(first,second,missing) in cases:
        o = r['obs']
        record = dict(dialogue=r['dialogue'], turn=r['turn'], new=o['service'] not in seen,
                      multiple=len(first[1])>1)
        for name,s,indices in [('boolean',old,old_maps),('linked',new,maps)]:
            s.index = indices[o['service']]
            calls = []
            for visible,truth in (first,second,(missing,None)):
                orders = []
                for records in (o['rows'],o['rows'][::-1]):
                    s.bot.reset()
                    s.attach(records,visible)
                    response = s.ask(o['utterance'])
                    values = lookup(s.index.axes,records,visible,s.proposed)
                    assert not response['grounded'] or response['values']==values
                    orders.append((s.proposed,values,response.get('values')))
                assert orders[0] == orders[1]
                selected,values,spoken = orders[0]
                if truth is None:
                    record[name+'_removed_spoken'] = int(bool(spoken))
                    record[name+'_removed_exact_axes'] = int(set(selected)==set(first[1]))
                    assert not lookup(s.index.axes,records,visible,tuple(first[1]))
                    continue
                calls.append((selected,values==truth,spoken==truth))
            assert calls[0][0] == calls[1][0]
            record[name+'_axes'] = int(set(calls[0][0])==set(first[1]))
            record[name+'_values'] = int(all(c[1] for c in calls))
            record[name+'_correct'] = int(all(c[2] for c in calls))
        saved.append(record)
    raw = json.dumps(saved,separators=(',',':')).encode()
    (PATH/'links'/(split+'-positions.json')).write_bytes(raw)
    results = dict(sha256=sha(raw))
    for label,group in [('all',saved),('new',[r for r in saved if r['new']]),
                        ('multiple',[r for r in saved if r['multiple']])]:
        result = dict(n=len(group))
        for k in ('axes','values','correct','removed_spoken','removed_exact_axes'):
            result[k] = [sum(r[a+'_'+k] for r in group) for a in ('boolean','linked')]
        result['change'] = compare(group,'correct','linked','boolean')
        results[label]=result
    print(split,results,flush=True)
    return results


if __name__=='__main__':
    summary = dict(protocol=sha((ROOT/'positions.md').read_bytes()), arms=['boolean','linked'],
                   results={s:run(s) for s in ('dev','test')})
    (ROOT/'positions.json').write_text(json.dumps(summary,indent=2)+'\n')
