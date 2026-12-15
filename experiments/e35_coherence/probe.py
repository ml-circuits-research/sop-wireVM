"""Factor the E29 correct-history score, retaining the original target and calibration split."""
from collections import defaultdict
from pathlib import Path
import json
import sys

import numpy as np
import torch

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root.parent / d) for d in ('e28_scale', 'e25_point', 'e19_circuits')]
from panel import base, positions, soda
from assess import artifact
from wirevm import assistant as a, distribution
from wirevm.point import load_predictor
import likelihood


def contrasts():
    pool = soda()[:1024]
    groups = defaultdict(list)
    for i, (_, _, ts) in enumerate(pool):
        groups[sum(map(positions, ts[:2]))].append(i)
    matched = {i: ids[k-1] for ids in groups.values() if len(ids) > 1 for k, i in enumerate(ids)}
    for i, (_, uid, ts) in enumerate(pool):
        other = pool[(i+71) % len(pool)][2]
        cases = dict(true=ts[:3], both=other[:3], prior=other[:2]+ts[2:3], last=ts[:2]+other[2:3],
                     drop=ts[2:3])
        if i in matched:
            cases['equal_length_prior'] = pool[matched[i]][2][:2]+ts[2:3]
        yield uid, cases, ts[3]


def encode(codec, ctx, answer):
    offset = 1 + sum(map(positions, ctx))
    if offset + positions(answer) - 2 > a.CONTEXT:
        return
    sample, = codec.chunks(ctx + [answer], score_from=offset)
    assert len(sample[1]) == positions(answer)-1
    if all(codec.ids[a.UNKNOWN] not in y for _, y, _ in sample[1]):
        return sample


def summarize(delta):
    d = np.array(delta)
    wins = (d > 1e-6) + .5*(np.abs(d) <= 1e-6)
    idx = np.random.default_rng(35).integers(len(d), size=(2000, len(d)))
    return dict(n=len(d), win=float(wins.mean()), gain=float(d.mean()),
                win_ci=np.quantile(wins[idx].mean(1), [.025, .975]).tolist(),
                gain_ci=np.quantile(d[idx].mean(1), [.025, .975]).tolist())


@torch.inference_mode()
def run():
    torch.set_num_threads(1)
    with distribution.directory(artifact('wire12-8')) as folder:
        codec, net, _ = load_predictor(folder)
    net.eval()
    records = defaultdict(dict)
    queue = []

    def flush():
        batch = a.pack_batch([s for _, _, s in queue])
        ids, loss = likelihood.losses(net, codec, *batch)
        ids, loss = ids.cpu().numpy(), loss.cpu().numpy().astype(float)
        for b, (uid, name, (_, labels)) in enumerate(queue):
            costs = loss[ids == b]
            actions = [i for _, y, _ in labels for i in y]
            copies = any(p >= 0 for _, _, src in labels for p in src)
            assert len(costs) == len(actions) and np.isfinite(costs).all()
            value = next((k for k, i in enumerate(actions) if codec.symbols[i][0] in (a.STR, 'copy')), None)
            records[uid][name] = (actions, copies, costs.mean(), costs[value] if value is not None else None)
        queue.clear()

    for j, (uid, variants, answer) in enumerate(contrasts()):
        for name, ctx in variants.items():
            sample = encode(codec, ctx, answer)
            if sample:
                queue.append((uid, name, sample))
            if len(queue) >= 12:
                flush()
        if j % 128 == 127:
            print(j+1, flush=True)
    if queue:
        flush()
    values = defaultdict(list)
    for row in records.values():
        if 'true' not in row:
            continue
        actions, copy, avg, first = row['true']
        for name, (other, ptr, cost, literal) in row.items():
            if name == 'true':
                continue
            values[name+'/all'].append(cost-avg)
            if not (copy or ptr):
                assert actions == other
                values[name+'/fixed'].append(cost-avg)
                if first is not None:
                    values[name+'/first_literal'].append(literal-first)
    report = {k: summarize(v) for k, v in sorted(values.items())}
    original = json.loads((base/'e29/blend/dev-8.json').read_text())['wire12']
    assert report['both/all']['n'] == original['sessions']
    assert abs(report['both/all']['win']-original['context_win']) < .002
    (root/'context.json').write_text(json.dumps(report, indent=2)+'\n')
    for k, v in report.items():
        print(k, v['n'], round(v['win'], 4), round(v['gain'], 5))


if __name__ == '__main__':
    run()
