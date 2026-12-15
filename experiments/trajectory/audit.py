"""Measure overlaps and falsify input leakage independently of any predictions."""
from collections import Counter
import json

from prefixes import HERE, SPLITS, source, timeline, strip, sha
from source import files


def selections(dialogues):
    threads, steps = set(), set()
    for _, turns in dialogues:
        threads.add(sha(json.dumps([txt for txt, _ in turns]).encode()))
        for _, (before, _), u, old in timeline(turns):
            if old:
                steps.add((before, u, old))
    return threads, steps


def audit():
    train, dialogues = source('train')
    services = {s['service_name'] for s in train}
    texts, pairs = selections(dialogues)
    report = {}
    for split in SPLITS:
        cats, rows = source(split)
        by_id = dict(rows)
        same = 0
        for _, n, ds in files((split,)):
            if n == 'schema.json':
                continue
            for d in ds:
                stripped = dict(dialogue_id=d['dialogue_id'], turns=[])
                for turn in d['turns']:
                    raw = {k: turn[k] for k in ('speaker', 'utterance')}
                    if turn['speaker'] == 'SYSTEM':
                        raw['frames'] = [{k: f[k] for k in ('service', 'service_call', 'service_results') if k in f}
                                         for f in turn['frames'] if f.get('service_call')]
                    stripped['turns'].append(raw)
                name, reduced = strip(stripped)
                assert reduced == by_id[name]
                same += 1
        assert same == len(rows)
        counts = Counter()
        for _, turns in rows:
            for i, (before, _), u, old in timeline(turns):
                if old is None:
                    continue
                counts['decisions'] += 1
                counts['same_exchange_frame_train'] += (before, u, old) in pairs
                counts['unseen_frame'] += old[0] not in services
                if split == 'train':
                    next_call = turns[i+1][1]
                    k = ('stay' if not next_call else 'depart' if next_call[0][0] != old[0] else
                         'repeat' if next_call[0] == old else 'other_local')
                    counts[k] += 1
        contents = selections(rows)[0]
        report[split] = dict(stripped_identical=same, unique_dialogues=len(contents),
                             identical_texts_in_train=len(contents & texts), **counts)
        print(split, report[split], flush=True)
    (HERE/'audit.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    audit()
