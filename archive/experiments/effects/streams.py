"""Project a raw archive down to text and logged observations before learning."""
import json
from pathlib import Path
import os

from source import files, sha, text
from wirevm.reading import Readings
from wirevm.tools.effects import EffectIndex, revealed

ROOT = Path(__file__).parent
PATH = Path(os.environ.get('A', '../external-data/wirevm/effects'))


def half(row):
    return int(sha(row['dialogue'].encode()), 16) % 2


def key(row):
    return row['dialogue'], row['turn']


def strip_annotations(dialogue):
    turns = []
    for t in dialogue['turns']:
        raw = dict(speaker=t['speaker'], utterance=t['utterance'])
        if t['speaker'] == 'SYSTEM':
            raw['frames'] = [dict(service=f['service'], service_results=f['service_results'])
                             for f in t['frames'] if f.get('service_results')]
        turns.append(raw)
    return dict(dialogue_id=dialogue['dialogue_id'], turns=turns)


def stream(dialogue, training):
    """No actions, service call arguments, state, intent or aligned slot values."""
    turns = dialogue['turns']
    for i, t in enumerate(turns):
        if not i or t['speaker'] != 'USER' or turns[i-1]['speaker'] != 'SYSTEM':
            continue
        before = turns[i-1]
        tables = [f for f in before['frames'] if f.get('service_results')]
        if len(tables) != 1:
            continue
        table, = tables
        row = dict(dialogue=dialogue['dialogue_id'], turn=i,
                   obs=dict(utterance=text(t), service=table['service'], rows=table['service_results']))
        reply = None
        if training or not half(row):
            reply = text(turns[i+1])
        yield row, text(before), reply


def read(split):
    reader = Readings('rvss')
    if split == 'dev':
        import reserve
        syntax = reserve.read()
    else:
        ref = json.loads((ROOT.parent/'discourse/source.json').read_text())
        assert reader.cache_key == ref['reader']
        syntax = reader.known
    training = split == 'train'
    schema, items, words = {}, [], set()
    for _, name, group in files((split,)):
        if name == 'schema.json':
            for s in group:
                schema[s['service_name']] = {k['name']: k['description'] for k in s['slots']}
                words.update(' '.join(k['description'].split()) for k in s['slots']+s['intents'])
        else:
            for d in group:
                items.extend(stream(strip_annotations(d), training))
                words.update(text(t) for t in d['turns'] if t['speaker'] == 'USER')
    if split != 'dev':
        assert sha(json.dumps([(w, syntax[w]) for w in sorted(words)]).encode()) == ref[split]['digest']
    rows, replies = [], {}
    for r, before, reply in items:
        o = r['obs']
        o['visible'] = revealed(o['rows'], schema[o['service']], before)
        rows.append(r)
        if reply is not None:
            replies[key(r)] = reply
    rows.sort(key=key)
    assert len(set(map(key, rows))) == len(rows)
    assert set(replies) == {key(r) for r in rows if training or not half(r)}
    used = {r['obs']['utterance'] for r in rows}
    used.update(v for spec in schema.values() for v in spec.values())
    return dict(rows=rows, schema=schema), replies, {s: syntax[s] for s in used}


def orient(data, replies, syntax, support):
    tables = {s: EffectIndex(spec) for s, spec in data['schema'].items()}
    for r in data['rows']:
        if half(r) == support:
            o = r['obs']
            tables[o['service']].observe(syntax[o['utterance']], o['rows'], o['visible'], replies[key(r)])
    return tables


def attributable(split, replies):
    """Use only the effect from the original observation in training/support dialogues."""
    changed = set()
    for _, name, group in files((split,)):
        if name == 'schema.json':
            continue
        for d in group:
            if split != 'train' and half(dict(dialogue=d['dialogue_id'])):
                continue
            turns = strip_annotations(d)['turns']
            for i,t in enumerate(turns):
                idx = (d['dialogue_id'],i)
                if idx in replies and t['speaker']=='USER' and turns[i+1]['frames']:
                    changed.add(idx)
    assert changed.issubset(replies)
    return {k: '' if k in changed else v for k,v in replies.items()}, len(changed)
