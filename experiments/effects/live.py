"""Run the local question-to-value path without loading training or evaluation labels."""
import argparse
import json

from streams import read, key, half, ROOT
from automatic import load
from measure import parent
from wirevm.tools.effects import LocalMap, ResultSession


def make(split, arm):
    data, replies, syntax = read(split)
    maps = {s: LocalMap(spec, syntax, local=arm != 'description') for s, spec in data['schema'].items()}
    for r in data['rows']:
        if not half(r):
            o = r['obs']
            maps[o['service']].observe(syntax[o['utterance']], o['rows'], o['visible'], replies[key(r)])
    weights = json.loads((ROOT/'echo-fit.json').read_text())['echo'] if arm == 'echo' else None
    vocabulary, net = load(arm, weights)
    return ResultSession(parent(), None, vocabulary, net), maps, [r for r in data['rows'] if half(r)]


def attach(session, maps, row):
    session.bot.reset()
    o = row['obs']
    session.index = maps[o['service']]
    session.attach(o['rows'], o['visible'])
    return o['utterance']


def audit(split, arm):
    from score_automatic import predictions, ARMS, ECHO
    from verify import ledger
    session, maps, rows = make(split, arm)
    stem = split+'-echo' if arm == 'echo' else split
    expected = predictions(stem)['predictions'][arm]
    _, metrics = ledger('effects-'+stem+'-auto-v1', stem+'-results.json', ECHO if arm == 'echo' else ARMS)
    delivered = goals = 0
    for row, choices, test in zip(rows, expected, metrics, strict=True):
        text = attach(session, maps, row)
        result = session.ask(text)
        assert key(row) == key(test)
        assert set(choices) == set(session.proposed)
        assert result['grounded'] == bool(test[arm+'_spoken'])
        if result['grounded']:
            assert session.bot.index == 2 and session.bot.evidence == (session.source, session.proposed)
            assert set(result['values']) == set(choices) and len(session.bot.calls) == 4*len(choices)
            delivered += 1
            goals += len(choices)
        else:
            assert session.bot.index == 0 and not session.bot.history
    stats = dict(checked=len(rows), delivered=delivered, verified_reads=goals)
    print(split, arm, stats, flush=True)
    return stats


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--split', choices=['dev', 'test'], default='dev')
    p.add_argument('--arm', choices=['description', 'combined', 'echo'], default='combined')
    p.add_argument('--index', type=int, default=0)
    p.add_argument('--ask')
    args = p.parse_args()
    if args.check:
        results = {s: audit(s, args.arm) for s in ('dev', 'test')}
        report = 'live.json' if args.arm == 'combined' else args.arm+'-live.json'
        (ROOT/report).write_text(json.dumps(results, indent=2)+'\n')
    else:
        session, maps, rows = make(args.split, args.arm)
        prompt = attach(session, maps, rows[args.index])
        result = session.ask(args.ask or prompt)
        print(args.ask or prompt)
        print('Selected', session.proposed)
        print('Result', result.get('text') or result['reason'])
        print('Trace', [c.type for c in session.calls])
