"""Join sealed projections to evaluation-only annotations and actual VM deliveries."""
from collections import Counter, defaultdict
import json
import shutil

from fit_effects import HERE, OUT, PROTOCOL, ROOT, SEEDS, SPLITS, sha, key, continuations
from streams import read, half
from measure import parent, compare
from score_automatic import reference
from wirevm.tools.effects import (EffectIndex, ResultSession, boolean_anchors, boolean_echo,
                                  new_coordinates, lookup)
from wirevm.tools.observed_values import additional, observed_key
from wirevm.tools.quotation import QuotedValues
from wirevm.tools.dialogue import assertion

ARMS = ('prior','equivalent')


def summarize(rows,metrics,arms):
    result = dict(n=len(rows),dialogues=len({r['dialogue'] for r in rows}))
    for name in metrics:
        counts = {a:[sum(r[a][i][name] for r in rows) for i in range(len(SEEDS))] for a in arms}
        inputs = [dict(dialogue=r['dialogue'],**{a+'_'+name:sum(x[name] for x in r[a]) for a in arms})
                  for r in rows]
        paired = compare(inputs,name,arms[-1],'prior')
        result[name] = dict(counts=counts, delta=[round(d/len(SEEDS),6) for d in paired] if paired else [])
        if len(arms)>2:
            extra = compare(inputs,name,arms[-1],'equivalent')
            result[name]['versus_equivalent'] = [round(d/len(SEEDS),6) for d in extra] if extra else []
    return result


def histories(rows,arms):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['dialogue']].append(row)
    scores = []
    for dialogue, turns in grouped.items():
        if not any(t['request'] for t in turns):
            continue
        item = dict(dialogue=dialogue, turns=len(turns),requests=sum(t['request'] for t in turns))
        for a in arms:
            item[a] = [dict(all=int(all(t[a][i]['correct'] if t['request'] else
                                        not t[a][i]['spoken'] for t in turns))) for i in range(len(SEEDS))]
        scores.append(item)
    return dict(any_request=summarize(scores,['all'],arms),
                repeated_request=summarize([r for r in scores if r['requests']>=2],['all'],arms))


