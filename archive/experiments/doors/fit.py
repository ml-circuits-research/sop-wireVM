"""Re-label the E72 training evidence and fit the unchanged model on executed routes."""
from collections import Counter, defaultdict
from contextlib import chdir
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import random

import numpy as np

from bootstrap import published
from scenarios import ROOT, OWNERS
from wirevm import parse
from wirevm.model import Model
from wirevm.tools import dialogue, doors, source_match
from experiments.e37_planning.export import publish
from . import data

OUT = Path(os.getenv('DOOR_WORK', '../external-data/wirevm/doors-review')).resolve()
LENGTHS = (1, 2, 3, 4, 7, 8)
SEED = 7201


@lru_cache(maxsize=None)
def parsed(text):
    ws = parse(data.syntax(text))
    return ws, dialogue.turn(ws, 0, 'user')[0]


def relabel(split):
    """Only demote unsupported positives. Keep the original label for an audit."""
    source = json.loads((ROOT/'fit.json').read_text())[split]
    rows = []
    stats = Counter()
    for r in published(source['domain'], source['sha']):
        q, s, label = r['question'], r['statement'], r['label']
        changed, proof = label, ''
        if label == 'support':
            owner, field = source_match.request_candidate(*parsed(q))[0]
            claim = source_match.projected_claim(*parsed(s))
            if not claim or not claim['positive'] or claim['owner'] != owner:
                raise ValueError('invalid positive source')
            proof = data.related(field, claim['field']) or 'none'
            if proof == 'none':
                changed = 'unsupported'
            stats[proof] += 1
        stats['rows'] += 1
        rows.append([q, s, label, changed, proof])
    if len(rows) != source['pairs']:
        raise ValueError('wrong pair count')
    # The derived CSVs and their manifests live outside both checkouts.
    previous = os.environ.get('SOP_LLM_DATASET')
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        os.environ['SOP_LLM_DATASET'] = str(OUT/'exports')
        with chdir(OUT):
            digest = publish('toolVSS/door-pairs-'+split+'-v1',
                             ['question','statement','original','label','evidence'], rows)
    finally:
        if previous is None:
            os.environ.pop('SOP_LLM_DATASET')
        else:
            os.environ['SOP_LLM_DATASET'] = previous
    return rows, dict(stats, source_sha256=source['sha'], manifest_sha256=digest)


def sessions(rows):
    """One session per original positive. Add the branch's contrasts and updates."""
    bank = data.Bank('toolVSS/support-train-v1')
    rng = random.Random(SEED)
    extras = random.Random(SEED+2)
    pool = defaultdict(set)
    for q, statement, label, _, _ in rows:
        if label != 'support':
            pool[q].add(statement)

    def pad(s):
        # Keep a negative negative. Never add an answer under a shared alias.
        current = s['earlier']
        n = extras.choice([n for n in LENGTHS if n >= len(current)])
        asked = data.asked_word(s)
        candidates = sorted(pool[s['request']] - set(current))
        extras.shuffle(candidates)
        out = []
        while len(out) < n-len(current):
            if candidates:
                text = candidates.pop()
                claim = source_match.projected_claim(*parsed(text))
                if (claim['owner'] == OWNERS[int(s['owner'])]
                        and data.related(asked, claim['field'])):
                    continue
            else:
                f = extras.choice(bank.fields)
                if f == s['field'] or data.related(asked, f):
                    continue
                key = (f, extras.choice('01'))
                text = bank.facts[key][extras.choice(data.SUPPORT+data.OTHER)][0]
            out.append((extras.randrange(len(current)+1), text))
        return out

    for q, statement, original, label, _ in rows:
        if original != 'support':
            continue
        claim = source_match.projected_claim(*parsed(statement))
        s = dict(earlier=[statement], request=q, owner=str(OWNERS.index(claim['owner'])),
                 field=claim['field'], answer=label == 'support', kind=label,
                 tie=0 if label == 'support' else None)
        yield s, pad(s)
    count = 0
    while count < 4000:
        s = data.sample(bank, rng)
        try:
            word = data.asked_word(s)
        except LookupError:
            continue
        if s['tie'] is not None and not data.related(word, s['field']):
            s = dict(s, tie=None, answer=False)
        yield s, pad(s)
        count += 1


def main():
    rows, train = relabel('train')
    _, calibration = relabel('calibration')
    print('pair labels', train, calibration, flush=True)
    model = Model(dim=1024, hidden=128, names=doors.NAMES, seed=0)
    # No change of representation. Memoize positions as in E48.
    model.enc.level = lru_cache(maxsize=512)(model.enc.level)
    examples, lengths, kinds, outcomes = [], Counter(), Counter(), Counter()
    for s, extra in sessions(rows):
        vm, calls, expected = data.build(s, extra)
        got = model.examples(vm, calls)
        if got is None or not vm.halted or vm.answer_wire != expected:
            raise ValueError('unverified training path')
        examples.extend(e for e in got if len(e[0]) > 1)
        lengths[len(s['earlier'])+len(extra)] += 1
        kinds[s['kind']] += 1
        outcomes[vm.outcome()[0]] += 1
        if sum(lengths.values()) % 1000 == 0:
            print('sessions', sum(lengths.values()), flush=True)
    if set(lengths) != set(LENGTHS):
        raise ValueError('incomplete context lengths')
    model.fit(examples, epochs=10)
    target = OUT/'door.npz'
    np.savez_compressed(target, W=model.W, c=model.c, v=model.v, pi=model.pi,
                        settings=[model.enc.dim, model.W.shape[1], 0, model.positions],
                        names=np.array(doors.NAMES))
    result = dict(train=train, calibration=calibration, lengths=lengths, decisions=len(examples),
                  kinds=kinds, outcomes=outcomes, seed=0, epochs=10,
                  bytes=target.stat().st_size, sha256=sha256(target.read_bytes()).hexdigest())
    (OUT/'training.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result)


if __name__ == '__main__':
    main()
