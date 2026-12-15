"""Reopen all decisions only after freezing. Compare cold transfer and exact delivery."""
import json

from links import ARMS, OUT, ROOT, PROTOCOL, SPLITS, SEEDS, sha, key, read, half
from measure import compare, parent
from score_automatic import reference
from wirevm.tools.dialogue import assertion
from wirevm.tools.effects import EffectIndex, ResultSession, lookup


def score(split, frozen):
    data, _, syntax = read(split)
    cases = [r for r in data['rows'] if half(r)]
    assert frozen['keys'] == [list(key(r)) for r in cases]
    seen, refs = reference(split)
    assert set(refs) == set(map(key,cases))
    indices = {s: EffectIndex(fields) for s, fields in data['schema'].items()}
    choices = frozen['decisions']
    options = [{tuple(sorted(d[arm][i])) for d in choices.values() for arm in ARMS}
               for i in range(len(cases))]
    surfaces = set()
    for row, menu in zip(cases, options, strict=True):
        o = row['obs']
        for goals in menu:
            values = lookup(indices[o['service']].axes, o['rows'], o['visible'], goals)
            surfaces.update(assertion(v) for v in values.values())
    bot = parent()
    bot.reader.read(sorted(surfaces), jobs=6, chunk=80)
    session = ResultSession(bot, None, None, None)
    records = []
    for i,row in enumerate(cases):
        o = row['obs']
        session.index = indices[o['service']]
        session.attach(o['rows'], o['visible'])
        truth = refs[key(row)]
        record = dict(dialogue=row['dialogue'], turn=row['turn'], count=len(truth),
                      new=o['service'] not in seen, cue_match=bool(set(truth) & set(frozen['hints'][i])),
                      first=bool(truth and o['rows'] and truth.items() <= o['rows'][0].items()))
        results = {}
        for selected in options[i]:
            # Always execute in schema order, including for the set-union control.
            ordered = tuple(k for k in session.index.axes if k in selected)
            assert len(ordered) == len(selected)
            result, _ = session.execute(syntax[o['utterance']], ordered)
            values = result['values'] if result else {}
            if result:
                assert values == lookup(session.index.axes,o['rows'],o['visible'],selected)
                assert len(session.calls) == 4*len(selected)
            results[selected] = dict(
                axes=int(set(selected)==set(truth)), selected=int(bool(selected)),
                correct=int(bool(truth) and values==truth), spoken=int(bool(values)),
                wrong=int(bool(values) and values!=truth),
                subset=int(bool(values) and values.items()<truth.items()))
        for arm in ARMS:
            record[arm] = [results[tuple(sorted(choices[str(seed)][arm][i]))] for seed in SEEDS]
        records.append(record)
    raw = json.dumps(records, separators=(',',':')).encode()
    (OUT/(split+'-ledger.json')).write_bytes(raw)
    report = dict(first_row_shortcut=sum(r['first'] for r in records), ledger=sha(raw))
    for name, sub, metrics in (
            ('new', [r for r in records if r['new'] and r['count']], ['axes','correct','wrong']),
            ('requests',[r for r in records if r['count']], ['axes','correct','wrong','subset']),
            ('multiple',[r for r in records if r['count']>1], ['axes','correct','wrong']),
            ('no_cue',[r for r in records if r['count'] and not r['cue_match']], ['axes','correct','wrong']),
            ('empty',[r for r in records if not r['count']], ['selected','spoken'])):
        group = dict(n=len(sub))
        for m in metrics:
            aggregates = [{**dict(dialogue=r['dialogue']),
                           **{arm+'_'+m: sum(x[m] for x in r[arm]) for arm in ARMS}} for r in sub]
            counts = {arm:[sum(r[arm][j][m] for r in sub) for j in range(len(SEEDS))] for arm in ARMS}
            intervals = {arm:[round(v/len(SEEDS),6) for v in compare(aggregates,m,'linked',arm)]
                         for arm in ARMS if arm!='linked'}
            group[m] = dict(counts=counts, linked_minus=intervals)
        report[name] = group
        print(split, name, group['n'], {m:{a:sum(c)/len(c) for a,c in group[m]['counts'].items()}
                                       for m in metrics}, flush=True)
    return report


if __name__ == '__main__':
    hashes = json.loads((OUT/'frozen.json').read_text())
    assert hashes['plan'] == PROTOCOL and hashes['fits'] == sha((OUT/'fit.json').read_bytes())
    inputs = {}
    for s in SPLITS:
        raw = (OUT/(s+'.json')).read_bytes()
        assert sha(raw) == hashes[s]
        inputs[s] = json.loads(raw)
    results = {s:score(s,inputs[s]) for s in SPLITS}
    (ROOT/'links.json').write_text(json.dumps(dict(hashes=hashes,seeds=SEEDS,results=results),indent=2)+'\n')
