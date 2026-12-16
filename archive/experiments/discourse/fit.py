"""Fit shared evidence-link and operation scorers from observed trajectories."""
import json
import os
import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from data import (contracts, extract, fields, fold, make_lexicon, readings,
                  replay, split, vocabulary)
from source import HERE, CACHE, sha
from wirevm.tools import discourse as m


ARMS = ('recent', 'history')


def training_rows(rows, schema, syntax, lexicons, vocab, arm):
    for d in rows:
        lexicon = lexicons[1-fold(d)]
        for events, goal, _ in replay(d, syntax, lexicon):
            state = m.Position(events if arm == 'history' else events[-2:], vocab)
            for c in state.supported(schema):
                correct = goal is not None and c.name == goal[0]
                yield 'move', state.features(c), correct
                if correct:
                    for links, features in state.bindings(c):
                        l = links[-1]
                        yield 'link', features, (l.field, l.value) in goal[1]


def export(model, key):
    n = model.max_leaf_nodes*2-1
    shape = (model.max_iter, n)
    arrays = dict(base=model._baseline_prediction.item(), feature=np.zeros(shape, np.uint16),
                  threshold=np.zeros(shape), left=np.zeros(shape, np.uint8),
                  right=np.zeros(shape, np.uint8), value=np.zeros(shape))
    for i, (tree,) in enumerate(model._predictors):
        nodes = tree.nodes
        index = np.arange(len(nodes))
        for k, field in [('value', 'value'), ('feature', 'feature_idx'), ('threshold', 'num_threshold')]:
            arrays[k][i, index] = nodes[field]
        for k in ('left', 'right'):
            arrays[k][i, index] = np.where(nodes['is_leaf'], index, nodes[k])
    return {key+'_'+k: v for k, v in arrays.items()}


def train(x, y, key):
    model = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=15, learning_rate=.1,
                                           l2_regularization=1, min_samples_leaf=20,
                                           early_stopping=False, random_state=8417)
    model.fit(x, y)
    params = export(model, key)
    test = x[::max(1, len(y)//10000)]
    recovered = m.Forest(params, key)(test)
    np.testing.assert_allclose(recovered, model.decision_function(test), rtol=0., atol=1.e-10)
    return params


def prepare():
    catalog, dialogs = split('train')
    syntax = readings('train', catalog, dialogs)
    start = time.monotonic()
    counts, acts = extract(dialogs, fields(catalog))
    vocab = vocabulary(dialogs, syntax, acts)
    lexicons = [make_lexicon(catalog, aliases) for aliases in counts]
    schema = contracts(catalog)
    all_links = counts[0]+counts[1]
    meta = dict(vocab=vocab, services=sorted(s['service_name'] for s in catalog),
                aliases=[[*k, v] for k, v in sorted(all_links.items())])
    for arm in ARMS:
        params = {'meta': np.asarray(json.dumps(meta, separators=(',', ':')).encode())}
        report = dict(train_dialogues=len(dialogs), aliases=len(all_links))
        data = {'move': [], 'link': []}
        for kind, row, correct in training_rows(dialogs, schema, syntax, lexicons, vocab, arm):
            if not data[kind] or len(data[kind][-1]) == 8192:
                if data[kind]:
                    data[kind][-1] = np.asarray(data[kind][-1], dtype=np.float32)
                data[kind].append([])
            data[kind][-1].append([correct, *row])
        for kind in ('move', 'link'):
            batches = data.pop(kind)
            batches[-1] = np.asarray(batches[-1], dtype=np.float32)
            a = np.concatenate(batches)
            del batches
            x, y = a[:, 1:], a[:, 0].astype(np.uint8)
            report[kind] = dict(rows=len(a), width=x.shape[1], positives=int(y.sum()))
            print(arm, kind, report[kind], round(time.monotonic()-start), flush=True)
            params.update(train(x, y, kind))
            del x, y, a
        dest = CACHE/(arm+'.npz')
        np.savez_compressed(dest, **params)
        report.update(bytes=dest.stat().st_size, sha256=sha(dest.read_bytes()))
        (HERE/(arm+'.json')).write_text(json.dumps(report, indent=2)+'\n')
        print(arm, 'exported', report['bytes'], round(time.monotonic()-start), flush=True)


if __name__ == '__main__':
    prepare()
