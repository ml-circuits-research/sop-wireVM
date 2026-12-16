"""Read the released v2 traces. Supervise effects only, after replay."""
from collections import Counter
from pathlib import Path
from time import perf_counter

from archive import fixtures, records
from navigate import Projection, begin, cache_levels, effect, features

from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import dialogue, toolvss
from wirevm.toolvss import ToolChat

CHECKPOINT = Path('models/toolVSS-e48.zip')


def training(bot):
    catalog, queries, outputs = fixtures()
    bot.kb['catalog'] = catalog
    bot.surfaces.update({t: dict(output=t, sop=s) for t, s in outputs.items()})
    last = None
    for row in records('memory'):
        if row['session'] != last:
            last, history, previous = row['session'], {}, []
        sop = multiline(row['syntax'])
        vm = begin(bot, sop, int(row['turn']), history, previous)
        yield vm, row['calls']
        if row['task'] == 'note':
            previous = [sop, dialogue.commit(vm, history)]
    for row in records('catalog'):
        visible = [pair.split('/') for pair in row['visible_fields'].split()]
        yield begin(bot, queries[row['prompt']], 2, entries=toolvss.attach(catalog, visible)), row['plan']
    for name in ('reason', 'social'):
        for row in records(name):
            # Reuse only the archived training surfaces on this training instance.
            if row['decoded'] not in bot.surfaces:
                reading = multiline(row['output']).replace('@answer.', '@').replace('$answer.', '$')
                bot.surfaces[row['decoded']] = dict(output=row['decoded'], sop=reading)
            yield begin(bot, multiline(row['input'])), row['calls']


def fit(reader):
    start = perf_counter()
    bot = ToolChat(CHECKPOINT, reader=reader)
    cache_levels(bot.model)
    xs, ys = [], []
    for vm, trace in training(bot):
        xs.append(features(bot.model, vm))
        for call in parse(multiline(trace)):
            vm.step(call)
        ys.append(effect(vm))
    assert len(ys) == 14757
    projection = Projection(xs, ys)
    counts = {str(k): v for k, v in sorted(Counter(ys).items())}
    print('Fitted in', round(perf_counter()-start, 1), 's', counts, flush=True)
    return projection, counts


if __name__ == '__main__':
    fit(None)
