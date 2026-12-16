"""Replay both selectors with the original and early binding views, with no vetoes."""
import json
from multiprocessing import get_context
from time import perf_counter

import torch
import freeze_names as names
from replay_observed import models, q, pack, STORE, HERE
from wirevm.tools.shared_names import interpretations

ARMS = ('retained', 'early', 'observed', 'together')
PLAN = q.sha((HERE/'integration.md').read_bytes())


def choose(prefix):
    base, alt, indices, _, _ = interpretations(q.policy, names.scorer, names.table, prefix,
                                                names.syntax.__getitem__)
    def answer(menu, index):
        move = 0 if menu.serial else menu.move
        if index >= 2:
            step = menu.decisions[index-2].projection.movement
            move = 1 if step is None else step
        return menu.action(index), move
    chosen = observed.pick(base)
    extra = observed.pick(alt) if alt is not base else chosen
    return (answer(base, indices[0]), answer(alt, indices[2]),
            answer(base, chosen), answer(alt, extra))


@torch.inference_mode()
def replay(uid):
    series = q.ds[uid]
    visible, hidden, steps = [], [], []
    live = [True]*len(ARMS)
    for t in range(0, len(series), 2):
        text = series[t][0]
        msg = (text, q.syntax[text], None)
        shadow = None
        if any(live):
            hidden.append(msg)
            shadow = choose(hidden)
        visible.append(msg)
        recorded = choose(visible) if t else shadow
        steps.append((recorded, shadow))
        system, call = series[t+1]
        if system is not None:
            visible.append((system, q.syntax[system], call))
        if shadow is not None:
            live = [ok and act == (call[:2] if call else None)
                    for ok, (act, _) in zip(live, shadow, strict=True)]
            if any(live):
                own = shadow[live.index(True)][0]
                assert all(not ok or act == own for ok, (act, _) in zip(live, shadow, strict=True))
                hidden.append(('', None, (*own, call[2]) if own else None))
    return steps


if __name__ == '__main__':
    torch.set_num_threads(1)
    _, observed = models()
    meta = dict(arms=ARMS, protocol=PLAN, fit=q.sha((HERE/'fit.json').read_bytes()),
                views=q.sha((names.HERE/'views.json').read_bytes()))
    for split in pack.SPLITS:
        start = perf_counter()
        names.setup(split)
        data = []
        with get_context('fork').Pool(14) as pool:
            for i, steps in enumerate(pool.imap(replay, q.ds, chunksize=6), 1):
                data.append(steps)
                if i % 1000 == 0:
                    print(split, i, round(perf_counter()-start, 1), flush=True)
        blob = json.dumps(data, sort_keys=True, separators=(',', ':')).encode()
        (STORE/(split+'-integration.json')).write_bytes(blob)
        meta[split] = dict(sha256=q.sha(blob), order=q.sha(json.dumps(list(q.ds)).encode()))
        print(split, meta[split], flush=True)
    (HERE/'integration-frozen.json').write_text(json.dumps(meta, indent=2)+'\n')
