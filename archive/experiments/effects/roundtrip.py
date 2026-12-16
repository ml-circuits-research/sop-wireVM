"""Decompose verification failures without giving any target order to the decoder."""
from collections import Counter
import json
from functools import lru_cache

from linked_live import make
from live import attach
from score_automatic import reference
from source import files, text
from streams import ROOT, key
from positions import paired
from wirevm.tools.dialogue import assertion
from wirevm.tools.effects import lookup
from wirevm.decode_nl import features, align


def diagnose(split):
    before = {(d['dialogue_id'],i+1):text(t) for _,name,group in files((split,)) if name!='schema.json'
              for d in group for i,t in enumerate(d['turns']) if t['speaker']=='SYSTEM'}
    _, refs = reference(split)
    s,maps,rows = make(split)
    net = s.bot.surfaces.renderer()

    @lru_cache(None)
    def reasons(v):
        output = assertion(v)
        if output not in (v, v+'.'):
            return 'assertion_change'
        sop, = s.bot.reader.read([output])
        if not sop:
            return 'no_reading'
        raw,ordered = net.decode(sop)
        if assertion(raw) == output:
            return 'ok'
        words = [w for w,_ in features(sop)]
        gold = align(words,output)
        if not gold:
            return 'unaligned'
        sequence, gaps = gold
        if any(g not in net.gaps for g in gaps[:-1]):
            return 'unseen_gap'
        return 'order' if [words[i] for i in sequence]!=ordered else 'spacing'

    totals = {k:Counter() for k in ('actual_requests','position_pairs')}
    defects = {k:Counter() for k in totals}
    for r in rows:
        truth = refs[key(r)]
        if not truth:
            continue
        prompt = attach(s,maps,r)
        sop, = s.bot.reader.read([prompt])
        goals = s.index.project(sop,s.facts,s.vocabulary,s.model)
        if set(goals)!=set(truth) or lookup(s.index.axes,s.records,s.facts,goals)!=truth:
            continue
        pair = paired(r['obs'],before[key(r)],s.index.axes,truth)
        for name, values in [('actual_requests',list(truth.values())),
                             ('position_pairs',list(truth.values())+list(pair[1][1].values()) if pair else [])]:
            if not values:
                continue
            failed = [reasons(v) for v in values if reasons(v)!='ok']
            defects[name].update(failed)
            totals[name][next((x for x in ('assertion_change','no_reading','unaligned','unseen_gap','order','spacing')
                               if x in failed),'ok')] += 1
    expected = json.loads((ROOT/'positions.json').read_text())['results'][split]['all']
    assert sum(totals['position_pairs'].values())==expected['values'][1]
    assert totals['position_pairs']['ok']==expected['correct'][1]
    assert totals['actual_requests']['ok']==json.loads((ROOT/'links.json').read_text())[
        'results'][split]['requests']['correct']['counts']['linked'][0]
    return dict(units=totals,failed_occurrences=defects)


if __name__=='__main__':
    out = {s:diagnose(s) for s in ('dev','test')}
    print(out)
    (ROOT/'roundtrip.json').write_text(json.dumps(out,indent=2)+'\n')
