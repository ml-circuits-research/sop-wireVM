"""Isolate the relabeling decision on the original checker, without a new policy."""
from functools import lru_cache
from hashlib import sha256
import json

import numpy as np

import support_eval as ev
from bootstrap import published
from fit_support import fit, calibrate, pack
from scenarios import ROOT, TRAIN_SHA, WORK, multiline, readings
from wirevm import parse
from wirevm.tools import dialogue, source_match
from wirevm.tools.ontology import NounGraph


def relabel(old):
    meta = json.loads((ROOT/'fit.json').read_text())
    senses = NounGraph().senses
    syntax = {row['prompt']:multiline(row['syntax']) for row in published('dialogue-memory-e38-v2', TRAIN_SHA)}
    syntax.update(readings())

    @lru_cache(None)
    def evidence(text):
        wires = parse(syntax[text])
        return wires, dialogue.turn(wires, 0, 'user')[0]

    stats, samples = {}, {}
    for split in ['train','calibration']:
        complete = []
        raw = meta[split]
        changes = 0
        for row in published(raw['domain'], raw['sha']):
            q, s = row['question'], row['statement']
            query = source_match.request_candidate(*evidence(q))[0]
            claim = source_match.projected_claim(*evidence(s))
            a, b = query[1], claim['field']
            positive = row['label'] == 'support'
            linked = a == b or bool(senses.get(a,set()) & senses.get(b,set()))
            changes += int(positive and not linked)
            complete.append((old.features(query,claim), positive, positive and linked))
        stats[split] = dict(rows=len(complete), changed=changes)
        samples[split] = complete
    for i in [1,2]:
        train, cal = [[(entry[0], entry[i]) for entry in samples[split]]
                      for split in ('train','calibration')]
        weights = fit(train)
        info = calibrate(weights, cal)
        if i==1:
            assert weights.keys() == old.weights['match'].keys()
            assert all(np.isclose(weight,old.weights['match'][key]) for key, weight in weights.items())
            assert np.isclose(info['cut'], old.minimum['match'])
    return dict(changes=stats, calibration=info, weights=weights)


def rebuild(stats):
    with np.load(ROOT/'source.npz', allow_pickle=False) as data:
        params = dict(data)
    weights = stats['weights']
    params.update(source_match_keys=np.array(list(weights)),
                  source_match_weights=np.array(list(weights.values())),
                  source_match_cut=np.array([stats['calibration']['cut']]))
    _, payload = pack(params)
    dest = WORK/'toolVSS-evidence.zip'
    dest.write_bytes(payload)
    return dict(sha256=sha256(payload).hexdigest(), bytes=len(payload))


if __name__ == '__main__':
    import regress
    import sys
    from wirevm.toolvss import ToolChat

    output = ROOT/'evidence-labels.json'
    if sys.argv[1:] == ['--build']:
        stats = json.loads(output.read_text())
        assert rebuild(stats) == stats['archive']
        print(stats['archive'])
        sys.exit()
    bots = ev.models()
    stats = relabel(bots[1].kb['source_matcher'])
    stats['archive'] = rebuild(stats)
    bots[1] = ToolChat(WORK/'toolVSS-evidence.zip')
    graphs = readings()
    for bot in bots:
        bot.reader.known.update(graphs)

    def sink(name, header, rows, report):
        stats[name] = dict(rows=len(rows), counts=report['counts'],
                           sha256=sha256(json.dumps([header,rows]).encode()).hexdigest())
        if name=='primary':
            original = json.loads((ROOT/'primary.json').read_text())
            old = published(original['domain'],original['sha'])
            paired = []
            for left, raw in zip(old, rows, strict=True):
                r = dict(zip(header, raw, strict=True))
                assert r['id'] == left['id']
                r.update({k.replace('learned_', 'base_', 1):v for k,v in left.items()
                          if k.startswith('learned_')})
                paired.append(r)
            metrics = ev.assess(paired)['metrics']
            stats[name]['vs_original'] = {k:metrics[k]['delta'] for k in ('pair','wrong_absent','answered')}

    ev.primary(bots, graphs, sink)
    ev.controls(bots, graphs, sink)
    ev.save = sink
    ev.diagnostic(bots)
    dest = WORK/'evidence-checks'
    dest.mkdir(exist_ok=True)
    stats['attribution'] = regress.verify_attribution(bots, dest)
    stats['intents'], _ = regress.intents(bots)
    stats['dialogue'] = regress.long_replay(bots, regress.conversations(), dest)
    output.write_text(json.dumps(stats,indent=2)+'\n')
