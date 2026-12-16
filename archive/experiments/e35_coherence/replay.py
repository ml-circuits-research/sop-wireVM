"""Replay stored free predictions to inspect lexical competition before unbinding or decodeNL."""
from collections import Counter
import json

import numpy as np
import torch
from torch.nn import functional as F

from probe import a, artifact, base, distribution, load_predictor, root, soda
from words import counts, words


def samples(codec, rows, outputs, freq, total):
    for (_, uid, ts), (_, key, answers) in zip(rows, outputs, strict=True):
        assert key == uid
        points, sources, before = [], [], set()
        for j, (user, reply) in enumerate(zip(ts[::2], answers, strict=True)):
            assert reply['drift'] == 0
            before.update(words(user['text']))
            skip = reply['trimmed']
            points, sources = points[skip:], sources[skip:]
            for point, src, _ in codec.rows([user]):
                points.append(point)
                sources.append(src)
            # Reconstruct the exact source set for the retained window, in point units.
            available = {v for src in sources for v in src}
            labels, events = [], []
            for point, _, actions in codec.rows([dict(reply, role='assistant')]):
                if actions and actions[0][0] == 'type':
                    ids = []
                    for op in actions:
                        if op[0] == a.STR:
                            if op[1] in available or op not in codec.ids:
                                # Cannot tell from a circuit whether the path copied or spelled a value.
                                break
                            novel = words(op[1]) - before
                            if novel:
                                rare = any(freq[w]*10000 <= total for w in novel)
                                events.append((len(labels), len(ids), rare, op[1], uid, j))
                        ids.append(codec.ids[op])
                    if ids:
                        labels.append((len(points)-1, ids, [-1]*len(ids)))
                points.append(point)
                sources.append(())
            assert len(points) == len(sources) <= a.CONTEXT
            if events:
                yield (np.asarray(points), labels), events
            before.update(words(reply['text']))


def replay(codec, net, group, old):
    x, rows, cols, actions, _ = a.pack_batch([s for s, _ in group])
    # pack_batch rounds the cache to fp16. Chat.respond feeds fp32 at inference.
    x = x.float()
    for i, ((points, _), _) in enumerate(group):
        x[i, :len(points)] = torch.as_tensor(points, device=x.device)
    h = net.encode(x)
    state = net.state(h[rows, cols]).unsqueeze(0)
    y, _ = net.fields(codec.book[F.pad(actions[:, :-1].clamp_min(0), (1, 0))], state)
    events = []
    for b, (_, details) in enumerate(group):
        start = int((rows == b).nonzero()[0, 0])
        events.extend((start+k, p, *other) for k, p, *other in details)
    ri, ci = zip(*[(e[0], e[1]) for e in events])
    logits = net.scores(y[list(ri), list(ci)], codec.book)
    start = len(codec.symbols)-len(codec.vocab)
    assert codec.symbols[start][0] == a.STR and codec.symbols[start-1][0] != a.STR
    best, ids = logits[:, start:].topk(2, dim=1)
    prob = (best[:, 0]-logits[:, start:].logsumexp(1)).exp()
    restricted = old[logits[:, old].argmax(1)].cpu().tolist()
    metrics = torch.stack([prob, best[:, 0]-best[:, 1], logits.argmax(1) < start], dim=1).cpu().tolist()
    for event, pair, (p, gap, other), alt in zip(events, ids.cpu().tolist(), metrics, restricted, strict=True):
        _, _, rare, value, uid, j = event
        top, second = [codec.symbols[start+i][1] for i in pair]
        yield dict(rare=rare, uid=uid, turn=j+1, value=value, top=top, second=second,
                   restricted=codec.symbols[alt][1], match=value == top, p=p, gap=gap, nonliteral_top=bool(other))


def describe(events):
    items = [e for e in events if e['match']]
    forced = [e for e in items if e['value'] != e['restricted']]
    return dict(n=len(events), lost_with_old_inventory=len(forced), matched=len(items), different=len(events)-len(items),
                below_one_percent=sum(e['p'] < .01 for e in items),
                other_top=sum(e['nonliteral_top'] for e in items),
                median_p=float(np.median([e['p'] for e in items])),
                median_margin=float(np.median([e['gap'] for e in items])),
                restricted_alternatives=Counter(e['restricted'] for e in forced).most_common(10),
                most_common=Counter(e['value'] for e in items).most_common(10))


@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    freq, total = counts()
    with distribution.directory(artifact('wire12-8')) as folder:
        codec, net, _ = load_predictor(folder)
    net.eval()
    old_vocab = json.loads((base/'models/e16/current/vocab.json').read_text())
    old = torch.tensor([codec.ids[a.STR, v] for v in old_vocab], device=a.DEVICE)
    data = json.loads((base/'e28/wire12-8-free.json').read_text())[:512]
    group, out = [], []
    for row in samples(codec, soda()[1024:1536], data, freq, total):
        group.append(row)
        if len(group) == 12:
            out.extend(replay(codec, net, group, old))
            group.clear()
    if group:
        out.extend(replay(codec, net, group, old))
    (base/'e35'/'replay.json').write_text(json.dumps(out)+'\n')
    result = {name: describe([e for e in out if e['rare'] == rare])
              for name, rare in [('rare', True), ('other', False)]}
    most = result['rare']['most_common'][0][0]
    selected = [e for e in out if e['rare'] and e['value'] == most and e['match']]
    result['most_frequent_rare'] = dict(literal=most, median_p=float(np.median([e['p'] for e in selected])),
                                       max_p=max(e['p'] for e in selected),
                                       restricted=Counter(e['restricted'] for e in selected).most_common())
    (root/'replay.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result)


if __name__ == '__main__':
    main()
