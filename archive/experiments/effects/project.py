"""Predict before unsealing the requested fields. Check symmetry and changes of effect."""
import json
from pathlib import Path
import numpy as np

from observed import inputs, orient, ROOT, half, PATH, sha
from wirevm.tools.effects import EffectIndex, lookup
from wirevm.tools.discourse import Forest
from wirevm.tools.dialogue import assertion
from wirevm.reading import Readings


def model():
    file = PATH/'effects.npz'
    assert sha(file.read_bytes()) == json.loads((ROOT/'fit.json').read_text())['sha256']
    with np.load(file, allow_pickle=False) as archive:
        return tuple(archive['vocabulary'].tolist()), Forest(archive, 'effect')


def change(obs, names):
    return dict(service=obs['service'], utterance=obs['utterance'],
                visible=[(names.get(k, k), v) for k, v in reversed(obs['visible'])],
                rows=[{names.get(k, k): v for k, v in reversed(list(r.items()))}
                      for r in reversed(obs['rows'])])


def transformed(data, names):
    return dict(schema={s: tuple(reversed(list(ids.values()))) for s, ids in names.items()},
                rows=[dict(dialogue=r['dialogue'], turn=r['turn'],
                           obs=change(r['obs'], names[r['obs']['service']])) for r in data['rows']])


def selections(rows, tables, syntax, vocab, scorer, *, displaced=False):
    frames = [tables[o['service']] for o in rows]
    features = [f.features(syntax[o['utterance']], o['visible'], vocab, displaced=displaced)
                for f, o in zip(frames, rows, strict=True)]
    scores = scorer(np.concatenate(features))
    start = 0
    goals = []
    for frame, obs in zip(frames, rows, strict=True):
        part = scores[start:start+len(frame.axes)]
        goals.append([k for k, v in zip(frame.axes, part, strict=True)
                      if v >= 0 and syntax[obs['utterance']]])
        start += len(part)
    assert start == len(scores)
    return goals


def interventions(axes, obs, selected, names, other, shifted):
    visible = obs['visible']
    records = obs['rows']
    current = lookup(axes, records, visible, selected)
    assert {names[k] for k in selected} == set(shifted)
    assert {names[k]: v for k, v in current.items()} == lookup(
        tuple(names.values()), other['rows'], other['visible'], shifted)
    tested = 0
    for k in current.keys()-{k for k, _ in visible}:
        marker = '__probe__'
        assert all(r.get(k) != marker for r in records)
        perturbed = [{**r, k: marker} for r in records]
        assert lookup(axes, perturbed, visible, selected) == {**current, k: marker}
        absent = [{j: v for j, v in r.items() if j != k} for r in records]
        assert lookup(axes, absent, visible, selected) == {}
        tested += 1
    return tested


def prepare():
    data, replies, syntax = inputs('test')
    vocab, scorer = model()
    tables = orient(data, replies, syntax, 0)
    views = [r['obs'] for r in data['rows'] if half(r)]
    selected = selections(views, tables, syntax, vocab, scorer)
    displaced = selections(views, tables, syntax, vocab, scorer, displaced=True)
    refs = json.loads((PATH/'reference.json').read_text())
    assert len(selected) == len(refs)
    names = {s: {k: ('axis', i) for i, k in enumerate(fields)} for s, fields in data['schema'].items()}
    moved = transformed(data, names)
    new_tables = orient(moved, replies, syntax, 0)
    renamed = [r['obs'] for r in moved['rows'] if half(r)]
    variant = selections(renamed, new_tables, syntax, vocab, scorer)
    probes = 0
    surfaces = set()
    for i, o in enumerate(views):
        service = o['service']
        fields = tables[service].axes
        probes += interventions(fields, o, selected[i], names[service], renamed[i], variant[i])
        for goal in (selected[i], displaced[i], refs[i]):
            surfaces.update(assertion(v) for v in lookup(fields, o['rows'], o['visible'], goal).values())
    targets = dict(named=refs, effect=selected, displaced=displaced)
    raw = json.dumps(targets, separators=(',', ':')).encode()
    (PATH/'predictions.json').write_bytes(raw)
    summary = dict(calibration=len(replies), scored=len(views), surfaces=len(surfaces),
                   calibration_dialogues=len({d for d, i in replies}),
                   scored_dialogues=len({r['dialogue'] for r in data['rows'] if half(r)}),
                   renamed=len(views), replaced_and_removed=probes, sha256=sha(raw))
    print(summary, flush=True)
    reader = Readings('rvss')
    reader.read(sorted(surfaces), jobs=10, chunk=100)
    (ROOT/'checks.json').write_text(json.dumps(summary, indent=2)+'\n')


if __name__ == '__main__':
    prepare()
