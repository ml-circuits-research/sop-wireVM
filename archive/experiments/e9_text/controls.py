"""How much of the four-way test can be solved by shared words alone?"""
from collections import Counter
import json
import math
from wirevm import vss
from wirevm.sop import parse


def words(turn):
    return Counter(tok.lower() for c in turn['circuits'] for wire in parse(c)
                   for _, value in wire.strings() for tok in value.split())


def evaluate(names):
    data = vss.complete(names[0])
    data.extend(row for name in names[1:] for row in vss.complete(name) if row[1] == 'train')
    docs, count = Counter(), 0
    for _, split, turns in data:
        if split == 'train':
            for turn in turns:
                docs.update(words(turn).keys())
                count += 1

    def vector(turn):
        v = {k: n * math.log((count + 1)/(docs[k]+1)) for k, n in words(turn).items()}
        length = math.sqrt(sum(a*a for a in v.values())) or 1
        return {k: a/length for k, a in v.items()}

    correct = n = ties = 0
    for block in vss.groups(data, 1):
        choices = [vector(t) for _, t in block]
        for i, (context, _) in enumerate(block):
            q = vector(context)
            scores = [sum(w * t.get(k, 0) for k, w in q.items()) for t in choices]
            ties += scores.count(max(scores)) > 1
            correct += scores.index(max(scores)) == i
            n += 1
    return dict(total=n, correct=correct, ties=ties, seed=1, training_turns=count)


if __name__ == '__main__':
    print(json.dumps({suffix: evaluate([f'{name}-{suffix}' for name in ('soda','smoltalk','stories')])
                      for suffix in ('pilot','spacy-v1')}, indent=2))
