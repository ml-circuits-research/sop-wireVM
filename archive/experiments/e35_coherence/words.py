"""Measure topic word reuse vs chance and flag unusual introductions for inspection."""
from collections import Counter
from pathlib import Path
import json
import random
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'e25_point'))
from panel import base, corpus, norm, soda
from wirevm.sop import parse


def words(text):
    return {w for w in norm(text).split() if w.isalpha() and len(w) >= 3}


def counts():
    freq = Counter()
    total = 0
    for i in range(4):
        for _, split, ts in corpus.load(f'scale-soda-{i:04d}'):
            if split == 'train':
                for t in ts:
                    freq.update(words(t['text']))
                    total += 1
    return freq, total


def measure(rows, outputs, expanded, freq, total, tag):
    count = Counter()
    examples = []
    for i, ((_, uid, ts), (domain, key, replies)) in enumerate(zip(rows, outputs, strict=True)):
        assert domain == 'soda' and uid == key
        before = set()
        users = set()
        alt = rows[(i+71) % len(rows)][2]
        dialogue = []
        for j, (u, r) in enumerate(zip(ts[::2], replies, strict=True)):
            ask, reply = words(u['text']), words(r['text'])
            users.update(ask)
            before.update(ask)
            dialogue.append(u['text'])
            dialogue.append(r['text'])
            novel = reply - before
            unusual = sorted(w for w in novel if freq[w]*10000 <= total)
            literals = {v for c in r['circuits'] for w in parse(c) for _, v in w.strings()}
            new = {w for v in literals & expanded for w in words(v)} - users
            if unusual:
                examples.append(dict(uid=uid, turn=j+1, unusual=unusual, dialogue=dialogue.copy()))
            specific = {w for w in reply if freq[w]*100 < total}
            other = words(alt[j*2]['text'])
            count.update(replies=1, words=len(reply), introduced=len(novel), rare_words=len(unusual),
                         rare=int(bool(unusual)), unseen=int(any(not freq[w] for w in novel)),
                         expanded=int(bool(new)), rare_expanded=int(bool(new & set(unusual))),
                         reuses=int(bool(specific & ask)), shuffled=int(bool(specific & other)),
                         prompt_contains_specific=int(any(freq[w]*100 < total for w in ask)))
            before.update(reply)
    if tag == 'wire12-8':
        sample = random.Random(35).sample(examples, min(len(examples), 30))
        (base/'e35'/'inspect.json').write_text(json.dumps(sample, indent=2)+'\n')
    return dict(count)


def main():
    (base/'e35').mkdir(exist_ok=True)
    freq, total = counts()
    rows = soda()[1024:1536]
    expanded = (set(json.loads((base/'e29/blend/vocab.json').read_text())) -
                set(json.loads((base/'models/e16/current/vocab.json').read_text())))
    result = dict(training_turns=total, added_literals=len(expanded))
    for tag in ('reference', 'wire', 'wire12-8', 'point12-8'):
        outputs = ([('soda', uid, ts[1::2]) for _, uid, ts in rows] if tag == 'reference' else
                   json.loads((base/'e28'/(tag+'-free.json')).read_text())[:len(rows)])
        result[tag] = measure(rows, outputs, expanded, freq, total, tag)
        print(tag, result[tag])
    (root/'words.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
