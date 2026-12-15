"""Evaluation only. Require both frozen prediction files before accessing annotations."""
import json
import sys

from source import files
from streams import ROOT, PATH, sha, key, half, read
from observations import samples
from measure import parent, report, assess
from wirevm.tools.dialogue import assertion
from wirevm.tools.effects import EffectIndex, ResultSession, lookup
from experiments.e37_planning.export import publish

ARMS = ('description', 'combined', 'supplied')
WIDTHS = ('combined', 'large', 'supplied')
ECHO = ('combined', 'echo', 'supplied')
COMPARISONS = {'-capacity': WIDTHS, '-echo': ECHO}


def predictions(split):
    info = json.loads((ROOT/(split+'-decisions.json')).read_text())
    raw = (PATH/(split+'-automatic.json')).read_bytes()
    assert info['sha256'] == sha(raw)
    return json.loads(raw)


def reference(split):
    seen, refs = set(), {}
    for name, fn, dialogs in files(('train', split)):
        if name == 'train':
            if fn == 'schema.json':
                seen.update(s['service_name'] for s in dialogs)
            continue
        if fn == 'schema.json':
            continue
        for d in dialogs:
            for r in samples(d):
                if not half(r):
                    continue
                requested = {k: set() for k in r['requested']}
                for k, vs in r['answer']:
                    if k in requested:
                        requested[k].update(vs)
                refs[key(r)] = {k: next(iter(vs)) if len(vs)==1 else None for k, vs in requested.items()}
    return seen, refs


def automatic_report(rows, arms=ARMS):
    result = report(rows, arms, arms[1], (arms[0],))
    result['missing_reference'] = sum(row['missing'] for row in rows)
    return result


def measure(split, frozen, suffix=""):
    arms = COMPARISONS[suffix] if suffix else ARMS
    data, _, syntax = read(split)
    cases = [r for r in data['rows'] if half(r)]
    assert [list(key(r)) for r in cases] == frozen['keys']
    seen, refs = reference(split)
    assert set(refs) == set(map(key, cases))
    choices = frozen['predictions']
    choices['supplied'] = [list(refs[key(r)]) for r in cases]
    indices = {s: EffectIndex(spec) for s, spec in data['schema'].items()}
    surfaces = set()
    for i, row in enumerate(cases):
        o = row['obs']
        axes = indices[o['service']].axes
        for arm in arms:
            values = lookup(axes, o['rows'], o['visible'], choices[arm][i])
            surfaces.update(assertion(v) for v in values.values())
    print(split, len(cases), len(surfaces), flush=True)
    bot = parent()
    bot.reader.read(sorted(surfaces), jobs=10, chunk=100)
    session = ResultSession(bot, None, None, None)
    ledger = []
    for i, row in enumerate(cases):
        o = row['obs']
        gold = refs[key(row)]
        session.index = indices[o['service']]
        session.attach(o['rows'], o['visible'])
        record = dict(dialogue=row['dialogue'], turn=row['turn'], count=len(gold),
                      new=int(o['service'] not in seen), missing=int(None in gold.values()))
        for arm in arms:
            record.update(assess(session, syntax[o['utterance']], arm, choices[arm][i], gold))
        ledger.append(record)
    header = tuple(ledger[0])
    result = automatic_report(ledger, arms)
    result['manifest'] = publish('toolVSS/effects-'+split+suffix+'-auto-v1', header,
                                 [tuple(r[k] for k in header) for r in ledger])
    (ROOT/(split+suffix+'-results.json')).write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(split, result['requests'], flush=True)


if __name__ == '__main__':
    all_splits = {s: predictions(s) for s in ('dev', 'test')}
    if len(sys.argv) == 2 and sys.argv[1] in ('--capacity', '--echo'):
        suffix = sys.argv[1][1:]
        extended = {s: predictions(s+suffix) for s in all_splits}
        for s, original in all_splits.items():
            assert extended[s]['keys'] == original['keys']
            assert extended[s]['predictions']['combined'] == original['predictions']['combined']
        for s, frozen in extended.items():
            measure(s, frozen, suffix)
    elif not sys.argv[1:]:
        for s, frozen in all_splits.items():
            measure(s, frozen)
    else:
        raise ValueError('expected --capacity, --echo or no option')
