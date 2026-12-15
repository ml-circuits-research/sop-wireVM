"""Run the local question-to-value path without loading training or evaluation labels."""
import argparse
import json

from streams import read, key, half, ROOT, PATH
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
    if arm == 'boolean':
        weights = json.loads((PATH/'boolean-fit.json').read_text())['boolean']
    vocabulary, net = load(arm, weights)
    return ResultSession(parent(), None, vocabulary, net), maps, [r for r in data['rows'] if half(r)]


def attach(session, maps, row):
    session.bot.reset()
    o = row['obs']
    session.index = maps[o['service']]
    session.attach(o['rows'], o['visible'])
    return o['utterance']


def audit(split, arm, archive=None):
    from score_automatic import predictions, ARMS, ECHO
    from verify import ledger
    session, maps, rows = make(split, arm)
    if arm == 'boolean':
        # Read only already-frozen decisions and the candidate's independent execution ledger.
        import hashlib
        from pathlib import Path
        folder = Path(archive)
        raw = (folder/(split+'-predictions.json')).read_bytes()
        check = json.loads((folder/'frozen.json').read_text())[split]
        assert hashlib.sha256(raw).hexdigest() == check['sha256']
        expected = json.loads(raw)['predictions']['echo']
        metrics = json.loads((folder/(split+'-ledger.json')).read_text())
        column = 'echo'
    else:
        stem = split+'-echo' if arm == 'echo' else split
        expected = predictions(stem)['predictions'][arm]
        _, metrics = ledger('effects-'+stem+'-auto-v1', stem+'-results.json', ECHO if arm == 'echo' else ARMS)
        column = arm
    delivered = goals = 0
    for row, choices, test in zip(rows, expected, metrics, strict=True):
        text = attach(session, maps, row)
        result = session.ask(text)
        assert key(row) == key(test)
        assert set(choices) == set(session.proposed)
        assert result['grounded'] == bool(test[column+'_spoken'])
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
    p.add_argument('--arm', choices=['description', 'combined', 'echo', 'boolean'], default='combined')
    p.add_argument('--index', type=int, default=0)
    p.add_argument('--ask')
    p.add_argument('--archive', help='isolated results directory of the side study')
    args = p.parse_args()
    if args.check:
        if args.arm == 'boolean' and not args.archive:
            p.error('--check --arm boolean needs --archive with the original paired evaluation')
        results = {s: audit(s, args.arm, args.archive) for s in ('dev', 'test')}
        report = 'live.json' if args.arm == 'combined' else args.arm+'-live.json'
        destination = PATH if args.arm == 'boolean' else ROOT
        (destination/report).write_text(json.dumps(results, indent=2)+'\n')
    else:
        session, maps, rows = make(args.split, args.arm)
        prompt = attach(session, maps, rows[args.index])
        result = session.ask(args.ask or prompt)
        print(args.ask or prompt)
        print('Selected', session.proposed)
        print('Result', result.get('text') or result['reason'])
        print('Trace', [c.type for c in session.calls])
