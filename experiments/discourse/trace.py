"""Inspect a recorded trajectory locally with private targets scored after prediction."""
from argparse import ArgumentParser

from data import readings, replay, split
from score import load, signature
from wirevm.tools import discourse as m


def inspect(index, arm):
    catalog, dialogs = split('test')
    syntax = readings('test', catalog, dialogs)
    meta, models = load(arm)
    vocab, lexicon, schema = m.configuration(meta, catalog)
    d = dialogs[index]
    print('Dialogue', d['dialogue_id'], arm)
    for events, expected, txt in replay(d, syntax, lexicon):
        position = m.Position(events if arm == 'history' else events[-2:], vocab)
        proposed = m.propose(position, schema, *models)
        step = events[-1].step
        if step:
            print('  Observed', step-1, d['turns'][step-1]['utterance'])
        print('Message', step, txt)
        print('  Proposed', proposed.name if proposed else None)
        if proposed:
            for l in proposed.bindings:
                print('   ', l.field, repr(l.value), 'from', l.step, l.act or 'user tokens', l.span)
        if signature(proposed) == expected:
            print('  Matches the record')
        else:
            print('  Recorded', (expected[0], dict(sorted(expected[1]))) if expected else None)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('index', type=int, help='zero-based test dialogue in archive order')
    p.add_argument('--arm', choices=('recent', 'history'), default='history')
    args = p.parse_args()
    inspect(args.index, args.arm)
