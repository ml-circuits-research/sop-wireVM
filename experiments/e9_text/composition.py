"""Whole-point recovery without shape hints. Measure repeated keys as ordered sequences, retaining duplicates."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np
import torch

from recovery import sample
from refs import relative
from wirevm import literals, vss
from wirevm.compose import Compose
from wirevm.decode_vsa import Prefix
from wirevm.sop import parse, STR


def compare(count, correct, found, novel, decoder):
    count['wires'] += 1
    count['exact'] += correct == found
    count['new'] += novel
    count['new_exact'] += novel and correct == found
    count['type'] += bool(found and correct[0] == found[0])
    count['keys_in_order'] += bool(found and correct[0] == found[0] and
                                  [x[0] for x in correct[1]] == [x[0] for x in found[1]])
    buckets = defaultdict(list)
    for key, kind, value in correct[1]:
        buckets[key].append((kind, value))
    repeated = False
    for key, values in buckets.items():
        got = [(kind, v) for k, kind, v in found[1] if k == key] if found and found[0] == correct[0] else []
        if len(values) < 2:
            count['single'] += 1
            count['single_ok'] += got == values
            continue
        repeated = True
        for group in ['repeat', 'repeat_' + values[0][0], 'repeat_' + ('2' if len(values)==2 else '3plus')]:
            count[group] += 1
            count[group+'_ok'] += got == values
        if all(kind != STR or v in decoder.known or v in decoder.extra for kind,v in values):
            count['repeat_available'] += 1
            count['repeat_available_ok'] += got == values
        count['repeat_count_ok'] += len(got) == len(values)
        count['repeat_bag_ok'] += Counter(got) == Counter(values)
        if len(set(values)) < len(values):
            count['duplicates'] += 1
            count['duplicates_ok'] += got == values
    if repeated:
        count['wires_with_repeats'] += 1
        count['exact_with_repeats'] += correct == found


@torch.no_grad()
def run(model, mode, pairs, labels, refine):
    enc, net = vss.load(model / (mode + '.zip'))
    decoder = Compose(enc, net, literals.load(model/'literals.zip'), refine=refine)
    gold, predicted, autonomous, coverage = Counter(), Counter(), Counter(), Counter()
    for (prompt, reply), (novel, flags) in zip(pairs, labels, strict=True):
        decoder.context(v for sop in prompt['circuits'] for v in literals.literals(sop))
        sop = reply['circuits'][0]
        target = list(relative(parse(sop)))
        points = enc.sentence(sop)
        before = enc.turn(prompt) + [enc.atom('role:' + reply['role'])]
        seq = before[-(vss.LIMIT-len(points)+1):] + points[:-1]
        x = torch.as_tensor(np.asarray(seq), device=vss.DEVICE, dtype=torch.float32)
        pred = net(x[None])[0, -len(points):].cpu().numpy()
        for (_, slots), is_new in zip(target, flags, strict=True):
            missing = {v for _, kind, v in slots if kind == STR and v not in decoder.known}
            coverage['outside_inventory'] += bool(missing)
            coverage['provided_by_prompt'] += bool(missing) and not missing.difference(decoder.extra)
            coverage['unavailable'] += bool(missing.difference(decoder.extra))
            coverage['new_with_values'] += is_new and not missing.difference(decoder.extra)
        if mode == 'wireVSS':
            state = Prefix(enc)
            replay = Prefix(enc)
            for i, entry in enumerate(target):
                for stats, q in [(gold, points[i]), (predicted, pred[i])]:
                    got = decoder.wire(q, state)
                    compare(stats, entry, got[0] if got else None, flags[i], decoder)
                    stats['premature_stop'] += decoder.stopped(q, state)
                hit = decoder.wire(points[i], replay) if replay else None
                if hit and not decoder.stopped(points[i], replay):
                    replay.append(*hit[0], hit[1])
                else:
                    replay = None
                compare(autonomous, entry, hit[0] if hit and replay else None, flags[i], decoder)
                state.append(*entry, state.candidate(*entry))
            autonomous['can_stop'] += bool(replay and decoder.stopped(enc.atom('end:sentence'), replay))
        else:
            for stats, q in [(gold, points[0]), (predicted, pred[0])]:
                result = decoder.circuit(q) or []
                stats['circuits'] += 1
                stats['new_circuits'] += novel
                stats['length_ok'] += len(result) == len(target)
                stats['circuit_ok'] += result == target
                stats['new_circuit_ok'] += novel and result == target
                for i, entry in enumerate(target):
                    compare(stats, entry, result[i] if i < len(result) else None, flags[i], decoder)
    return dict(mode=mode, dim=enc.dim, values=len(decoder.values), coverage=coverage,
                exact_input=gold, predicted_input=predicted, replay_without_gold_prefix=autonomous)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path, required=True)
    ap.add_argument('--mode', required=True)
    ap.add_argument('--first-pass', action='store_true')
    args = ap.parse_args()
    labels = json.loads((args.models/'novelty.json').read_text())
    print(json.dumps(dict(seed=1, membership=labels['cumulative'],
                          **run(args.models, args.mode, sample(), labels['new'], not args.first_pass)), indent=2, default=int))