def assess(split, frozen, *, direction=False, directory=OUT):
    arms = ARMS
    if direction:
        from fit_direction import following_calls
        from wirevm.tools.observed_values import redirected
        calls = following_calls(split)
        arms = (*arms, 'direction')

    def group(rows, metrics):
        return summarize(rows, metrics, arms)

    data,_,syntax = read(split)
    cases = [row for row in data['rows'] if half(row)]
    assert frozen['keys']==[list(key(r)) for r in cases]
    seen, refs = reference(split)
    assert set(refs)==set(map(key,cases))
    following = continuations(split)
    axes = {s:EffectIndex(fields) for s,fields in data['schema'].items()}
    owners = boolean_anchors(data['schema'])
    decisions = frozen['decisions']
    session = ResultSession(parent(),None,None,None)
    session.checked = QuotedValues(session.bot)
    surfaces = set()
    for i,r in enumerate(cases):
        o = r['obs']
        keys = {tuple(d[arm][i]) for d in decisions.values() for arm in arms}
        keys.add(tuple(refs[key(r)]))
        for g in keys:
            values = lookup(axes[o['service']].axes,o['rows'],o['visible'],g)
            surfaces.update(assertion(v) for v in values.values())
    session.bot.reader.read(sorted(surfaces),jobs=6,chunk=80)
    stats, matches = Counter(), Counter()
    metrics = ('axes','correct','wrong','partial')
    rows, ledger = [], []
    for i,r in enumerate(cases):
        o = r['obs']
        service = o['service']
        session.index = axes[service]
        fields = session.index.axes
        session.attach(o['rows'],o['visible'])
        truth = refs[key(r)]
        assert all(truth.values())
        target = tuple(k for k in fields if k in truth)
        assert set(target)==set(truth)
        # Audit only. This continuation cannot change a sealed prediction.
        reply = following[key(r)]
        old = new_coordinates(o,fields,reply) | boolean_echo(o,fields,reply,owners[service])
        added = {k:t for k,t in additional(o,fields,reply).items() if k not in old}
        prior = set(decisions[str(SEEDS[0])]['prior'][i])
        missed = set(truth)-prior
        stats.update(actual_fields=len(truth),omitted=len(missed),also_absent=len(missed-old),
                     prior_absent=len(set(truth)-old),prior_extra=len(old-set(truth)),
                     added=len(added),added_correct=len(set(added)&set(truth)),
                     added_on_omission=len(set(added)&missed),added_on_idle=len(added) if not truth else 0)
        for k,kind in added.items():
            matches[kind+('_correct' if k in truth else '_extra')]+=1
        types = {tag[0] for v in truth.values() if (tag:=observed_key(v))}
        memo = {}
        def grade(goals):
            if goals not in memo:
                answer, _ = session.execute(syntax[o['utterance']],goals)
                values = answer['values'] if answer else {}
                if values:
                    assert len(session.calls)==4*len(goals)
                    assert values==lookup(fields,o['rows'],o['visible'],goals)
                memo[goals] = dict(axes=int(set(goals)==set(target)),correct=int(bool(truth) and values==truth),
                                   spoken=int(bool(values)),wrong=int(bool(values) and values!=truth),
                                   partial=int(bool(values) and values.items()<truth.items()))
            return memo[goals]
        item = dict(dialogue=r['dialogue'], request=int(bool(truth)), multiple=len(truth)>1,
                    new=service not in seen, typed=bool(types), supplied=grade(target))
        line = [*key(r),service,' '.join(target),' '.join(sorted(old)),' '.join(sorted(added)),
                int(item['new']), int(item['typed']),item['supplied']['correct']]
        if direction:
            asks, reused = redirected(o,reply,calls.get(key(r),()),set(old).union(added))
            for label,group_ in [('question',asks),('reused',reused),('removed',asks|reused)]:
                stats[label+'_true']+=len(group_ & set(target))
                stats[label+'_extra']+=len(group_ - set(target))
            line.extend([' '.join(sorted(asks)), ' '.join(sorted(reused))])
        for arm in arms:
            item[arm] = []
            for seed in SEEDS:
                goals = tuple(decisions[str(seed)][arm][i])
                scores = grade(goals)
                item[arm].append(scores)
                line.extend([' '.join(goals),scores['spoken'],scores['correct'],scores['partial']])
        rows.append(item)
        ledger.append(line)
    requests = [r for r in rows if r['request']]
    empty = [r for r in rows if not r['request']]
    report = dict(requests=group(requests,metrics),
                  multiple=group([r for r in requests if r['multiple']],metrics),
                  unseen=group([r for r in requests if r['new']],metrics),
                  typed=group([r for r in requests if r['typed']],metrics),
                  remaining=group([r for r in requests if not r['typed']],metrics),
                  idle=group(empty,('spoken',)),history=histories(rows,arms),
                  supplied=sum(r['supplied']['correct'] for r in requests),
                  teacher=dict(stats),matches=dict(matches))
    old_results = json.loads((ROOT/'provenance.json').read_bytes())['results'][split]
    for area in ('requests','multiple','unseen','idle'):
        old_area = 'empty' if area=='idle' else area
        for metric in (('spoken',) if area=='idle' else metrics):
            assert report[area][metric]['counts']['prior']==old_results[old_area][metric]['counts']['isolated']
    raw = json.dumps(ledger).encode()
    report['ledger'] = sha(raw)
    (directory/(split+'-ledger.json')).write_bytes(raw)
    print(split,report['teacher'],report['matches'],flush=True)
    for area in ('requests','multiple','unseen','typed','remaining','idle'):
        print(area,report[area]['n'],{metric:{a:sum(v)/len(v) for a,v in value['counts'].items()}
                                     for metric,value in report[area].items() if isinstance(value,dict)},flush=True)
    return report


if __name__=='__main__':
    hashes = json.loads((OUT/'frozen.json').read_bytes())
    assert hashes['protocol']==PROTOCOL and hashes['fits']==sha((OUT/'fit.json').read_bytes())
    sealed = {}
    for split in SPLITS:
        raw = (OUT/(split+'.json')).read_bytes()
        assert sha(raw)==hashes[split]
        sealed[split] = json.loads(raw)
    results = {s:assess(s,sealed[s]) for s in SPLITS}
    shutil.copyfile(OUT/'fit.json',HERE/'fit.json')
    (HERE/'results.json').write_text(json.dumps(dict(seeds=SEEDS,hashes=hashes,results=results),indent=2)+'\n')
