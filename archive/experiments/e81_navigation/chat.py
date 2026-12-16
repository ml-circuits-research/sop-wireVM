"""Try the frozen effect policy in a local conversation. No supplied targets."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import numpy as np
from navigate import begin, cache_levels, effect, explore, features, select
from wirevm import VM, serialize
from wirevm.converse import read_turns
from wirevm.tools import dialogue
from wirevm.toolvss import ToolChat

ARCHIVE = Path('models/toolVSS-e48.zip')
WEIGHTS = Path(os.getenv('WIREVM_DATA', '../external-data/wirevm'))/'e81/goal-vsa.npz'


BUNDLED=Path(__file__).with_name('goal-vsa.npz')
BUNDLED_SHA='389c662a98acebcae3df12e5f08a78975bbc54b764dd993e517d80d1e0fdf00e'


def fit_archive(path):
    from fit_map import fit
    projection, _ = fit(None)
    groups, writes = zip(*projection.classes)
    path.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(path, groups=groups, writes=writes, vsa=projection.maps[0],
                        parent=sha256(ARCHIVE.read_bytes()).hexdigest())
    print(f'Wrote {path} ({path.stat().st_size:,} bytes)')


def label(pair):
    return pair[0] + (' + record' if pair[1] else '')


def details(vm):
    if vm is None:
        return 'no complete path'
    ready, = (w for w in vm.wmem.values() if w.type == 'dialog.ready')
    return f"{label(effect(vm))} → {vm.kb['certified'][ready.get('text')]['output']}"


class Session:
    def __init__(self, path=BUNDLED, reader=None):
        if path==BUNDLED and sha256(path.read_bytes()).hexdigest()!=BUNDLED_SHA:
            raise ValueError('invalid bundled projection')
        self.bot = ToolChat(ARCHIVE, reader=reader)
        cache_levels(self.bot.model)
        with np.load(path, allow_pickle=False) as archive:
            if archive['parent'].item() != sha256(ARCHIVE.read_bytes()).hexdigest():
                raise ValueError('projection belongs to a different policy')
            self.classes = list(zip(archive['groups'].tolist(), archive['writes'].tolist(), strict=True))
            self.weights = archive['vsa']
        if (self.weights.shape != (self.bot.model.enc.dim, len(self.classes))
                or not np.isfinite(self.weights).all()):
            raise ValueError('invalid projection')

    def respond(self, message):
        bot = self.bot
        user, = read_turns([message], reader=bot.reader)
        if not user['circuits'] or not all(user['circuits']):
            return '', ['unreadable turn']
        wires = {}
        for i, circuit in enumerate(user['circuits']):
            VM(ctxt=wires, name=f's{i}').remember(circuit)
        current = serialize(wires.values())
        root = begin(bot, current, bot.index, bot.history, bot.previous, bot.entries)
        state, _ = features(bot.model, root)
        rank = dict(zip(self.classes, state @ self.weights, strict=True))
        paths, _ = explore(bot.model, root)
        direct, best, chosen, _ = select(paths, [rank], None)
        reachable = {effect(p.vm) for p in paths}
        top = sorted(rank, key=rank.get, reverse=True)[:3]
        trail = ['predicted ' + ', '.join(f'{label(e)} {rank[e]:.3f}' +
                 ('' if e in reachable else ' unavailable') for e in top),
                 'direct ' + details(direct), 'best complete ' + details(best),
                 'chosen ' + details(chosen)]
        if chosen is None:
            bot.history.update((w.id, w) for w in dialogue.turn(current, bot.index, 'user'))
            output, text = None, ''
        else:
            output = dialogue.commit(chosen, bot.history)
            ready, = (w for w in chosen.wmem.values() if w.type == 'dialog.ready')
            text = bot.surfaces[ready.get('text')]['output']
            trail.append(' → '.join(c.type for c in chosen.trace))
        bot.previous = [current, output]
        bot.index += 2
        return text, trail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit', action='store_true', help='fit and save compact VSA projection')
    parser.add_argument('--say', action='append', help='repeat for multiple user turns')
    parser.add_argument('--explain', action='store_true')
    args = parser.parse_args()
    if args.fit:
        fit_archive(WEIGHTS)
        if not args.say:
            return
    session = Session(WEIGHTS if args.fit else BUNDLED)
    messages = iter(args.say) if args.say else None
    while True:
        try:
            msg = next(messages) if messages else input('You: ')
        except (EOFError, StopIteration):
            break
        if messages:
            print('You:', msg)
        reply, trail = session.respond(msg)
        print('Bot:', reply or '[abstained]', flush=True)
        if args.explain:
            print('  ' + '\n  '.join(trail), flush=True)


if __name__ == '__main__':
    main()
